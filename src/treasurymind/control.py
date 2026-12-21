"""Mecanismo de control basado en el desacuerdo entre configuraciones del conjunto Rashomon (requisito 4).

Cada pregunta se responde con todas las configuraciones del conjunto Rashomon en paralelo. Se presenta la
respuesta de la mejor configuración y se cuenta cuántas de las demás obtienen un resultado coincidente
(evaluacion.coinciden: uno es una proyección del otro, sin usar la respuesta correcta). Si la proporción de
coincidencias es inferior al umbral τ, el sistema advierte al usuario (modo "aviso") o se abstiene de
presentar el resultado (modo "abstencion"). Es la regla principal evaluada en el apartado 6.2.5 de la memoria;
con τ = 1 (unanimidad) elevó la precisión de las respuestas emitidas del 89,4 % al 96,6 %, con una cobertura
del 73,3 %.
"""
import datetime
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .evaluacion import coinciden
from .servicio import Asistente, Respuesta, registrar

MODOS = ("aviso", "abstencion")


@dataclass
class Control:
    tau: float
    modo: str
    coincidencias: int                # configuraciones alternativas que coinciden con la principal
    alternativas: int                 # número de configuraciones alternativas consultadas
    fiable: bool                      # coincidencias / alternativas >= tau
    detalle: list = field(default_factory=list)   # [{"nombre", "estado", "filas", "coincide", "sql"}]
    tokens_entrada: int = 0           # suma de todas las configuraciones
    tokens_salida: int = 0

    @property
    def proporcion(self) -> float:
        return self.coincidencias / self.alternativas if self.alternativas else 1.0


def decidir(principal: Respuesta, otras: list[Respuesta], nombres: list[str], tau: float, modo: str) -> Control:
    """Compara la respuesta principal con las alternativas y aplica la regla del umbral τ."""
    detalle, k = [], 0
    for nombre, o in zip(nombres, otras):
        c = principal.estado == "ok" and o.estado == "ok" and coinciden(principal.resultado, o.resultado)
        k += c
        detalle.append({"nombre": nombre, "estado": o.estado, "filas": o.total_filas, "coincide": c, "sql": o.sql})
    n = len(otras)
    fiable = principal.estado == "ok" and (k / n if n else 1.0) >= tau - 1e-9
    todas = [principal, *otras]
    return Control(tau=tau, modo=modo, coincidencias=k, alternativas=n, fiable=fiable, detalle=detalle,
                   tokens_entrada=sum(r.tokens_entrada for r in todas),
                   tokens_salida=sum(r.tokens_salida for r in todas))


class AsistenteControlado:
    """Misma interfaz que Asistente (ejemplos, consultar, cerrar), con el mecanismo de control añadido."""

    def __init__(self, asistentes: list, nombres: list[str], tau: float = 1.0, modo: str = "aviso",
                 registro: Path | None = None):
        if len(asistentes) < 2:
            raise ValueError("El mecanismo de control necesita al menos dos configuraciones.")
        if modo not in MODOS:
            raise ValueError(f"Modo no válido: {modo} (opciones: {', '.join(MODOS)})")
        self.asistentes, self.nombres, self.tau, self.modo = asistentes, nombres, tau, modo
        self.registro = registro

    @classmethod
    def desde_config(cls, raiz: Path, cfg_control: dict):
        nombres = cfg_control["configuraciones"]
        cfgs = [json.loads((raiz / "config" / f"{n}.json").read_text(encoding="utf-8")) for n in nombres]
        asistentes = [Asistente(raiz, c) for c in cfgs]
        return cls(asistentes, nombres, cfg_control.get("tau", 1.0), cfg_control.get("modo", "aviso"),
                   asistentes[0].registro)

    def ejemplos(self, por_tipo: int = 2) -> list[str]:
        return self.asistentes[0].ejemplos(por_tipo)

    def consultar(self, pregunta: str) -> Respuesta:
        with ThreadPoolExecutor(max_workers=len(self.asistentes)) as ex:
            respuestas = list(ex.map(lambda a: a.consultar(pregunta), self.asistentes))
        r = respuestas[0]
        r.control = decidir(r, respuestas[1:], self.nombres[1:], self.tau, self.modo)
        r.configuracion += f" · control: {len(self.asistentes)} configuraciones del conjunto Rashomon, τ = {self.tau:g}"
        if self.registro:
            c = r.control
            registrar(self.registro, {"fecha": datetime.datetime.now().isoformat(timespec="seconds"),
                                      "pregunta": pregunta, "control": True, "tau": c.tau, "modo": c.modo,
                                      "coincidencias": c.coincidencias, "alternativas": c.alternativas,
                                      "fiable": c.fiable, "tokens_entrada": c.tokens_entrada,
                                      "tokens_salida": c.tokens_salida})
        return r

    def cerrar(self):
        for a in self.asistentes:
            a.cerrar()
