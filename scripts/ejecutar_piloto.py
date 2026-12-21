"""Ejecución de una configuración sobre el conjunto de evaluación: la de referencia (SQL en un único paso)
o el agente con ciclo de razonamiento y acción ("tipo": "agente" en la configuración).

Uso (desde la raíz del proyecto o desde PyCharm):
    python scripts/ejecutar_piloto.py --solo-referencias      # comprueba las SQL de referencia, sin llamar al modelo
    python scripts/ejecutar_piloto.py --limite 2 --repeticiones 1   # prueba corta
    python scripts/ejecutar_piloto.py                          # piloto completo según config/piloto.json
    python scripts/ejecutar_piloto.py --config config/agente_haiku_120.json   # agente ReAct
    python scripts/ejecutar_piloto.py --config ... --reanudar resultados/<carpeta>   # continúa una ejecución interrumpida
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import pyodbc  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from treasurymind.dataset import cargar_preguntas  # noqa: E402
from treasurymind.db import BaseDatos, SQLRechazada  # noqa: E402
from treasurymind.esquema import ddl_tablas  # noqa: E402
from treasurymind.evaluacion import comparar, es_ordenada, firma  # noqa: E402
from treasurymind.referencia import extraer_sql, prompt_desde_config  # noqa: E402

CAMPOS = ["id", "tipo", "repeticion", "ambigua", "estado", "tipo_error", "detalle_error", "correcta", "correcta_estricta",
          "correcta_mismas_columnas", "filas_referencia", "filas_generadas", "sql_generada", "stop_reason",
          "tokens_entrada", "tokens_salida", "tokens_cache_lectura", "tokens_cache_escritura", "coste_usd", "latencia_ms",
          "pasos", "llamadas_herramientas", "errores_corregidos", "firma"]


def tipo_error(mensaje: str) -> str:
    m = mensaje.lower()
    if "sintaxis" in m or "syntax" in m:
        return "sintaxis"
    if "no es válido" in m or "invalid object" in m or "invalid column" in m or "ambiguo" in m or "ambiguous" in m:
        return "objeto_o_columna"
    if "timeout" in m or "tiempo de espera" in m:
        return "tiempo_agotado"
    if "conver" in m:
        return "conversion"
    return "otro"


ESPERAS_REINTENTO_S = [30, 60, 120, 240, 300, 300, 300]  # ~22 min en total antes de desistir


def con_reintentos(funcion, *args):
    """Llama al proveedor reintentando ante errores transitorios (saturación, red) que agoten los reintentos del cliente.
    Si persisten, se propaga el error: la ejecución puede continuarse después con --reanudar."""
    for espera in ESPERAS_REINTENTO_S + [None]:
        try:
            return funcion(*args)
        except (KeyboardInterrupt, SQLRechazada, pyodbc.Error):
            raise
        except Exception as e:  # noqa: BLE001 - errores de la API del proveedor
            if espera is None:
                raise
            print(f"  Error del proveedor ({type(e).__name__}: {str(e)[:120]}); nuevo intento en {espera} s")
            time.sleep(espera)


def leer_previas(carpeta: Path) -> list[dict]:
    """Filas ya registradas en una ejecución interrumpida, con los tipos de la ejecución original."""
    with open(carpeta / "resultados.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    for fila in filas:
        for k in ("ambigua", "correcta", "correcta_estricta", "correcta_mismas_columnas"):
            fila[k] = fila[k] == "True"
        for k in ("repeticion", "tokens_entrada", "tokens_salida", "tokens_cache_lectura", "tokens_cache_escritura",
                  "latencia_ms", "pasos", "llamadas_herramientas", "errores_corregidos"):
            fila[k] = int(float(fila[k] or 0))
        fila["coste_usd"] = float(fila["coste_usd"] or 0)
        fila["firma"] = fila.get("firma", "")
    return filas


def coste(r, precios) -> float:
    return (r.tokens_entrada * precios["entrada"] + r.tokens_salida * precios["salida"]
            + r.tokens_cache_lectura * precios["cache_lectura"]
            + r.tokens_cache_escritura * precios["cache_escritura_5m"]) / 1_000_000


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config/piloto.json")
    ap.add_argument("--limite", type=int, help="número máximo de preguntas (para pruebas)")
    ap.add_argument("--repeticiones", type=int, help="sustituye al valor de la configuración")
    ap.add_argument("--solo-referencias", action="store_true", help="ejecuta solo las SQL de referencia")
    ap.add_argument("--reanudar", help="carpeta de resultados de una ejecución interrumpida de la misma configuración")
    args = ap.parse_args()

    load_dotenv(RAIZ / ".env")
    cfg = json.loads((RAIZ / args.config).read_text(encoding="utf-8"))
    reps = args.repeticiones or cfg["repeticiones"]

    preguntas = cargar_preguntas(RAIZ / cfg["conjunto_evaluacion"], cfg["filtro"]["hops"], cfg["filtro"]["naturaleza"])
    if args.limite:
        preguntas = preguntas[:args.limite]
    bd_cfg = cfg["base_datos"]
    bd = BaseDatos(bd_cfg["servidor"], bd_cfg["nombre"], bd_cfg["driver"], bd_cfg["timeout_s"])

    # 1. Resultados de referencia (también sirven para comprobar el entorno).
    referencias = {}
    for p in preguntas:
        referencias[p.id] = bd.ejecutar(p.sql_referencia)
    vacias = [pid for pid, r in referencias.items() if not r.filas]
    print(f"{len(preguntas)} preguntas; SQL de referencia ejecutadas sin error; vacías: {vacias or 'ninguna'}")
    if args.solo_referencias:
        return

    # 2. Prompt de sistema fijo, guardado con su huella.
    sistema = prompt_desde_config(RAIZ, cfg, bd)
    huella = hashlib.sha256(sistema.encode("utf-8")).hexdigest()

    # 3. Control de coste previo.
    precios = cfg["precios_usd_por_millon"]
    est = cfg["tokens_estimados_por_llamada"]
    llamadas = len(preguntas) * reps
    estimado = llamadas * (est["entrada"] * precios["entrada"] + est["salida"] * precios["salida"]) / 1_000_000
    print(f"{llamadas} llamadas; coste estimado sin caché: {estimado:.4f} USD (tope {cfg['tope_coste_usd']} USD)")
    if estimado > cfg["tope_coste_usd"]:
        sys.exit("El coste estimado supera el tope: revisa la configuración.")
    from treasurymind.llm import VARIABLES_CLAVE
    variable = VARIABLES_CLAVE[cfg.get("proveedor", "anthropic")]
    if not os.environ.get(variable):
        sys.exit(f"Falta la clave {variable}: añádela al fichero .env (véase .env.example).")

    es_agente = cfg.get("tipo") == "agente"
    if es_agente:
        from treasurymind.agente import crear_agente
        from treasurymind.herramientas import Herramientas
        agente = crear_agente(cfg)
        ddl = ddl_tablas(RAIZ / cfg["ddl"])
    else:
        from treasurymind.llm import crear_cliente
        cliente = crear_cliente(cfg)

    filas, acumulado, modelos, hechas = [], 0.0, set(), set()
    if args.reanudar:
        salida = (RAIZ / args.reanudar).resolve()
        previo = (salida / "prompt_sistema.txt").read_text(encoding="utf-8")
        if hashlib.sha256(previo.encode("utf-8")).hexdigest() != huella:
            sys.exit("El prompt de sistema no coincide con el de la ejecución que se quiere reanudar.")
        filas = leer_previas(salida)
        hechas = {(f["id"], f["repeticion"]) for f in filas}
        acumulado = sum(f["coste_usd"] for f in filas)
        modelos = set(json.loads((salida / "modelos.json").read_text(encoding="utf-8"))) if (salida / "modelos.json").exists() else set()
        print(f"Se reanuda {salida.name}: {len(hechas)} llamadas ya hechas, {acumulado:.4f} USD")
    else:
        marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        sufijo = "_prueba" if args.limite or args.repeticiones else ""
        salida = RAIZ / "resultados" / f"{cfg['nombre']}_{marca}{sufijo}"
        salida.mkdir(parents=True)
        (salida / "prompt_sistema.txt").write_text(sistema, encoding="utf-8")

    # 4. Ejecución.
    modo = "a" if args.reanudar else "w"
    trazas = open(salida / "trazas.jsonl", modo, encoding="utf-8") if es_agente else None
    with open(salida / "resultados.csv", modo, newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        if not args.reanudar:
            escritor.writeheader()
        for p in preguntas:
            for rep in range(1, reps + 1):
                if (p.id, rep) in hechas:
                    continue
                if es_agente:
                    r = con_reintentos(agente.resolver, sistema, p.texto, Herramientas(bd, ddl))
                    sql = r.sql
                    trazas.write(json.dumps({"id": p.id, "repeticion": rep, "pasos": r.pasos, "stop_reason": r.stop_reason,
                                             "traza": r.traza, "texto_final": r.texto}, ensure_ascii=False, default=str) + "\n")
                    trazas.flush()
                else:
                    r = con_reintentos(cliente.generar, sistema, p.texto)
                    sql = extraer_sql(r.texto)
                if r.modelo not in modelos:
                    modelos.add(r.modelo)
                    (salida / "modelos.json").write_text(json.dumps(sorted(modelos)), encoding="utf-8")
                c = coste(r, precios)
                acumulado += c
                fila = {"id": p.id, "tipo": f"{p.hops} {p.naturaleza.lower()}", "repeticion": rep, "ambigua": p.ambigua, "stop_reason": r.stop_reason,
                        "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida,
                        "tokens_cache_lectura": r.tokens_cache_lectura, "tokens_cache_escritura": r.tokens_cache_escritura,
                        "coste_usd": round(c, 6), "latencia_ms": r.latencia_ms, "filas_referencia": len(referencias[p.id].filas),
                        "tipo_error": "", "detalle_error": "", "filas_generadas": "", "firma": "",
                        "pasos": getattr(r, "pasos", 1), "llamadas_herramientas": getattr(r, "llamadas_herramientas", 0),
                        "errores_corregidos": getattr(r, "errores_corregidos", 0)}
                fila["sql_generada"] = sql
                try:
                    gen = bd.ejecutar(sql)
                    res = comparar(referencias[p.id], gen, es_ordenada(p.sql_referencia))
                    fila.update(estado="ejecutada", correcta=res["principal"], correcta_estricta=res["estricta"],
                                correcta_mismas_columnas=res["mismas_columnas"], filas_generadas=len(gen.filas),
                                firma=hashlib.sha256(firma(gen).encode("utf-8")).hexdigest()[:16])
                except SQLRechazada as e:
                    fila.update(estado="rechazada", tipo_error="rechazada", detalle_error=str(e),
                                correcta=False, correcta_estricta=False, correcta_mismas_columnas=False, firma="RECHAZADA")
                except pyodbc.Error as e:
                    t = tipo_error(str(e))
                    fila.update(estado="error", tipo_error=t, detalle_error=str(e)[:300],
                                correcta=False, correcta_estricta=False, correcta_mismas_columnas=False, firma=f"ERROR:{t}")
                escritor.writerow({k: fila.get(k, "") for k in CAMPOS})
                f.flush()
                filas.append(fila)
                print(f"{p.id} rep {rep}: {fila['estado']:<9} correcta={fila['correcta']!s:<5} coste acumulado={acumulado:.4f} USD")
                if acumulado > cfg["tope_coste_usd"]:
                    print("Se ha alcanzado el tope de coste: se detiene la ejecución.")
                    break
            else:
                continue
            break
    bd.cerrar()
    if trazas:
        trazas.close()

    # 5. Configuración y resumen.
    config_ejecucion = {**cfg, "repeticiones": reps, "preguntas": [p.id for p in preguntas],
                        "modelos_devueltos": sorted(modelos), "huella_prompt_sha256": huella,
                        "fecha_ejecucion": datetime.datetime.now().isoformat(timespec="seconds"),
                        "coste_total_usd": round(acumulado, 6)}
    (salida / "config.json").write_text(json.dumps(config_ejecucion, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "resumen.md").write_text(resumen(filas, preguntas, reps, acumulado, huella, sorted(modelos), es_agente),
                                       encoding="utf-8")
    print(f"\nResultados en: {salida}")


def pct(a, b):
    return f"{100 * a / b:.1f} %" if b else "n/d"


def resumen(filas, preguntas, reps, coste_total, huella, modelos, es_agente=False) -> str:
    n = len(filas)
    ok = sum(f["correcta"] for f in filas)
    por_rep = {r: [f for f in filas if f["repeticion"] == r] for r in range(1, reps + 1)}
    por_preg = defaultdict(list)
    for f in filas:
        por_preg[f["id"]].append(f)
    acuerdo = sum(1 for fs in por_preg.values() if len(fs) == reps and len({x["firma"] for x in fs}) == 1)
    aciertos = Counter(sum(x["correcta"] for x in fs) for fs in por_preg.values())
    errores = Counter(f["tipo_error"] for f in filas if f["tipo_error"])
    amb = [f for f in filas if f["ambigua"]]
    lineas = [
        "# Resumen de la ejecución: " + ("agente con ciclo de razonamiento y acción" if es_agente else "configuración de referencia"),
        "",
        f"- Modelo: {', '.join(modelos)} · huella del prompt: `{huella[:16]}…`",
        f"- Preguntas: {len(preguntas)} · repeticiones: {reps} · llamadas: {n}",
        "",
        "## Precisión de ejecución",
        f"- Criterio principal (admite columnas adicionales; convenciones del conjunto): **{ok}/{n} = {pct(ok, n)}**",
        f"- Criterio estricto (mismas columnas y orden): {sum(f['correcta_estricta'] for f in filas)}/{n} = {pct(sum(f['correcta_estricta'] for f in filas), n)}",
        f"- Mismas columnas (sin columnas adicionales): {sum(f['correcta_mismas_columnas'] for f in filas)}/{n} = {pct(sum(f['correcta_mismas_columnas'] for f in filas), n)}",
    ]
    for r, fs in por_rep.items():
        lineas.append(f"- Repetición {r}: {sum(f['correcta'] for f in fs)}/{len(fs)} = {pct(sum(f['correcta'] for f in fs), len(fs))}")
    por_tipo = defaultdict(list)
    for f in filas:
        por_tipo[f["tipo"]].append(f)
    if len(por_tipo) > 1:
        lineas += ["", "## Por tipo de pregunta", "",
                   "| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |", "|---|---|---|---|---|"]
        for t in sorted(por_tipo):
            fs = por_tipo[t]
            lineas.append(f"| {t} | {len(fs)} | {pct(sum(f['correcta'] for f in fs), len(fs))} | "
                          f"{pct(sum(f['correcta_mismas_columnas'] for f in fs), len(fs))} | {sum(1 for f in fs if f['tipo_error'])} |")
    lineas += [
        "",
        "## Variabilidad entre repeticiones (misma configuración)",
        f"- Preguntas con el mismo resultado en todas las repeticiones: {acuerdo}/{len(por_preg)}",
        "- Preguntas según el número de repeticiones correctas: "
        + ", ".join(f"{k} de {reps}: {v}" for k, v in sorted(aciertos.items(), reverse=True)),
        "",
        "## Errores",
        "- " + (", ".join(f"{k}: {v}" for k, v in errores.most_common()) if errores else "Ninguno"),
        "",
        "## Preguntas ambiguas",
        f"- Llamadas: {len(amb)} · correctas según la convención: {sum(f['correcta'] for f in amb)}"
        + " (un fallo puede corresponder a otra interpretación válida)",
        "",
        "## Coste y latencia",
        f"- Coste total: {coste_total:.4f} USD",
        f"- Latencia media: {statistics.mean(f['latencia_ms'] for f in filas) / 1000:.1f} s" if filas else "- Latencia media: n/d",
        f"- Tokens medios por llamada: entrada {statistics.mean(f['tokens_entrada'] for f in filas):.0f}, "
        f"caché escrita {statistics.mean(f['tokens_cache_escritura'] for f in filas):.0f}, "
        f"caché leída {statistics.mean(f['tokens_cache_lectura'] for f in filas):.0f}, salida {statistics.mean(f['tokens_salida'] for f in filas):.0f}" if filas else "",
    ]
    if es_agente and filas:
        lineas += [
            "",
            "## Ciclo de razonamiento y acción",
            f"- Pasos medios por pregunta: {statistics.mean(f['pasos'] for f in filas):.1f} "
            f"(máximo {max(f['pasos'] for f in filas)}); llamadas a herramientas medias: "
            f"{statistics.mean(f['llamadas_herramientas'] for f in filas):.1f}",
            f"- Ejecuciones en las que el agente corrigió una consulta con error: {sum(1 for f in filas if f['errores_corregidos'])}",
            f"- Ejecuciones que agotaron los pasos: {sum(1 for f in filas if f['stop_reason'] == 'max_pasos')}",
        ]
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    main()
