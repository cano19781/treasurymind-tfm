"""Piloto de la configuración de referencia (SQL en un único paso).

Uso (desde la raíz del proyecto o desde PyCharm):
    python scripts/ejecutar_piloto.py --solo-referencias      # comprueba las SQL de referencia, sin llamar al modelo
    python scripts/ejecutar_piloto.py --limite 2 --repeticiones 1   # prueba corta
    python scripts/ejecutar_piloto.py                          # piloto completo según config/piloto.json
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import pyodbc  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from treasurymind.dataset import cargar_convenciones, cargar_preguntas  # noqa: E402
from treasurymind.db import BaseDatos, SQLRechazada  # noqa: E402
from treasurymind.esquema import ddl_tablas  # noqa: E402
from treasurymind.evaluacion import comparar, es_ordenada, firma  # noqa: E402
from treasurymind.referencia import construir_prompt_sistema, extraer_sql  # noqa: E402

CAMPOS = ["id", "tipo", "repeticion", "ambigua", "estado", "tipo_error", "detalle_error", "correcta", "correcta_estricta",
          "correcta_flexible", "filas_referencia", "filas_generadas", "sql_generada", "stop_reason",
          "tokens_entrada", "tokens_salida", "tokens_cache_lectura", "tokens_cache_escritura", "coste_usd", "latencia_ms"]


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
    sistema = construir_prompt_sistema(RAIZ / cfg["prompt_sistema"], ddl_tablas(RAIZ / cfg["ddl"]),
                                       cargar_convenciones(RAIZ / cfg["conjunto_evaluacion"]), cfg["fecha_referencia"])
    huella = hashlib.sha256(sistema.encode("utf-8")).hexdigest()

    # 3. Control de coste previo.
    precios = cfg["precios_usd_por_millon"]
    est = cfg["tokens_estimados_por_llamada"]
    llamadas = len(preguntas) * reps
    estimado = llamadas * (est["entrada"] * precios["entrada"] + est["salida"] * precios["salida"]) / 1_000_000
    print(f"{llamadas} llamadas; coste estimado sin caché: {estimado:.4f} USD (tope {cfg['tope_coste_usd']} USD)")
    if estimado > cfg["tope_coste_usd"]:
        sys.exit("El coste estimado supera el tope: revisa la configuración.")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Falta la clave: crea el fichero .env a partir de .env.example.")

    from treasurymind.llm import ClienteAnthropic
    cliente = ClienteAnthropic(cfg["modelo"], cfg["max_tokens"], cfg["esfuerzo"])

    marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    sufijo = "_prueba" if args.limite or args.repeticiones else ""
    salida = RAIZ / "resultados" / f"{cfg['nombre']}_{marca}{sufijo}"
    salida.mkdir(parents=True)
    (salida / "prompt_sistema.txt").write_text(sistema, encoding="utf-8")

    # 4. Ejecución.
    filas, acumulado, modelos = [], 0.0, set()
    with open(salida / "resultados.csv", "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        escritor.writeheader()
        for p in preguntas:
            for rep in range(1, reps + 1):
                r = cliente.generar(sistema, p.texto)
                modelos.add(r.modelo)
                c = coste(r, precios)
                acumulado += c
                fila = {"id": p.id, "tipo": f"{p.hops} {p.naturaleza.lower()}", "repeticion": rep, "ambigua": p.ambigua, "stop_reason": r.stop_reason,
                        "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida,
                        "tokens_cache_lectura": r.tokens_cache_lectura, "tokens_cache_escritura": r.tokens_cache_escritura,
                        "coste_usd": round(c, 6), "latencia_ms": r.latencia_ms, "filas_referencia": len(referencias[p.id].filas),
                        "tipo_error": "", "detalle_error": "", "filas_generadas": "", "firma": ""}
                sql = extraer_sql(r.texto)
                fila["sql_generada"] = sql
                try:
                    gen = bd.ejecutar(sql)
                    res = comparar(referencias[p.id], gen, es_ordenada(p.sql_referencia))
                    fila.update(estado="ejecutada", correcta=res["principal"], correcta_estricta=res["estricta"],
                                correcta_flexible=res["flexible"], filas_generadas=len(gen.filas), firma=firma(gen))
                except SQLRechazada as e:
                    fila.update(estado="rechazada", tipo_error="rechazada", detalle_error=str(e),
                                correcta=False, correcta_estricta=False, correcta_flexible=False, firma="RECHAZADA")
                except pyodbc.Error as e:
                    t = tipo_error(str(e))
                    fila.update(estado="error", tipo_error=t, detalle_error=str(e)[:300],
                                correcta=False, correcta_estricta=False, correcta_flexible=False, firma=f"ERROR:{t}")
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

    # 5. Configuración y resumen.
    config_ejecucion = {**cfg, "repeticiones": reps, "preguntas": [p.id for p in preguntas],
                        "modelos_devueltos": sorted(modelos), "huella_prompt_sha256": huella,
                        "fecha_ejecucion": datetime.datetime.now().isoformat(timespec="seconds"),
                        "coste_total_usd": round(acumulado, 6)}
    (salida / "config.json").write_text(json.dumps(config_ejecucion, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "resumen.md").write_text(resumen(filas, preguntas, reps, acumulado, huella, sorted(modelos)), encoding="utf-8")
    print(f"\nResultados en: {salida}")


def pct(a, b):
    return f"{100 * a / b:.1f} %" if b else "n/d"


def resumen(filas, preguntas, reps, coste_total, huella, modelos) -> str:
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
        "# Resumen del piloto: configuración de referencia",
        "",
        f"- Modelo: {', '.join(modelos)} · huella del prompt: `{huella[:16]}…`",
        f"- Preguntas: {len(preguntas)} · repeticiones: {reps} · llamadas: {n}",
        "",
        "## Precisión de ejecución",
        f"- Criterio principal (convenciones del conjunto): **{ok}/{n} = {pct(ok, n)}**",
        f"- Criterio estricto (mismas columnas y orden): {sum(f['correcta_estricta'] for f in filas)}/{n} = {pct(sum(f['correcta_estricta'] for f in filas), n)}",
        f"- Criterio flexible (admite columnas adicionales): {sum(f['correcta_flexible'] for f in filas)}/{n} = {pct(sum(f['correcta_flexible'] for f in filas), n)}",
    ]
    for r, fs in por_rep.items():
        lineas.append(f"- Repetición {r}: {sum(f['correcta'] for f in fs)}/{len(fs)} = {pct(sum(f['correcta'] for f in fs), len(fs))}")
    por_tipo = defaultdict(list)
    for f in filas:
        por_tipo[f["tipo"]].append(f)
    if len(por_tipo) > 1:
        lineas += ["", "## Por tipo de pregunta", "",
                   "| Tipo | Llamadas | Principal | Flexible | Errores de ejecución |", "|---|---|---|---|---|"]
        for t in sorted(por_tipo):
            fs = por_tipo[t]
            lineas.append(f"| {t} | {len(fs)} | {pct(sum(f['correcta'] for f in fs), len(fs))} | "
                          f"{pct(sum(f['correcta_flexible'] for f in fs), len(fs))} | {sum(1 for f in fs if f['tipo_error'])} |")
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
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    main()
