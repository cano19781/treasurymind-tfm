"""Precisión de ejecución: compara el resultado de la SQL generada con el de la SQL de referencia.

Criterio principal (hoja «Convenciones» del conjunto de evaluación): una respuesta es correcta si
el conjunto de filas coincide comparando valores, no nombres de columna, y sin tener en cuenta el
orden de las filas, salvo en las consultas con TOP. Para no depender del orden de las columnas,
cada fila se representa por la lista ordenada de sus valores normalizados.

Se calculan además dos variantes para el análisis:
- estricta: mismas columnas en el mismo orden;
- flexible: cada columna de la referencia aparece, con los mismos valores, entre las columnas
  generadas, aunque la consulta generada devuelva columnas adicionales.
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
    principal = _iguales(_filas(referencia, True), _filas(generada, True), ordenada)
    estricta = (len(referencia.columnas) == len(generada.columnas)
                and _iguales(_filas(referencia, False), _filas(generada, False), ordenada))
    return {"principal": principal, "estricta": estricta, "flexible": principal or _flexible(referencia, generada, ordenada)}


def _flexible(referencia: Resultado, generada: Resultado, ordenada: bool) -> bool:
    if len(referencia.filas) != len(generada.filas):
        return False
    def columna(res, j):
        valores = [normalizar(f[j]) for f in res.filas]
        return valores if ordenada else Counter(valores)
    disponibles = [columna(generada, j) for j in range(len(generada.columnas))]
    for i in range(len(referencia.columnas)):
        objetivo = columna(referencia, i)
        if objetivo in disponibles:
            disponibles.remove(objetivo)
        else:
            return False
    return True


def firma(res: Resultado) -> str:
    """Huella del resultado según el criterio principal, para medir el acuerdo entre repeticiones."""
    return repr(sorted(Counter(_filas(res, True)).items()))
