"""Precisión de ejecución: compara el resultado de la SQL generada con el de la SQL de referencia.

Criterio principal (hoja «Convenciones» del conjunto de evaluación, v3): una respuesta es correcta si
cada columna de la referencia aparece entre las columnas generadas y, proyectadas sobre esas columnas,
las filas coinciden con las de la referencia. Se admiten columnas adicionales y no se tienen en cuenta
los nombres ni el orden de las columnas, ni el orden de las filas salvo en las consultas con TOP.

Se calculan además dos variantes para el análisis:
- mismas columnas: el conjunto de filas coincide sin admitir columnas adicionales (criterio principal
  del piloto con el conjunto v2);
- estricta: mismas columnas en el mismo orden.
"""
import datetime
import decimal
import re
from collections import Counter

from .db import Resultado


def normalizar(valor) -> str:
    if valor is None:
        return "NULL"
    if isinstance(valor, bool):
        return str(int(valor))
    if isinstance(valor, (int, float, decimal.Decimal)):
        return f"{round(float(valor), 2):.2f}".replace("-0.00", "0.00")
    if isinstance(valor, datetime.datetime):
        return valor.date().isoformat() if valor.time() == datetime.time(0) else valor.isoformat(sep=" ")
    if isinstance(valor, datetime.date):
        return valor.isoformat()
    return str(valor).strip()


def es_ordenada(sql_referencia: str) -> bool:
    return re.search(r"\bTOP\b", sql_referencia, flags=re.IGNORECASE) is not None


def _filas(res: Resultado, ordenar_columnas: bool) -> list[tuple]:
    filas = [tuple(normalizar(v) for v in f) for f in res.filas]
    return [tuple(sorted(f)) for f in filas] if ordenar_columnas else filas


def _iguales(a: list, b: list, ordenada: bool) -> bool:
    return a == b if ordenada else Counter(a) == Counter(b)


def comparar(referencia: Resultado, generada: Resultado, ordenada: bool = False) -> dict:
    mismas_columnas = _iguales(_filas(referencia, True), _filas(generada, True), ordenada)
    estricta = (len(referencia.columnas) == len(generada.columnas)
                and _iguales(_filas(referencia, False), _filas(generada, False), ordenada))
    principal = mismas_columnas or _proyeccion(referencia, generada, ordenada)
    return {"principal": principal, "mismas_columnas": mismas_columnas, "estricta": estricta}


def _proyeccion(referencia: Resultado, generada: Resultado, ordenada: bool) -> bool:
    """¿Hay columnas generadas (una por cada columna de la referencia) cuyas filas coinciden con la referencia?

    Primero se buscan, para cada columna de la referencia, las columnas generadas con los mismos valores;
    después se prueba cada asignación posible comprobando las filas completas, de modo que los valores
    deben aparecer emparejados en las mismas filas y no solo en las mismas columnas.
    """
    if len(referencia.filas) != len(generada.filas) or len(generada.columnas) < len(referencia.columnas):
        return False
    norm_ref = [tuple(normalizar(v) for v in f) for f in referencia.filas]
    norm_gen = [tuple(normalizar(v) for v in f) for f in generada.filas]

    def columna(filas, j):
        valores = [f[j] for f in filas]
        return valores if ordenada else Counter(valores)

    cols_gen = [columna(norm_gen, j) for j in range(len(generada.columnas))]
    candidatas = []
    for i in range(len(referencia.columnas)):
        objetivo = columna(norm_ref, i)
        c = [j for j, col in enumerate(cols_gen) if col == objetivo]
        if not c:
            return False
        candidatas.append(c)
    objetivo_filas = norm_ref if ordenada else Counter(norm_ref)

    def probar(i: int, usadas: tuple) -> bool:
        if i == len(candidatas):
            proyectadas = [tuple(f[j] for j in usadas) for f in norm_gen]
            return (proyectadas if ordenada else Counter(proyectadas)) == objetivo_filas
        return any(probar(i + 1, usadas + (j,)) for j in candidatas[i] if j not in usadas)

    return probar(0, ())


def firma(res: Resultado) -> str:
    """Huella del resultado completo (filas y valores), para medir el acuerdo entre repeticiones."""
    return repr(sorted(Counter(_filas(res, True)).items()))


def coinciden(a: Resultado | None, b: Resultado | None) -> bool:
    """Coincidencia entre dos resultados sin usar la referencia: uno es una proyección del otro.

    Es el criterio del análisis del efecto Rashomon (config/analisis_rashomon.json): las diferencias solo en
    columnas adicionales, nombres u orden de columnas no cuentan como desacuerdo. Un resultado ausente (consulta
    rechazada o con error) no coincide con ningún otro.
    """
    if a is None or b is None:
        return False
    return firma(a) == firma(b) or comparar(a, b)["principal"] or comparar(b, a)["principal"]
