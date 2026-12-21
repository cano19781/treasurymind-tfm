"""Representación del esquema de la base de datos para el prompt."""
import re
from pathlib import Path


def ddl_tablas(ruta_ddl: Path) -> str:
    """Devuelve solo las sentencias CREATE TABLE del script, con sus comentarios de columna.

    Se omiten la cabecera, los DROP y las instrucciones GO, que no aportan información
    sobre la estructura y podrían inducir al modelo a generar sentencias de modificación.
    """
    texto = ruta_ddl.read_text(encoding="utf-8")
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.DOTALL)
    tablas = re.findall(r"CREATE TABLE .*?\n\);", texto, flags=re.DOTALL)
    return "\n\n".join(t.strip() for t in tablas)


def nombres_tablas(ddl: str) -> list[str]:
    """Nombres completos (Agentes.Tabla) de las tablas definidas en el DDL, en su orden de aparición."""
    return re.findall(r"CREATE TABLE\s+([\w\[\]]+\.[\w\[\]]+)", ddl)


def _valor(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return str(int(v))
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return str(v)


def filas_ejemplo(bd, ddl: str, n: int = 3) -> str:
    """Las n primeras filas de cada tabla según su clave primaria (primera columna), en texto tabulado.

    El criterio es fijo, de modo que la representación del esquema es reproducible.
    """
    bloques = []
    for tabla in nombres_tablas(ddl):
        r = bd.ejecutar(f"SELECT TOP ({int(n)}) * FROM {tabla} ORDER BY 1")
        lineas = [" | ".join(r.columnas)] + [" | ".join(_valor(v) for v in f) for f in r.filas]
        bloques.append(f"-- {tabla}\n" + "\n".join(lineas))
    return "\n\n".join(bloques)
