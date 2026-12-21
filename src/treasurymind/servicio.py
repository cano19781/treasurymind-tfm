"""Servicio de consulta que usa la interfaz web: pregunta -> SQL -> ejecución -> resultado.

Responde con la configuración indicada: la de referencia (SQL en un único paso) o el agente con ciclo de
razonamiento y acción ("tipo": "agente"). El mecanismo de control basado en el desacuerdo entre
configuraciones (requisito 4) se aplica por encima de este servicio, en control.py.
"""
import datetime
import decimal
import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import pyodbc

from .dataset import cargar_preguntas
from .db import BaseDatos, SQLRechazada
from .esquema import ddl_tablas
from .herramientas import Herramientas
from .referencia import extraer_sql, prompt_desde_config

MAX_FILAS_MOSTRADAS = 200
_BLOQUEO_REGISTRO = threading.Lock()


@dataclass
class Respuesta:
    pregunta: str
    estado: str                      # "ok", "rechazada" o "error"
    sql: str = ""
    columnas: list = field(default_factory=list)
    filas: list = field(default_factory=list)
    total_filas: int = 0
    mensaje: str = ""
    configuracion: str = ""
    modelo: str = ""
    tokens_entrada: int = 0
    tokens_salida: int = 0
    latencia_ms: int = 0
    fecha: str = ""
    pasos: int = 0                   # llamadas al modelo (1 en la configuración de referencia)
    llamadas_herramientas: int = 0
    resultado: object = field(default=None, repr=False, compare=False)   # resultado completo, para el control
    control: object = None           # decisión del mecanismo de control (control.Control), si está activo


def valor_para_mostrar(v):
    """Convierte los tipos de la base de datos en texto o números serializables."""
    if v is None:
        return None
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, datetime.datetime):
        return v.date().isoformat() if v.time() == datetime.time(0) else v.isoformat(sep=" ")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray)):
        return v.hex()
    return v


class Asistente:
    def __init__(self, raiz: Path, cfg: dict, cliente=None):
        self.raiz = raiz
        self.cfg = cfg
        bd = cfg["base_datos"]
        self.bd = BaseDatos(bd["servidor"], bd["nombre"], bd["driver"], bd["timeout_s"])
        self.sistema = prompt_desde_config(raiz, cfg, self.bd)
        self.huella_prompt = hashlib.sha256(self.sistema.encode("utf-8")).hexdigest()[:12]
        self.es_agente = cfg.get("tipo") == "agente"
        tipo = (f"Agente ReAct (máximo {cfg.get('max_pasos', 6)} pasos)" if self.es_agente
                else "Configuración de referencia")
        self.configuracion = (f"{tipo} · {cfg['modelo']} · esfuerzo {cfg['esfuerzo']} · "
                              f"prompt {Path(cfg['prompt_sistema']).stem} ({self.huella_prompt})")
        self.ddl = ddl_tablas(raiz / cfg["ddl"])
        if self.es_agente:
            from .agente import crear_agente
            self.agente = crear_agente(cfg, cliente=cliente)
        elif cliente is None:
            from .llm import crear_cliente
            cliente = crear_cliente(cfg)
        self.cliente = cliente
        self.registro = raiz / "resultados" / "interfaz" / "registro.jsonl"
        self.registro.parent.mkdir(parents=True, exist_ok=True)

    def ejemplos(self, por_tipo: int = 2) -> list[str]:
        """Algunas preguntas del conjunto de evaluación, para orientar al usuario."""
        vistos, ejemplos = {}, []
        for p in cargar_preguntas(self.raiz / self.cfg["conjunto_evaluacion"]):
            clave = (p.hops, p.naturaleza)
            if vistos.get(clave, 0) < por_tipo:
                vistos[clave] = vistos.get(clave, 0) + 1
                ejemplos.append(p.texto)
        return ejemplos

    def consultar(self, pregunta: str) -> Respuesta:
        r = Respuesta(pregunta=pregunta, estado="ok", configuracion=self.configuracion,
                      fecha=datetime.datetime.now().isoformat(timespec="seconds"))
        inicio = time.perf_counter()
        try:
            if self.es_agente:
                llm = self.agente.resolver(self.sistema, pregunta, Herramientas(self.bd, self.ddl))
                r.sql, r.pasos, r.llamadas_herramientas = llm.sql, llm.pasos, llm.llamadas_herramientas
            else:
                llm = self.cliente.generar(self.sistema, pregunta)
                r.sql, r.pasos = extraer_sql(llm.texto), 1
            # Entrada total: tokens nuevos más los leídos o escritos en la caché del prompt de sistema.
            r.modelo, r.tokens_salida = llm.modelo, llm.tokens_salida
            r.tokens_entrada = llm.tokens_entrada + llm.tokens_cache_lectura + llm.tokens_cache_escritura
            resultado = self.bd.ejecutar(r.sql)
            r.columnas = list(resultado.columnas)
            r.resultado = resultado
            r.total_filas = len(resultado.filas)
            r.filas = [[valor_para_mostrar(v) for v in f] for f in resultado.filas[:MAX_FILAS_MOSTRADAS]]
        except SQLRechazada as e:
            r.estado, r.mensaje = "rechazada", f"La consulta generada no cumple la política de solo lectura: {e}."
        except pyodbc.Error as e:
            r.estado, r.mensaje = "error", f"La base de datos devolvió un error al ejecutar la consulta: {e.args[-1] if e.args else e}"
        except Exception as e:  # errores de red o de la API del proveedor
            r.estado, r.mensaje = "error", f"No se ha podido completar la consulta: {type(e).__name__}: {e}"
        r.latencia_ms = int((time.perf_counter() - inicio) * 1000)
        self._registrar(r)
        return r

    def _registrar(self, r: Respuesta):
        """Requisito 5: registra cada ejecución (sin las filas del resultado)."""
        entrada = {"fecha": r.fecha, "pregunta": r.pregunta, "configuracion": r.configuracion, "modelo": r.modelo,
                   "estado": r.estado, "sql": r.sql, "total_filas": r.total_filas, "mensaje": r.mensaje,
                   "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida, "latencia_ms": r.latencia_ms,
                   "pasos": r.pasos, "llamadas_herramientas": r.llamadas_herramientas}
        registrar(self.registro, entrada)

    def cerrar(self):
        self.bd.cerrar()


def registrar(ruta: Path, entrada: dict):
    """Añade una línea al registro; el bloqueo evita mezclar líneas cuando responden varias configuraciones."""
    with _BLOQUEO_REGISTRO, open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
