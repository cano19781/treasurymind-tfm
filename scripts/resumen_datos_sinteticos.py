"""Resumen estadístico de los datos sintéticos (Tabla 14 de la memoria).

Lee de la base de datos sintética las principales variables numéricas y muestra, para cada una,
el número de observaciones con valor (n), la media, la desviación típica muestral, el mínimo,
los cuartiles y el máximo. Solo lee datos: cada consulta se deshace al terminar.

Uso:
    python scripts/resumen_datos_sinteticos.py
    python scripts/resumen_datos_sinteticos.py --config config/piloto.json
"""
import argparse
import datetime
import json
import statistics
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from treasurymind.db import BaseDatos  # noqa: E402

FECHA_REF = "2026-04-30"

# (variable, consulta que devuelve una columna con los valores, ya en la unidad indicada)
VARIABLES = [
    ("Nominal de las posiciones (mill. EUR)",
     f"SELECT NominalEUR / 1e6 FROM Agentes.FactPosicion WHERE FechaPosicion = '{FECHA_REF}'"),
    ("Valor de mercado (mill. EUR)",
     f"SELECT ValorMercadoEUR / 1e6 FROM Agentes.FactValoracion WHERE FechaValoracion = '{FECHA_REF}'"),
    ("Plusvalías/minusvalías latentes (mill. EUR)",
     f"SELECT PlusMinusEUR / 1e6 FROM Agentes.FactValoracion WHERE FechaValoracion = '{FECHA_REF}'"),
    ("TIR (%)",
     f"SELECT TIR * 100 FROM Agentes.FactValoracion WHERE FechaValoracion = '{FECHA_REF}'"),
    ("Duración modificada (años)",
     f"SELECT ModifiedDuration FROM Agentes.FactRiesgo WHERE FechaRiesgo = '{FECHA_REF}'"),
    ("DV01 (miles EUR)",
     f"SELECT DV01 / 1e3 FROM Agentes.FactRiesgo WHERE FechaRiesgo = '{FECHA_REF}'"),
    ("Efectividad de las coberturas (%)",
     f"SELECT Efectividad * 100 FROM Agentes.FactCobertura WHERE FechaCobertura = '{FECHA_REF}'"),
    ("Rentabilidad YTD instrumentos de mercado (%)",
     f"SELECT RentabilidadYTD * 100 FROM Agentes.FactPrecioMercado WHERE FechaPrecio = '{FECHA_REF}'"),
    ("Nominal de las operaciones (mill., divisa)",
     "SELECT Nominal / 1e6 FROM Agentes.FactOperacion"),
    ("Importe de los flujos de caja (miles EUR)",
     "SELECT ImporteEUR / 1e3 FROM Agentes.FactCashFlow"),
    ("TVPI fondos alternativos 31-03-2026",
     "SELECT TVPI FROM Agentes.FactMetricasFondoAlternativo WHERE Fecha = '2026-03-31'"),
    ("Inflación anual 2010-2025 (p. p.)",
     "SELECT InflacionPct FROM Agentes.FactInflacionAnual WHERE Anio BETWEEN 2010 AND 2025"),
]

COLUMNAS = ["n", "media", "desv.", "mín.", "25 %", "mediana", "75 %", "máx."]


def resumen(valores):
    v = sorted(float(x) for x in valores if x is not None)
    q1, q2, q3 = statistics.quantiles(v, n=4, method="inclusive")
    return [len(v), statistics.mean(v), statistics.stdev(v), v[0], q1, q2, q3, v[-1]]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=str(RAIZ / "config" / "piloto.json"))
    args = parser.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))["base_datos"]
    bd = BaseDatos(cfg["servidor"], cfg["nombre"], cfg["driver"], cfg["timeout_s"])

    ancho = max(len(nombre) for nombre, _ in VARIABLES)
    print(f"Resumen estadístico de los datos sintéticos - base {cfg['nombre']}")
    print(f"Fecha de referencia: {FECHA_REF}   Ejecutado: {datetime.datetime.now():%d-%m-%Y %H:%M}")
    print()
    print(f"{'variable':<{ancho}}" + "".join(f"{c:>10}" for c in COLUMNAS))
    print("-" * (ancho + 10 * len(COLUMNAS)))
    for nombre, sql in VARIABLES:
        filas = bd.ejecutar(sql).filas
        n, *est = resumen(f[0] for f in filas)
        print(f"{nombre:<{ancho}}{n:>10}" + "".join(f"{x:>10.2f}" for x in est))

    print()
    print("Filas por tabla de hechos:")
    tablas = ["FactPosicion", "FactValoracion", "FactContabilidad", "FactRiesgo", "FactCobertura",
              "FactOperacion", "FactCashFlow", "FactPrecioMercado", "FactInflacionAnual",
              "FactMetricasFondoAlternativo", "FactComisionGestion", "FactCalendarioCall"]
    for t in tablas:
        total = bd.ejecutar(f"SELECT COUNT(*) FROM Agentes.{t}").filas[0][0]
        print(f"  {t:<32}{total:>8}")
    bd.cerrar()


if __name__ == "__main__":
    main()
