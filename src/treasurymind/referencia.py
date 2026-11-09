"""Configuración de referencia: genera la consulta SQL en un único paso, sin ciclo de razonamiento y acción."""
import re
from pathlib import Path


def construir_prompt_sistema(plantilla: Path, ddl: str, convenciones: list[tuple[str, str]], fecha: str) -> str:
    lista = "\n".join(f"- {ambito}: {texto}" for ambito, texto in convenciones)
    return (plantilla.read_text(encoding="utf-8")
            .replace("{FECHA_REFERENCIA}", fecha)
            .replace("{CONVENCIONES}", lista)
            .replace("{DDL}", ddl))


def extraer_sql(texto: str) -> str:
    """Extrae la consulta del bloque ```sql de la respuesta; si no lo hay, usa el texto completo."""
    bloque = re.search(r"```(?:sql|tsql)?\s*\n(.*?)```", texto, flags=re.DOTALL | re.IGNORECASE)
    return (bloque.group(1) if bloque else texto).strip()
