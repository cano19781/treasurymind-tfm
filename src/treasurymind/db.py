"""Acceso de solo lectura a la base de datos sintética (requisitos 6 y 7 del TFM)."""
import re
from dataclasses import dataclass

import pyodbc

# Palabras que no pueden aparecer en una consulta generada: modificarían datos o
# estructura, ejecutarían código o accederían a recursos externos.
_PROHIBIDAS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|DENY|"
    r"INTO|BACKUP|RESTORE|DBCC|SHUTDOWN|KILL|OPENROWSET|OPENQUERY|OPENDATASOURCE|BULK|xp_\w+|sp_\w+)\b",
    re.IGNORECASE,
)


class SQLRechazada(Exception):
    """La consulta no cumple la política de solo lectura."""


def validar_solo_lectura(sql: str) -> str:
    """Devuelve la consulta limpia si es una única sentencia SELECT/WITH; si no, lanza SQLRechazada."""
    limpia = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    limpia = re.sub(r"--[^\n]*", " ", limpia).strip()
    limpia = limpia.rstrip("; \n\t")
    if not limpia:
        raise SQLRechazada("consulta vacía")
    if ";" in limpia:
        raise SQLRechazada("más de una sentencia")
    if not re.match(r"(?is)^\s*(SELECT|WITH)\b", limpia):
        raise SQLRechazada("no empieza por SELECT o WITH")
    prohibida = _PROHIBIDAS.search(limpia)
    if prohibida:
        raise SQLRechazada(f"palabra no permitida: {prohibida.group(0).upper()}")
    return limpia


@dataclass
class Resultado:
    columnas: list
    filas: list


class BaseDatos:
    """Conexión a SQL Server. Cada consulta se ejecuta en una transacción que siempre se deshace."""

    def __init__(self, servidor: str, base_datos: str, driver: str, timeout_s: int = 30):
        self._cadena = (
            f"DRIVER={{{driver}}};SERVER={servidor};DATABASE={base_datos};"
            "Trusted_Connection=yes;TrustServerCertificate=yes;"
        )
        self._conexion = pyodbc.connect(self._cadena, autocommit=False)
        self._conexion.timeout = timeout_s
        cursor = self._conexion.cursor()
        cursor.execute("SET DATEFORMAT ymd")  # el servidor está configurado en español
        cursor.close()

    def ejecutar(self, sql: str) -> Resultado:
        consulta = validar_solo_lectura(sql)
        cursor = self._conexion.cursor()
        try:
            cursor.execute(consulta)
            columnas = [c[0] for c in cursor.description] if cursor.description else []
            filas = [tuple(f) for f in cursor.fetchall()] if cursor.description else []
            return Resultado(columnas, filas)
        finally:
            cursor.close()
            self._conexion.rollback()

    def cerrar(self):
        self._conexion.close()
