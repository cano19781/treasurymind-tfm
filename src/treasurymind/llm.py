"""Cliente de modelos de lenguaje. Por ahora, solo Anthropic (Claude)."""
import time
from dataclasses import dataclass

import anthropic


@dataclass
class RespuestaLLM:
    texto: str
    modelo: str
    stop_reason: str
    tokens_entrada: int
    tokens_salida: int
    tokens_cache_lectura: int
    tokens_cache_escritura: int
    latencia_ms: int


class ClienteAnthropic:
    def __init__(self, modelo: str, max_tokens: int, esfuerzo: str):
        self.modelo = modelo
        self.max_tokens = max_tokens
        self.esfuerzo = esfuerzo
        self._cliente = anthropic.Anthropic(max_retries=4)  # la clave se lee de ANTHROPIC_API_KEY

    def generar(self, sistema: str, pregunta: str) -> RespuestaLLM:
        inicio = time.perf_counter()
        r = self._cliente.messages.create(
            model=self.modelo,
            max_tokens=self.max_tokens,
            output_config={"effort": self.esfuerzo},
            # El prompt de sistema es idéntico en todas las llamadas: se marca su final para que
            # las siguientes lo lean de la caché (la pregunta, que cambia, queda fuera).
            system=[{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": pregunta}],
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        # La respuesta puede empezar con bloques de razonamiento: se lee solo el texto.
        texto = "".join(b.text for b in r.content if b.type == "text")
        u = r.usage
        return RespuestaLLM(
            texto=texto,
            modelo=r.model,
            stop_reason=r.stop_reason,
            tokens_entrada=u.input_tokens,
            tokens_salida=u.output_tokens,
            tokens_cache_lectura=u.cache_read_input_tokens or 0,
            tokens_cache_escritura=u.cache_creation_input_tokens or 0,
            latencia_ms=latencia,
        )
