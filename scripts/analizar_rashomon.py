"""Análisis del efecto Rashomon según el preregistro config/analisis_rashomon.json.

Lee la última ejecución completa de cada configuración en resultados/, vuelve a ejecutar las SQL generadas
(solo lectura) para comparar los resultados entre configuraciones y escribe en resultados/analisis_rashomon_<fecha>/
un informe (informe.md), las métricas por pregunta (por_pregunta.csv) y los números del informe (metricas.json).

Uso:
    python scripts/analizar_rashomon.py
    python scripts/analizar_rashomon.py --pruebas     # usa las ejecuciones de prueba (para comprobar el script)
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import pickle
import random
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import pyodbc  # noqa: E402

from treasurymind.dataset import cargar_preguntas  # noqa: E402
from treasurymind.db import BaseDatos, SQLRechazada  # noqa: E402
from treasurymind.evaluacion import comparar, firma  # noqa: E402

SEMILLA = 20261202


# ----------------------------------------------------------------------------- carga de datos
def ultima_carpeta(nombre: str, pruebas: bool) -> Path | None:
    carpetas = sorted(c for c in (RAIZ / "resultados").glob(f"{nombre}_2026*")
                      if c.name.endswith("_prueba") == pruebas and (c / "resumen.md").exists())
    return carpetas[-1] if carpetas else None


def leer_filas(carpeta: Path) -> list[dict]:
    with open(carpeta / "resultados.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    for x in filas:
        x["repeticion"] = int(x["repeticion"])
        x["correcta"] = x["correcta"] == "True"
        x["ambigua"] = x["ambigua"] == "True"
    return filas


class Ejecutor:
    """Vuelve a ejecutar las SQL generadas, con una caché en disco por huella de la SQL."""

    def __init__(self, bd: BaseDatos, ruta_cache: Path):
        self.bd, self.ruta = bd, ruta_cache
        self.cache = pickle.loads(ruta_cache.read_bytes()) if ruta_cache.exists() else {}
        self.nuevas = 0

    def resultado(self, sql: str):
        if not sql.strip():
            return None
        clave = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        if clave not in self.cache:
            try:
                self.cache[clave] = self.bd.ejecutar(sql)
            except (SQLRechazada, pyodbc.Error):
                self.cache[clave] = None
            self.nuevas += 1
            if self.nuevas % 200 == 0:
                self.guardar()
        return self.cache[clave]

    def guardar(self):
        self.ruta.write_bytes(pickle.dumps(self.cache))


# ----------------------------------------------------------------------------- coincidencia entre resultados
class Coincidencia:
    """Relación de coincidencia entre dos resultados, con memoria. modo 'proyeccion' (principal) o 'exacta'."""

    def __init__(self, modo: str):
        self.modo, self.memo, self.firmas = modo, {}, {}

    def _firma(self, r):
        k = id(r)
        if k not in self.firmas:
            self.firmas[k] = firma(r)
        return self.firmas[k]

    def __call__(self, a, b) -> bool:
        if a is None or b is None:
            return False
        if a is b:
            return True
        fa, fb = self._firma(a), self._firma(b)
        if fa == fb:
            return True
        if self.modo == "exacta":
            return False
        k = (fa, fb) if fa < fb else (fb, fa)
        if k not in self.memo:
            self.memo[k] = comparar(a, b)["principal"] or comparar(b, a)["principal"]
        return self.memo[k]


def grupos(respuestas: list, coincide) -> list[list[int]]:
    """Agrupa respuestas (en el orden dado) asignando cada una al primer grupo cuyo representante coincide con ella."""
    gs: list[list[int]] = []
    for i, r in enumerate(respuestas):
        for g in gs:
            if coincide(respuestas[g[0]], r):
                g.append(i)
                break
        else:
            gs.append([i])
    return gs


# ----------------------------------------------------------------------------- estadística sin dependencias
def auroc(puntuaciones: list[float], positivos: list[bool]) -> float | None:
    """Área bajo la curva ROC (Mann-Whitney con empates a la mitad)."""
    pares = sorted(zip(puntuaciones, positivos))
    n_pos = sum(positivos)
    n_neg = len(positivos) - n_pos
    if not n_pos or not n_neg:
        return None
    rango, suma_pos, i = 1, 0.0, 0
    while i < len(pares):
        j = i
        while j < len(pares) and pares[j][0] == pares[i][0]:
            j += 1
        medio = (rango + rango + (j - i) - 1) / 2
        suma_pos += medio * sum(1 for k in range(i, j) if pares[k][1])
        rango += j - i
        i = j
    return (suma_pos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def logistica(x: list[float], y: list[bool], iters: int = 25) -> tuple[float, float] | None:
    """Regresión logística con un predictor por Newton-Raphson: devuelve (intercepto, pendiente)."""
    b0, b1 = 0.0, 0.0
    for _ in range(iters):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for xi, yi in zip(x, y):
            p = 1 / (1 + math.exp(-(b0 + b1 * xi)))
            w = p * (1 - p)
            g0 += yi - p
            g1 += (yi - p) * xi
            h00 += w
            h01 += w * xi
            h11 += w * xi * xi
        det = h00 * h11 - h01 * h01
        if det <= 1e-12:
            return None
        d0 = (h11 * g0 - h01 * g1) / det
        d1 = (-h01 * g0 + h00 * g1) / det
        b0, b1 = b0 + d0, b1 + d1
        if abs(d0) + abs(d1) < 1e-8:
            break
    return b0, b1


def bootstrap(por_pregunta: dict, estadistico, n: int, semilla: int = SEMILLA) -> tuple[float, float] | None:
    """Intervalo percentil al 95 % remuestreando preguntas (por_pregunta: id -> lista de observaciones)."""
    rnd = random.Random(semilla)
    ids = sorted(por_pregunta)
    valores = []
    for _ in range(n):
        muestra = [o for _ in ids for o in por_pregunta[ids[rnd.randrange(len(ids))]]]
        v = estadistico(muestra)
        if v is not None:
            valores.append(v)
    if len(valores) < n * 0.9:
        return None
    valores.sort()
    return valores[int(0.025 * len(valores))], valores[int(0.975 * len(valores)) - 1]


def mcnemar_exacta(b: int, c: int) -> float:
    """Valor p bilateral exacto de McNemar (binomial con p = 0,5 sobre los pares discordantes)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def pct(x) -> str:
    return "n/d" if x is None else f"{100 * x:.1f} %"


def num(x, d=3) -> str:
    return "n/d" if x is None else f"{x:.{d}f}"


# ----------------------------------------------------------------------------- análisis
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preregistro", default="config/analisis_rashomon.json")
    ap.add_argument("--pruebas", action="store_true", help="usa las ejecuciones de prueba")
    args = ap.parse_args()
    pre = json.loads((RAIZ / args.preregistro).read_text(encoding="utf-8"))
    eps_principal = pre["epsilon"]["principal_pp"] / 100
    eps_sens = [e / 100 for e in pre["epsilon"]["sensibilidad_pp"]]

    # Ejecuciones.
    carpetas, filas = {}, {}
    for nombre in pre["configuraciones_agente"] + pre["configuraciones_referencia"]:
        c = ultima_carpeta(nombre, args.pruebas)
        if c is None:
            print(f"Sin ejecución completa: {nombre}")
            continue
        carpetas[nombre], filas[nombre] = c, leer_filas(c)
    agentes = [n for n in pre["configuraciones_agente"] if n in filas]
    if len(agentes) < 2:
        sys.exit("Hacen falta al menos dos configuraciones del agente con ejecución completa.")

    cfg0 = json.loads((RAIZ / "config" / f"{agentes[0]}.json").read_text(encoding="utf-8"))
    preguntas = {p.id: p for p in cargar_preguntas(RAIZ / cfg0["conjunto_evaluacion"], cfg0["filtro"]["hops"],
                                                   cfg0["filtro"]["naturaleza"])}
    reps = sorted({x["repeticion"] for x in filas[agentes[0]]})
    ids = sorted({x["id"] for x in filas[agentes[0]]})
    for n in list(filas):
        claves = {(x["id"], x["repeticion"]) for x in filas[n]}
        if len(claves) != len(filas[n]):
            sys.exit(f"{n}: hay preguntas y repeticiones duplicadas en {carpetas[n].name}; revisa la ejecución.")
        if claves != {(q, r) for q in ids for r in reps}:
            print(f"Aviso: {n} no tiene las mismas preguntas y repeticiones; se excluye.")
            filas.pop(n)
            if n in agentes:
                agentes.remove(n)
    if len(agentes) < 2:
        sys.exit("Hacen falta al menos dos configuraciones del agente con las mismas preguntas y repeticiones.")

    # Respuestas: (config, pregunta, repetición) -> fila y resultado re-ejecutado.
    bd_cfg = cfg0["base_datos"]
    bd = BaseDatos(bd_cfg["servidor"], bd_cfg["nombre"], bd_cfg["driver"], bd_cfg["timeout_s"])
    ejecutor = Ejecutor(bd, RAIZ / "resultados" / "cache_analisis.pkl")
    fila, res = {}, {}
    firmas_distintas = 0
    for n in filas:
        for x in filas[n]:
            k = (n, x["id"], x["repeticion"])
            fila[k] = x
            res[k] = ejecutor.resultado(x["sql_generada"]) if x["estado"] == "ejecutada" else None
            if res[k] is not None and x.get("firma") and len(x["firma"]) == 16:
                if hashlib.sha256(firma(res[k]).encode("utf-8")).hexdigest()[:16] != x["firma"]:
                    firmas_distintas += 1
    ejecutor.guardar()
    bd.cerrar()

    precision = {n: sum(x["correcta"] for x in filas[n]) / len(filas[n]) for n in filas}
    orden = sorted(agentes, key=lambda n: -precision[n])
    mejor = orden[0]

    def conjunto(eps):
        return [n for n in orden if precision[n] >= precision[mejor] - eps - 1e-12]

    def analizar(R: list[str], coincide) -> dict:
        """Métricas de multiplicidad y de H2 para el conjunto R (ordenado de mejor a peor)."""
        m = {"R": R}
        # Desacuerdo por pregunta (pares de configuraciones, misma repetición).
        desac = {}
        for q in ids:
            vals = []
            for r in reps:
                pares = list(combinations(R, 2))
                if pares:
                    vals.append(sum(not coincide(res[(a, q, r)], res[(b, q, r)]) for a, b in pares) / len(pares))
            desac[q] = sum(vals) / len(vals) if vals else 0.0
        m["desacuerdo"] = desac
        # Variabilidad intra-configuración.
        intra = {}
        for n in R:
            for q in ids:
                pares = list(combinations(reps, 2))
                intra[(n, q)] = sum(not coincide(res[(n, q, a)], res[(n, q, b)]) for a, b in pares) / len(pares)
        m["intra"] = intra
        # Resultado mayoritario de cada configuración (grupo más numeroso de sus repeticiones).
        modal = {}
        for n in R:
            for q in ids:
                rs = [res[(n, q, r)] for r in reps]
                g = max(grupos(rs, coincide), key=len)
                modal[(n, q)] = rs[g[0]]
        amb = [q for q in ids if any(not coincide(modal[(n, q)], modal[(mejor, q)]) for n in R if n != mejor)]
        m["ambiguedad"] = len(amb) / len(ids)
        m["discrepancia"] = max((sum(not coincide(modal[(n, q)], modal[(mejor, q)]) for q in ids) / len(ids)
                                 for n in R if n != mejor), default=0.0)
        m["distintos"] = {q: len(grupos([modal[(n, q)] for n in R], coincide)) for q in ids}
        # SQL distintas (normalizadas) entre las ejecuciones correctas de cada pregunta.
        norm = lambda t: re.sub(r"\s+", " ", t.strip().rstrip(";")).lower()  # noqa: E731
        sqls = {q: {norm(fila[(n, q, r)]["sql_generada"]) for n in R for r in reps if fila[(n, q, r)]["correcta"]} for q in ids}
        con = [len(v) for v in sqls.values() if v]
        m["sql_distintas"] = (sum(con) / len(con), max(con)) if con else (None, None)
        # H2: desacuerdo de las demás configuraciones con cada respuesta frente a su corrección.
        obs = defaultdict(list)
        if len(R) > 1:
            for n in R:
                for q in ids:
                    for r in reps:
                        d = sum(not coincide(res[(n, q, r)], res[(o, q, r)]) for o in R if o != n) / (len(R) - 1)
                        obs[q].append((d, not fila[(n, q, r)]["correcta"]))
        todas = [o for q in ids for o in obs[q]]
        f_auc = lambda os: auroc([o[0] for o in os], [o[1] for o in os])  # noqa: E731
        m["auroc"] = f_auc(todas) if todas else None
        m["auroc_ic"] = bootstrap(obs, f_auc, 2000) if todas else None
        m["obs_h2"] = todas
        m["obs_h2_por_pregunta"] = obs
        return m

    def curva(puntos: list[tuple[float, bool]]) -> list[tuple[float, float, float]]:
        """(umbral, cobertura, precisión de las emitidas) emitiendo cuando el acuerdo >= umbral."""
        salida = []
        for t in sorted({a for a, _ in puntos}):
            emit = [c for a, c in puntos if a >= t - 1e-12]
            salida.append((t, len(emit) / len(puntos), sum(emit) / len(emit)))
        return salida

    def control(R: list[str], coincide) -> dict:
        principal, mayoria, auto = [], [], []
        for q in ids:
            for r in reps:
                yo = res[(mejor, q, r)]
                otros = [o for o in R if o != mejor]
                acuerdo = (sum(coincide(yo, res[(o, q, r)]) for o in otros) / len(otros)) if otros else 1.0
                principal.append((acuerdo, fila[(mejor, q, r)]["correcta"]))
                rs = [res[(n, q, r)] for n in R]
                g = max(grupos(rs, coincide), key=len)
                mayoria.append((len(g) / len(R), fila[(R[g[0]], q, r)]["correcta"]))
                propias = [res[(mejor, q, o)] for o in reps if o != r]
                auto.append((sum(coincide(yo, p) for p in propias) / len(propias), fila[(mejor, q, r)]["correcta"]))
        return {"principal": curva(principal), "mayoria": curva(mayoria), "autoconsistencia": curva(auto)}

    proyeccion, exacta = Coincidencia("proyeccion"), Coincidencia("exacta")
    R = conjunto(eps_principal)
    m = analizar(R, proyeccion)
    m_exacta = analizar(R, exacta)
    ctrl = control(R, proyeccion)
    lr = logistica([o[0] for o in m["obs_h2"]], [o[1] for o in m["obs_h2"]]) if len(R) > 1 else None
    lr_ic = bootstrap(m["obs_h2_por_pregunta"],
                      lambda os: (lambda b: b and b[1])(logistica([o[0] for o in os], [o[1] for o in os])), 300) \
        if len(R) > 1 else None
    sens = []
    for e in eps_sens:
        Re = conjunto(e)
        me = analizar(Re, proyeccion)
        sens.append({"eps_pp": round(e * 100, 1), "n": len(Re), "ambiguedad": me["ambiguedad"], "discrepancia": me["discrepancia"],
                     "desacuerdo_medio": sum(me["desacuerdo"].values()) / len(ids), "auroc": me["auroc"]})

    # H1: agente zero-shot con DDL frente a la referencia de su modelo.
    h1 = []
    rnd = random.Random(SEMILLA)
    for modelo in ("haiku", "gpt", "gemini"):
        a, b = f"exp_agente_{modelo}_zs_ddl", f"referencia_{modelo}_120"
        if a not in filas or b not in filas:
            continue
        mayor = lambda n, q: sum(fila[(n, q, r)]["correcta"] for r in reps) * 2 > len(reps)  # noqa: E731
        solo_a = sum(1 for q in ids if mayor(a, q) and not mayor(b, q))
        solo_b = sum(1 for q in ids if mayor(b, q) and not mayor(a, q))
        media = lambda n, q: sum(fila[(n, q, r)]["correcta"] for r in reps) / len(reps)  # noqa: E731
        difs = [media(a, q) - media(b, q) for q in ids]
        boot = sorted(sum(difs[rnd.randrange(len(ids))] for _ in ids) / len(ids) for _ in range(10000))
        trazables = sum(1 for x in filas[a] if x["sql_generada"].strip()) / len(filas[a])
        h1.append({"modelo": modelo, "agente": precision[a], "referencia": precision[b], "diferencia": sum(difs) / len(ids),
                   "ic95": (boot[250], boot[9749]), "solo_agente": solo_a, "solo_referencia": solo_b,
                   "p_mcnemar": mcnemar_exacta(solo_a, solo_b), "trazabilidad": trazables})

    # ------------------------------------------------------------------------- salida
    marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    salida = RAIZ / "resultados" / f"analisis_rashomon_{marca}{'_prueba' if args.pruebas else ''}"
    salida.mkdir(parents=True)
    tipo = lambda q: f"{preguntas[q].hops} {preguntas[q].naturaleza.lower()}" if q in preguntas else "?"  # noqa: E731
    with open(salida / "por_pregunta.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "tipo", "ambigua", "desacuerdo", "desacuerdo_exacta", "resultados_distintos", "intra_media",
                    "aciertos_conjunto"])
        for q in ids:
            w.writerow([q, tipo(q), preguntas[q].ambigua if q in preguntas else "", f"{m['desacuerdo'][q]:.4f}",
                        f"{m_exacta['desacuerdo'][q]:.4f}", m["distintos"][q],
                        f"{sum(m['intra'][(n, q)] for n in R) / len(R):.4f}",
                        sum(fila[(n, q, r)]["correcta"] for n in R for r in reps)])

    def media_grupo(d: dict, qs) -> float | None:
        qs = list(qs)
        return sum(d[q] for q in qs) / len(qs) if qs else None

    intra_q = {q: sum(m["intra"][(n, q)] for n in R) / len(R) for q in ids}
    L = [f"# Análisis del efecto Rashomon{' (EJECUCIONES DE PRUEBA)' if args.pruebas else ''}", "",
         f"Preregistro: `{args.preregistro}` (fijado el {pre['fecha_registro']}). Generado el {datetime.datetime.now():%d-%m-%Y %H:%M}.",
         f"Preguntas: {len(ids)} · repeticiones: {len(reps)} · resultados re-ejecutados con firma distinta de la registrada: {firmas_distintas}", "",
         "## 1. Precisión de ejecución por configuración", "", "| Configuración | Precisión | Carpeta |", "|---|---|---|"]
    for n in orden + [x for x in pre["configuraciones_referencia"] if x in filas]:
        L.append(f"| {n} | {pct(precision[n])} | {carpetas[n].name} |")
    L += ["", f"## 2. Conjunto Rashomon (ε = {eps_principal * 100:.0f} pp)", "",
          f"Mejor configuración: **{mejor}** ({pct(precision[mejor])}). Umbral: {pct(precision[mejor] - eps_principal)}.",
          f"Miembros ({len(R)}): " + ", ".join(R), "",
          "## 3. Multiplicidad", "", "| Métrica | Coincidencia por proyección | Igualdad exacta |", "|---|---|---|",
          f"| Tasa media de desacuerdo por pregunta | {pct(sum(m['desacuerdo'].values()) / len(ids))} | {pct(sum(m_exacta['desacuerdo'].values()) / len(ids))} |",
          f"| Preguntas con algún desacuerdo | {sum(1 for v in m['desacuerdo'].values() if v > 0)} | {sum(1 for v in m_exacta['desacuerdo'].values() if v > 0)} |",
          f"| Ambigüedad (Marx et al., 2020) | {pct(m['ambiguedad'])} | {pct(m_exacta['ambiguedad'])} |",
          f"| Discrepancia (Marx et al., 2020) | {pct(m['discrepancia'])} | {pct(m_exacta['discrepancia'])} |",
          f"| Resultados distintos por pregunta (media / máx.) | {sum(m['distintos'].values()) / len(ids):.2f} / {max(m['distintos'].values())} | "
          f"{sum(m_exacta['distintos'].values()) / len(ids):.2f} / {max(m_exacta['distintos'].values())} |",
          f"| SQL distintas entre las ejecuciones correctas de una pregunta (media / máx.) | {num(m['sql_distintas'][0], 2)} / {m['sql_distintas'][1]} | — |", "",
          "Distribución del número de resultados distintos: " + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(m['distintos'].values()).items())), "",
          "## 4. Fuentes de variabilidad", "", "| Grupo | Preguntas | Intra-configuración | Inter-configuración |", "|---|---|---|---|"]
    grupos_q = [("Todas", ids), ("Ambiguas", [q for q in ids if preguntas[q].ambigua]), ("No ambiguas", [q for q in ids if not preguntas[q].ambigua])]
    grupos_q += [(t, [q for q in ids if tipo(q) == t]) for t in sorted({tipo(q) for q in ids})]
    for nombre_g, qs in grupos_q:
        L.append(f"| {nombre_g} | {len(qs)} | {pct(media_grupo(intra_q, qs))} | {pct(media_grupo(m['desacuerdo'], qs))} |")
    L += ["", "Intra-configuración por configuración: " + ", ".join(f"{n} {pct(sum(m['intra'][(n, q)] for q in ids) / len(ids))}" for n in R), "",
          "## 5. H2: desacuerdo y errores", "",
          f"- AUROC del desacuerdo para detectar respuestas incorrectas: **{num(m['auroc'])}** "
          f"(IC 95 %: {num(m['auroc_ic'][0]) if m['auroc_ic'] else 'n/d'}–{num(m['auroc_ic'][1]) if m['auroc_ic'] else 'n/d'}); "
          f"con igualdad exacta: {num(m_exacta['auroc'])}",
          f"- Regresión logística (incorrecta ~ desacuerdo): pendiente {num(lr[1]) if lr else 'n/d'} "
          f"(IC 95 % bootstrap: {num(lr_ic[0]) if lr_ic else 'n/d'}–{num(lr_ic[1]) if lr_ic else 'n/d'})", ""]
    obs = m["obs_h2"]
    if obs:
        L += ["| Desacuerdo de las demás configuraciones | Respuestas | Incorrectas |", "|---|---|---|"]
        for lo, hi, et in [(0, 0, "0 (todas coinciden)"), (1e-9, 0.25, "(0, 25 %]"), (0.25 + 1e-9, 0.5, "(25 %, 50 %]"),
                           (0.5 + 1e-9, 0.75, "(50 %, 75 %]"), (0.75 + 1e-9, 1, "(75 %, 100 %]")]:
            sel = [o for o in obs if lo - 1e-12 <= o[0] <= hi + 1e-12]
            if sel:
                L.append(f"| {et} | {len(sel)} | {pct(sum(o[1] for o in sel) / len(sel))} |")
    L += ["", "## 6. Mecanismo de control (precisión frente a cobertura)", "",
          f"Sin control, la mejor configuración responde siempre con una precisión de {pct(precision[mejor])}.", ""]
    for clave, titulo in [("principal", "Mejor configuración; se abstiene si coinciden con ella menos de τ de las demás del conjunto"),
                          ("mayoria", "Resultado mayoritario del conjunto; se abstiene si su proporción es inferior a τ"),
                          ("autoconsistencia", "Mejor configuración; se abstiene si coinciden con ella menos de τ de sus otras repeticiones")]:
        L += [f"**{titulo}**", "", "| τ | Cobertura | Precisión de las emitidas |", "|---|---|---|"]
        L += [f"| {t:.2f} | {pct(c)} | {pct(p)} |" for t, c, p in ctrl[clave]]
        L.append("")
    L += ["## 7. Sensibilidad a ε", "", "| ε (pp) | Configuraciones | Ambigüedad | Discrepancia | Desacuerdo medio | AUROC |", "|---|---|---|---|---|---|"]
    L += [f"| {s['eps_pp']} | {s['n']} | {pct(s['ambiguedad'])} | {pct(s['discrepancia'])} | {pct(s['desacuerdo_medio'])} | {num(s['auroc'])} |" for s in sens]
    L += ["", "## 8. H1: agente frente a la configuración de referencia (mismo prompt, zero-shot con DDL)", "",
          "| Modelo | Agente | Referencia | Diferencia (IC 95 %) | Solo agente / solo referencia | p (McNemar) | Trazabilidad |", "|---|---|---|---|---|---|---|"]
    L += [f"| {h['modelo']} | {pct(h['agente'])} | {pct(h['referencia'])} | {h['diferencia'] * 100:+.1f} pp ({h['ic95'][0] * 100:+.1f} a {h['ic95'][1] * 100:+.1f}) | "
          f"{h['solo_agente']} / {h['solo_referencia']} | {h['p_mcnemar']:.4f} | {pct(h['trazabilidad'])} |" for h in h1]
    (salida / "informe.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (salida / "metricas.json").write_text(json.dumps({
        "precision": precision, "mejor": mejor, "conjunto": R, "epsilon_pp": eps_principal * 100,
        "desacuerdo_medio": sum(m["desacuerdo"].values()) / len(ids), "sql_distintas": m["sql_distintas"],
        "desacuerdo_medio_exacta": sum(m_exacta["desacuerdo"].values()) / len(ids), "ambiguedad_exacta": m_exacta["ambiguedad"],
        "discrepancia_exacta": m_exacta["discrepancia"], "auroc_exacta": m_exacta["auroc"], "ambiguedad": m["ambiguedad"], "discrepancia": m["discrepancia"],
        "auroc": m["auroc"], "auroc_ic": m["auroc_ic"], "logistica": lr, "logistica_ic": lr_ic, "control": ctrl,
        "sensibilidad": sens, "h1": h1, "carpetas": {n: c.name for n, c in carpetas.items()}}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(L))
    print(f"\nResultados en: {salida}")


if __name__ == "__main__":
    main()
