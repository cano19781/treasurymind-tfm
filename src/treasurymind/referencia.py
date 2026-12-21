"""Configuración de referencia: genera la consulta SQL en un único paso, sin ciclo de razonamiento y acción.

También construye el prompt de sistema, común a la configuración de referencia y al agente, con las dos
variantes del diseño experimental: ejemplos resueltos (few-shot) y filas de ejemplo junto al DDL.
"""
import json
import re
from pathlib import Path

CABECERA_EJEMPLOS = "Ejemplos de preguntas resueltas (no forman parte de las preguntas que se te harán)"
CABECERA_FILAS = "Filas de ejemplo (las {n} primeras filas de cada tabla según su clave primaria)"


def formatear_ejemplos(ejemplos: list[dict]) -> str:
    return "\n\n".join(f"Pregunta: {e['pregunta']}\n```sql\n{e['sql']}\n```" for e in ejemplos)


def construir_prompt_sistema(plantilla: Path, ddl: str, convenciones: list[tuple[str, str]], fecha: str,
                             ejemplos: list[dict] | None = None, filas: str | None = None, n_filas: int = 3) -> str:
    """Sin ejemplos ni filas, el prompt es idéntico al de la versión zero-shot con DDL."""
    lista = "\n".join(f"- {ambito}: {texto}" for ambito, texto in convenciones)
    if ejemplos:
        lista += f"\n\n{CABECERA_EJEMPLOS}\n" + formatear_ejemplos(ejemplos)
    if filas:
        ddl = ddl + "\n\n" + CABECERA_FILAS.format(n=n_filas) + "\n" + filas
    return (plantilla.read_text(encoding="utf-8")
            .replace("{FECHA_REFERENCIA}", fecha)
            .replace("{CONVENCIONES}", lista)
            .replace("{DDL}", ddl))


def prompt_desde_config(raiz: Path, cfg: dict, bd=None) -> str:
    """Construye el prompt de sistema a partir de la configuración.

    Claves opcionales: "ejemplos" (ruta a un JSON con pares pregunta/sql) y "filas_ejemplo" (número de
    filas por tabla; requiere la conexión a la base de datos).
    """
    from .dataset import cargar_convenciones
    from .esquema import ddl_tablas, filas_ejemplo
    ddl = ddl_tablas(raiz / cfg["ddl"])
    ejemplos = json.loads((raiz / cfg["ejemplos"]).read_text(encoding="utf-8")) if cfg.get("ejemplos") else None
    n = int(cfg.get("filas_ejemplo") or 0)
    if n and bd is None:
        raise ValueError("La variante con filas de ejemplo necesita la conexión a la base de datos.")
    filas = filas_ejemplo(bd, ddl, n) if n else None
    return construir_prompt_sistema(raiz / cfg["prompt_sistema"], ddl,
                                    cargar_convenciones(raiz / cfg["conjunto_evaluacion"]), cfg["fecha_referencia"],
                                    ejemplos=ejemplos, filas=filas, n_filas=n or 3)


def extraer_sql(texto: str) -> str:
    """Extrae la consulta del bloque ```sql de la respuesta; si no lo hay, usa el texto completo."""
    bloque = re.search(r"```(?:sql|tsql)?\s*\n(.*?)```", texto, flags=re.DOTALL | re.IGNORECASE)
    return (bloque.group(1) if bloque else texto).strip()
