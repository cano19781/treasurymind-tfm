"""Herramientas del agente (ciclo de razonamiento y acción).

Las definiciones usan JSON Schema y no dependen del proveedor del modelo, de modo que pueden
ofrecerse igual a Claude, GPT o Gemini. Todas son de solo lectura: la ejecución de SQL pasa por
la misma validación y la misma transacción deshecha que la configuración de referencia.
"""
import re

import pyodbc

from .db import SQLRechazada

FILAS_DEVUELTAS = 20          # filas que ve el modelo al ejecutar una consulta
MAX_CARACTERES_RESULTADO = 6000

DEFINICIONES = [
    {
        "name": "consultar_esquema",
        "description": (
            "Devuelve la definición (DDL) de las tablas indicadas: columnas, tipos, claves, comentarios "
            "y valores admitidos. Úsala para comprobar los nombres exactos de columnas y relaciones "
            "antes de escribir la consulta. Con una lista vacía devuelve los nombres de todas las tablas."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tablas": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Nombres de tabla, con o sin el esquema (por ejemplo, Agentes.FactPosicion o FactPosicion).",
                }
            },
            "required": ["tablas"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ejecutar_sql",
        "description": (
            "Ejecuta una consulta T-SQL de solo lectura (una única sentencia SELECT o WITH) sobre la base de "
            f"datos y devuelve las columnas, el número total de filas y las {FILAS_DEVUELTAS} primeras filas, "
            "o el mensaje de error. Úsala para comprobar valores de los datos o para verificar la consulta "
            "final antes de darla por buena."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"sql": {"type": "string", "description": "Consulta SELECT o WITH."}},
            "required": ["sql"],
            "additionalProperties": False,
        },
    },
]


def separar_tablas(ddl: str) -> dict[str, str]:
    """Divide el DDL en un diccionario {nombre en minúsculas sin esquema: CREATE TABLE ...}."""
    tablas = {}
    for bloque in re.findall(r"CREATE TABLE .*?\n\);", ddl, flags=re.DOTALL):
        nombre = re.match(r"CREATE TABLE (\S+)", bloque).group(1)
        tablas[nombre.split(".")[-1].lower()] = bloque
    return tablas


def _texto(v) -> str:
    return "NULL" if v is None else str(v)


class Herramientas:
    """Ejecuta las llamadas a herramientas y guarda la traza de cada una."""

    def __init__(self, bd, ddl: str):
        self.bd = bd
        self.tablas = separar_tablas(ddl)
        self.traza: list[dict] = []          # una entrada por llamada
        self.ultima_sql_correcta: str = ""   # última consulta ejecutada sin error

    def ejecutar(self, nombre: str, entrada: dict) -> tuple[str, bool]:
        """Devuelve (texto para el modelo, es_error)."""
        if nombre == "consultar_esquema":
            texto, error = self._consultar_esquema(entrada.get("tablas", []))
        elif nombre == "ejecutar_sql":
            texto, error = self._ejecutar_sql(entrada.get("sql", ""))
        else:
            texto, error = f"Herramienta desconocida: {nombre}", True
        self.traza.append({"herramienta": nombre, "entrada": entrada, "error": error, "salida": texto[:500]})
        return texto, error

    def _consultar_esquema(self, tablas: list) -> tuple[str, bool]:
        if not isinstance(tablas, list):
            return "El parámetro 'tablas' debe ser una lista.", True
        if not tablas:
            return "Tablas disponibles: " + ", ".join(
                re.match(r"CREATE TABLE (\S+)", b).group(1) for b in self.tablas.values()), False
        encontradas, faltan = [], []
        for t in tablas:
            clave = str(t).split(".")[-1].strip("[] ").lower()
            (encontradas if clave in self.tablas else faltan).append(self.tablas.get(clave, t))
        partes = encontradas[:]
        if faltan:
            partes.append("No existen estas tablas: " + ", ".join(map(str, faltan)))
        return "\n\n".join(partes), not encontradas

    def _ejecutar_sql(self, sql: str) -> tuple[str, bool]:
        try:
            r = self.bd.ejecutar(sql)
        except SQLRechazada as e:
            return f"Consulta rechazada por la política de solo lectura: {e}.", True
        except pyodbc.Error as e:
            return f"Error de SQL Server: {e.args[-1] if e.args else e}", True
        self.ultima_sql_correcta = sql
        lineas = [f"Columnas: {' | '.join(r.columnas)}", f"Filas totales: {len(r.filas)}"]
        lineas += [" | ".join(_texto(v) for v in f) for f in r.filas[:FILAS_DEVUELTAS]]
        if len(r.filas) > FILAS_DEVUELTAS:
            lineas.append(f"(se muestran las {FILAS_DEVUELTAS} primeras filas)")
        texto = "\n".join(lineas)
        if len(texto) > MAX_CARACTERES_RESULTADO:
            texto = texto[:MAX_CARACTERES_RESULTADO] + "\n(resultado recortado)"
        return texto, False
