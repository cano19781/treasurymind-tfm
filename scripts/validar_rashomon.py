"""Validación cruzada del análisis Rashomon (comprobación de robustez posterior al preregistro).

En el análisis principal (analizar_rashomon.py) el conjunto Rashomon y su mejor configuración se eligen con las
mismas 120 preguntas con las que después se evalúan H2 y el mecanismo de control. Este script separa ambas
funciones: en cada partición aleatoria, estratificada por tipo de pregunta, la mitad de selección fija la mejor
configuración y el conjunto Rashomon (con el mismo ε del preregistro) y la mitad de evaluación, no utilizada en
la selección, mide el AUROC del desacuerdo y la precisión y cobertura de la regla de abstención.

Usa las mismas ejecuciones, la misma caché de resultados y el mismo criterio de coincidencia (proyección) que el
análisis principal. Escribe un informe en resultados/validacion_rashomon_<fecha>/.

Uso:
    python scripts/validar_rashomon.py                  # 1.000 particiones
    python scripts/validar_rashomon.py --particiones 200
"""
import argparse
import datetime
import json
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))

from analizar_rashomon import (Coincidencia, Ejecutor, auroc, leer_filas,  # noqa: E402
                               ultima_carpeta)
from treasurymind.dataset import cargar_preguntas  # noqa: E402
from treasurymind.db import BaseDatos  # noqa: E402

SEMILLA = 20261222


def percentil(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    i = int(k)
    return xs[i] if i + 1 >= len(xs) else xs[i] + (xs[i + 1] - xs[i]) * (k - i)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preregistro", default="config/analisis_rashomon.json")
    ap.add_argument("--particiones", type=int, default=1000)
    args = ap.parse_args()
    pre = json.loads((RAIZ / args.preregistro).read_text(encoding="utf-8"))
    eps = pre["epsilon"]["principal_pp"] / 100

    filas = {}
    for n in pre["configuraciones_agente"]:
        c = ultima_carpeta(n, False)
        if c is None:
            sys.exit(f"Sin ejecución completa: {n}")
        filas[n] = leer_filas(c)
    agentes = list(filas)
    cfg0 = json.loads((RAIZ / "config" / f"{agentes[0]}.json").read_text(encoding="utf-8"))
    preguntas = {p.id: p for p in cargar_preguntas(RAIZ / cfg0["conjunto_evaluacion"], cfg0["filtro"]["hops"],
                                                   cfg0["filtro"]["naturaleza"])}
    reps = sorted({x["repeticion"] for x in filas[agentes[0]]})
    ids = sorted({x["id"] for x in filas[agentes[0]]})

    bd_cfg = cfg0["base_datos"]
    bd = BaseDatos(bd_cfg["servidor"], bd_cfg["nombre"], bd_cfg["driver"], bd_cfg["timeout_s"])
    ejecutor = Ejecutor(bd, RAIZ / "resultados" / "cache_analisis.pkl")
    ok, res = {}, {}
    for n in agentes:
        for x in filas[n]:
            k = (n, x["id"], x["repeticion"])
            ok[k] = x["correcta"]
            res[k] = ejecutor.resultado(x["sql_generada"]) if x["estado"] == "ejecutada" else None
    nuevas = ejecutor.nuevas
    ejecutor.guardar()
    bd.cerrar()
    coincide = Coincidencia("proyeccion")

    # Coincidencias precalculadas entre configuraciones para cada pregunta y repetición.
    co = {}
    for q in ids:
        for r in reps:
            for i, a in enumerate(agentes):
                for b in agentes[i + 1:]:
                    co[(a, b, q, r)] = co[(b, a, q, r)] = coincide(res[(a, q, r)], res[(b, q, r)])

    def precision(n, qs):
        return sum(ok[(n, q, r)] for q in qs for r in reps) / (len(qs) * len(reps))

    def evaluar(R, mejor, qs):
        obs = [(sum(not co[(n, o, q, r)] for o in R if o != n) / (len(R) - 1), not ok[(n, q, r)])
               for n in R for q in qs for r in reps]
        a = auroc([d for d, _ in obs], [e for _, e in obs])
        base = precision(mejor, qs)
        emit = [ok[(mejor, q, r)] for q in qs for r in reps
                if all(co[(mejor, o, q, r)] for o in R if o != mejor)]
        cob = len(emit) / (len(qs) * len(reps))
        prec = sum(emit) / len(emit) if emit else None
        return a, base, cob, prec

    # Estratos: tipo de pregunta (hops × naturaleza) y ambigüedad.
    estratos = defaultdict(list)
    for q in ids:
        p = preguntas[q]
        estratos[(p.hops, p.naturaleza, p.ambigua)].append(q)

    rng = random.Random(SEMILLA)
    conjuntos, mejores, aucs, bases, cobs, precs, ganancias = Counter(), Counter(), [], [], [], [], []
    sin_auc = 0
    for _ in range(args.particiones):
        sel, ev = [], []
        for qs in estratos.values():
            qs = qs[:]
            rng.shuffle(qs)
            m = len(qs) // 2 + (rng.random() < 0.5 if len(qs) % 2 else 0)
            sel += qs[:m]
            ev += qs[m:]
        p = {n: precision(n, sel) for n in agentes}
        mejor = max(agentes, key=lambda n: p[n])
        R = [n for n in agentes if p[n] >= p[mejor] - eps - 1e-12]
        conjuntos[tuple(sorted(R))] += 1
        mejores[mejor] += 1
        if len(R) < 2:
            sin_auc += 1
            continue
        a, base, cob, prec = evaluar(R, mejor, ev)
        aucs.append(a)
        bases.append(base)
        cobs.append(cob)
        if prec is not None:
            precs.append(prec)
            ganancias.append(prec - base)

    # Referencia: análisis completo, seleccionando y evaluando con las 120 preguntas.
    pc = {n: precision(n, ids) for n in agentes}
    mejor_c = max(agentes, key=lambda n: pc[n])
    R_c = [n for n in agentes if pc[n] >= pc[mejor_c] - eps - 1e-12]
    a_c, base_c, cob_c, prec_c = evaluar(R_c, mejor_c, ids)

    def resumen(xs):
        return {"mediana": statistics.median(xs), "p2_5": percentil(xs, 0.025), "p97_5": percentil(xs, 0.975)}

    n_ok = len(aucs)
    m = {
        "particiones": args.particiones, "semilla": SEMILLA, "epsilon": eps,
        "sql_reejecutadas_fuera_de_cache": nuevas,
        "completo": {"conjunto": R_c, "mejor": mejor_c, "auroc": a_c, "precision_sin_control": base_c,
                     "cobertura_tau1": cob_c, "precision_tau1": prec_c},
        "conjuntos": {" + ".join(k): v for k, v in conjuntos.most_common()},
        "mejor_configuracion": dict(mejores.most_common()),
        "particiones_con_conjunto_de_una_sola_configuracion": sin_auc,
        "auroc": resumen(aucs), "auroc_mayor_0_5": sum(a > 0.5 for a in aucs) / n_ok,
        "precision_sin_control": resumen(bases), "cobertura_tau1": resumen(cobs),
        "precision_tau1": resumen(precs), "ganancia_precision_pp": resumen([g * 100 for g in ganancias]),
        "ganancia_positiva": sum(g > 0 for g in ganancias) / len(ganancias),
    }
    salida = RAIZ / "resultados" / f"validacion_rashomon_{datetime.datetime.now():%Y%m%d_%H%M%S}"
    salida.mkdir(parents=True)
    (salida / "metricas.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")

    f = lambda x: f"{100 * x:.1f} %".replace(".", ",")  # noqa: E731
    g = lambda x: f"{x:.3f}".replace(".", ",")  # noqa: E731
    L = ["# Validación cruzada del análisis Rashomon", "",
         f"{args.particiones} particiones aleatorias de las {len(ids)} preguntas en dos mitades, estratificadas por "
         f"tipo de pregunta y ambigüedad (semilla {SEMILLA}). La mitad de selección fija la mejor configuración y el "
         f"conjunto Rashomon (ε = {eps * 100:.0f} pp); la mitad de evaluación mide H2 y el mecanismo de control.", "",
         "## Composición del conjunto en la mitad de selección", ""]
    P = args.particiones
    igual = conjuntos.get(tuple(sorted(R_c)), 0) / P
    solo_haiku = sum(v for k, v in conjuntos.items() if all("haiku" in n for n in k)) / P
    mejor_haiku = sum(v for k, v in mejores.items() if "haiku" in k) / P
    L += [f"- Igual al del análisis completo: {f(igual)} de las particiones.",
          f"- Formado solo por configuraciones de Claude Haiku 5.5: {f(solo_haiku)}.",
          f"- Mejor configuración de Claude Haiku 5.5: {f(mejor_haiku)}.", "",
          "| Conjunto (10 más frecuentes) | Particiones |", "|---|---|"]
    L += [f"| {' + '.join(k)} | {f(v / P)} |" for k, v in conjuntos.most_common(10)]
    m.update(conjunto_igual_al_completo=igual, conjunto_solo_haiku=solo_haiku, mejor_haiku=mejor_haiku)
    (salida / "metricas.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    L += ["", "| Mejor configuración | Particiones |", "|---|---|"]
    L += [f"| {k} | {f(v / args.particiones)} |" for k, v in mejores.most_common()]
    L += ["", "## Resultados en la mitad de evaluación (mediana e intervalo del 2,5 % al 97,5 % de las particiones)", "",
          "| Métrica | Validación cruzada | Análisis completo (120 preguntas) |", "|---|---|---|",
          f"| AUROC del desacuerdo | {g(m['auroc']['mediana'])} ({g(m['auroc']['p2_5'])}–{g(m['auroc']['p97_5'])}) | {g(a_c)} |",
          f"| Precisión sin control | {f(m['precision_sin_control']['mediana'])} ({f(m['precision_sin_control']['p2_5'])}–{f(m['precision_sin_control']['p97_5'])}) | {f(base_c)} |",
          f"| Cobertura con τ = 1 | {f(m['cobertura_tau1']['mediana'])} ({f(m['cobertura_tau1']['p2_5'])}–{f(m['cobertura_tau1']['p97_5'])}) | {f(cob_c)} |",
          f"| Precisión con τ = 1 | {f(m['precision_tau1']['mediana'])} ({f(m['precision_tau1']['p2_5'])}–{f(m['precision_tau1']['p97_5'])}) | {f(prec_c)} |",
          f"| Ganancia de precisión (pp) | {m['ganancia_precision_pp']['mediana']:.1f} ({m['ganancia_precision_pp']['p2_5']:.1f}–{m['ganancia_precision_pp']['p97_5']:.1f}) | {100 * (prec_c - base_c):.1f} |".replace(".", ","),
          "", f"AUROC > 0,5 en el {f(m['auroc_mayor_0_5'])} de las particiones; ganancia de precisión positiva en el "
          f"{f(m['ganancia_positiva'])}. Particiones con un conjunto de una sola configuración: {sin_auc}."]
    (salida / "informe.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nEscrito en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
