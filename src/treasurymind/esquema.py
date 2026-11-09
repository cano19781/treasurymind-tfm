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
