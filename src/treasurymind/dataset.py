"""Lectura del conjunto de evaluación (data/ground-truth_v*.xlsx)."""
import warnings
from dataclasses import dataclass
from pathlib import Path

import openpyxl

# Filas de la hoja «Convenciones» que describen la evaluación y no el dominio:
# no se incluyen en el prompt del modelo.
_CONVENCIONES_DE_EVALUACION = {
    "Fecha de referencia", "Resultado esperado", "Hops", "Naturaleza",
    "Corrección (precisión de ejecución)", "Preguntas ambiguas",
}


@dataclass
class Pregunta:
    id: str
    hops: str
    naturaleza: str
    texto: str
    tablas: str
    ambigua: bool
    interpretaciones: str
    sql_referencia: str


def _libro(ruta: Path):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # aviso de estilos de openpyxl, irrelevante
        return openpyxl.load_workbook(ruta, read_only=True)


def cargar_preguntas(ruta: Path, hops: str | None = None, naturaleza: str | None = None) -> list[Pregunta]:
    hoja = _libro(ruta)["Preguntas"]
    filas = list(hoja.iter_rows(values_only=True))
    cabecera = {nombre: i for i, nombre in enumerate(filas[0])}
    preguntas = []
    for f in filas[1:]:
        if not f[cabecera["ID"]]:
            continue
        p = Pregunta(
            id=f[cabecera["ID"]],
            hops=f[cabecera["Hops"]],
            naturaleza=f[cabecera["Naturaleza"]],
            texto=f[cabecera["Pregunta"]],
            tablas=f[cabecera["Tablas"]] or "",
            ambigua=(f[cabecera["¿Ambigua?"]] == "Sí"),
            interpretaciones=f[cabecera["Interpretaciones alternativas"]] or "",
            sql_referencia=f[cabecera["SQL de referencia (T-SQL)"]],
        )
        if (hops is None or p.hops == hops) and (naturaleza is None or p.naturaleza == naturaleza):
            preguntas.append(p)
    return preguntas


def cargar_convenciones(ruta: Path) -> list[tuple[str, str]]:
    hoja = _libro(ruta)["Convenciones"]
    filas = list(hoja.iter_rows(values_only=True))[1:]
    return [(a, c) for a, c in filas if a and a not in _CONVENCIONES_DE_EVALUACION]
