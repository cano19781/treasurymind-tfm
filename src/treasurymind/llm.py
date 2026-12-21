"""Clientes de modelos de lenguaje para la configuración de referencia (SQL en un único paso).

Todos devuelven RespuestaLLM con el mismo criterio de tokens: tokens_entrada son los de entrada no
leídos de la caché, de modo que el coste se calcula igual para todos los proveedores.
"""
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


def uso_openai(r) -> dict:
    """Tokens de una respuesta de OpenAI, separando los leídos de la caché (OpenAI los incluye en input_tokens)."""
    u = r.usage
    d = u.input_tokens_details
    leidos = (getattr(d, "cached_tokens", 0) or 0) if d else 0
    escritos = (getattr(d, "cache_write_tokens", 0) or 0) if d else 0
    return {"tokens_entrada": u.input_tokens - leidos - escritos, "tokens_salida": u.output_tokens,
            "tokens_cache_lectura": leidos, "tokens_cache_escritura": escritos}


def motivo_parada_openai(r) -> str:
    if r.status == "incomplete" and r.incomplete_details:
        return r.incomplete_details.reason or "incomplete"
    return r.status or ""


class ClienteOpenAI:
    """Modelos de OpenAI mediante la API Responses. La caché del prompt es automática en OpenAI."""

    def __init__(self, modelo: str, max_tokens: int, esfuerzo: str):
        import openai
        self.modelo = modelo
        self.max_tokens = max_tokens
        self.esfuerzo = esfuerzo
        self._cliente = openai.OpenAI(max_retries=4)  # la clave se lee de OPENAI_API_KEY

    def generar(self, sistema: str, pregunta: str) -> RespuestaLLM:
        inicio = time.perf_counter()
        r = self._cliente.responses.create(
            model=self.modelo,
            max_output_tokens=self.max_tokens,
            reasoning={"effort": self.esfuerzo},
            instructions=sistema,
            input=pregunta,
            store=False,  # OpenAI no conserva la respuesta
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        return RespuestaLLM(texto=r.output_text, modelo=r.model, stop_reason=motivo_parada_openai(r),
                            latencia_ms=latencia, **uso_openai(r))


def uso_gemini(r) -> dict:
    """Tokens de una respuesta de Gemini. prompt_token_count incluye los leídos de la caché implícita, y el
    razonamiento (thoughts_token_count) se factura como salida."""
    u = r.usage_metadata
    leidos = u.cached_content_token_count or 0
    return {"tokens_entrada": (u.prompt_token_count or 0) - leidos,
            "tokens_salida": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0),
            "tokens_cache_lectura": leidos, "tokens_cache_escritura": 0}


def motivo_parada_gemini(r) -> str:
    if r.candidates and r.candidates[0].finish_reason:
        return str(r.candidates[0].finish_reason.value if hasattr(r.candidates[0].finish_reason, "value")
                   else r.candidates[0].finish_reason)
    return ""


def texto_gemini(r) -> str:
    """Texto de la respuesta sin las partes de razonamiento ni las llamadas a funciones."""
    if not r.candidates or not r.candidates[0].content or not r.candidates[0].content.parts:
        return ""
    return "".join(p.text for p in r.candidates[0].content.parts if p.text and not p.thought)


def cliente_gemini():
    """Cliente de Gemini con reintentos ante saturación o errores transitorios (la clave se lee de GEMINI_API_KEY)."""
    from google import genai
    from google.genai import types
    return genai.Client(http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(
        attempts=6, initial_delay=2.0, max_delay=60.0, http_status_codes=[429, 500, 502, 503, 504])))


class ClienteGemini:
    """Modelos de Google mediante la API de Gemini. La caché implícita del prompt es automática."""

    def __init__(self, modelo: str, max_tokens: int, esfuerzo: str):
        self.modelo = modelo
        self.max_tokens = max_tokens
        self.esfuerzo = esfuerzo
        self._cliente = cliente_gemini()

    def generar(self, sistema: str, pregunta: str) -> RespuestaLLM:
        from google.genai import types
        inicio = time.perf_counter()
        r = self._cliente.models.generate_content(
            model=self.modelo,
            contents=pregunta,
            config=types.GenerateContentConfig(
                system_instruction=sistema,
                max_output_tokens=self.max_tokens,
                thinking_config=types.ThinkingConfig(thinking_level=self.esfuerzo.upper()),
            ),
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        return RespuestaLLM(texto=texto_gemini(r), modelo=r.model_version or self.modelo,
                            stop_reason=motivo_parada_gemini(r), latencia_ms=latencia, **uso_gemini(r))


VARIABLES_CLAVE = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "google": "GEMINI_API_KEY"}


def crear_cliente(cfg: dict):
    """Cliente de la configuración de referencia según el proveedor indicado en la configuración."""
    proveedor = cfg.get("proveedor", "anthropic")
    if proveedor == "anthropic":
        return ClienteAnthropic(cfg["modelo"], cfg["max_tokens"], cfg["esfuerzo"])
    if proveedor == "openai":
        return ClienteOpenAI(cfg["modelo"], cfg["max_tokens"], cfg["esfuerzo"])
    if proveedor == "google":
        return ClienteGemini(cfg["modelo"], cfg["max_tokens"], cfg["esfuerzo"])
    raise ValueError(f"Proveedor no admitido: {proveedor}")
