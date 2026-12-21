"""Agente con ciclo de razonamiento y acción (ReAct; Yao et al., 2023).

En cada paso el modelo razona y decide si llama a una herramienta (consultar el esquema o ejecutar
una consulta de solo lectura) o si da la respuesta final, que debe contener la consulta SQL en un
bloque ```sql. Los errores de ejecución se devuelven al modelo para que corrija la consulta.

El ciclo es el mismo para todos los proveedores (límite de pasos, aviso en el penúltimo paso, registro
de la traza y de los tokens); solo cambia el formato de los mensajes de cada API. Está escrito a mano,
sin los ejecutores automáticos de los SDK, para controlar el número de pasos y registrar cada uno, que
forma parte de lo que distingue a unas configuraciones de otras.
"""
import json
import re
import time
from dataclasses import dataclass, field

from .herramientas import DEFINICIONES, Herramientas
from .referencia import extraer_sql

AVISO_ULTIMO_PASO = ("Este es el último paso: no puedes llamar a más herramientas. Responde ya con la "
                     "consulta final en un bloque ```sql.")


@dataclass
class ResultadoAgente:
    """Mismos campos que RespuestaLLM (para calcular el coste igual) más la consulta y la traza."""
    texto: str
    sql: str
    modelo: str
    stop_reason: str
    tokens_entrada: int = 0           # entrada no leída de la caché
    tokens_salida: int = 0
    tokens_cache_lectura: int = 0
    tokens_cache_escritura: int = 0
    latencia_ms: int = 0
    pasos: int = 0                    # llamadas al modelo
    llamadas_herramientas: int = 0
    errores_corregidos: int = 0       # consultas con error seguidas de otra ejecutada sin error
    traza: list = field(default_factory=list)


def _sql_final(texto: str, herramientas: Herramientas) -> str:
    if re.search(r"```(?:sql|tsql)?\s*\n", texto, flags=re.IGNORECASE):
        return extraer_sql(texto)
    # Sin bloque de código: se toma la última consulta que el agente ejecutó sin error.
    return herramientas.ultima_sql_correcta or texto.strip()


class _AgenteBase:
    def __init__(self, modelo: str, max_tokens: int, esfuerzo: str, max_pasos: int = 6):
        self.modelo = modelo
        self.max_tokens = max_tokens
        self.esfuerzo = esfuerzo
        self.max_pasos = max_pasos

    # Cada proveedor implementa estos tres métodos.
    def _inicio(self, pregunta: str) -> list:
        raise NotImplementedError

    def _llamar(self, sistema: str, mensajes: list):
        """Devuelve (respuesta, texto, [(id, nombre, entrada)], motivo de parada, tokens)."""
        raise NotImplementedError

    def _anadir_paso(self, mensajes: list, respuesta, resultados: list, aviso: str | None):
        raise NotImplementedError

    def resolver(self, sistema: str, pregunta: str, herramientas: Herramientas) -> ResultadoAgente:
        inicio = time.perf_counter()
        mensajes = self._inicio(pregunta)
        res = ResultadoAgente(texto="", sql="", modelo=self.modelo, stop_reason="")
        error_pendiente = False
        for paso in range(1, self.max_pasos + 1):
            respuesta, texto, llamadas, parada, tokens = self._llamar(sistema, mensajes)
            res.pasos = paso
            res.stop_reason = parada
            res.modelo = getattr(respuesta, "model", self.modelo)
            for k, v in tokens.items():
                setattr(res, k, getattr(res, k) + v)
            if not llamadas:
                res.texto = texto
                break
            if paso == self.max_pasos:
                # Se agotaron los pasos con una llamada pendiente: no se ejecuta.
                res.texto, res.stop_reason = texto, "max_pasos"
                break
            resultados = []
            for id_, nombre, entrada in llamadas:
                salida, es_error = herramientas.ejecutar(nombre, entrada)
                res.llamadas_herramientas += 1
                if nombre == "ejecutar_sql":
                    if es_error:
                        error_pendiente = True
                    elif error_pendiente:
                        res.errores_corregidos += 1
                        error_pendiente = False
                herramientas.traza[-1]["paso"] = paso
                resultados.append((id_, salida, es_error))
            self._anadir_paso(mensajes, respuesta, resultados,
                              AVISO_ULTIMO_PASO if paso + 1 == self.max_pasos else None)

        res.sql = _sql_final(res.texto, herramientas)
        res.traza = herramientas.traza
        res.latencia_ms = int((time.perf_counter() - inicio) * 1000)
        return res


class AgenteAnthropic(_AgenteBase):
    def __init__(self, modelo, max_tokens, esfuerzo, max_pasos=6, cliente=None):
        super().__init__(modelo, max_tokens, esfuerzo, max_pasos)
        if cliente is None:
            import anthropic
            cliente = anthropic.Anthropic(max_retries=4)  # la clave se lee de ANTHROPIC_API_KEY
        self._cliente = cliente
        # strict: el modelo solo puede generar entradas que cumplan el esquema de cada herramienta.
        self._herramientas = [{**d, "strict": True} for d in DEFINICIONES]

    def _inicio(self, pregunta):
        return [{"role": "user", "content": pregunta}]

    def _llamar(self, sistema, mensajes):
        r = self._cliente.messages.create(
            model=self.modelo,
            max_tokens=self.max_tokens,
            output_config={"effort": self.esfuerzo},
            tools=self._herramientas,
            # Las herramientas y el prompt de sistema no cambian entre llamadas: se guardan en caché.
            system=[{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
            # Caché automática del historial: cada paso reutiliza los anteriores.
            cache_control={"type": "ephemeral"},
            messages=mensajes,
        )
        u = r.usage
        tokens = {"tokens_entrada": u.input_tokens, "tokens_salida": u.output_tokens,
                  "tokens_cache_lectura": u.cache_read_input_tokens or 0,
                  "tokens_cache_escritura": u.cache_creation_input_tokens or 0}
        texto = "".join(b.text for b in r.content if b.type == "text")
        llamadas = [(b.id, b.name, b.input) for b in r.content if b.type == "tool_use"]
        if r.stop_reason != "tool_use":
            llamadas = []
        return r, texto, llamadas, r.stop_reason, tokens

    def _anadir_paso(self, mensajes, respuesta, resultados, aviso):
        # Se devuelve el contenido completo (incluidos los bloques de razonamiento) sin modificarlo.
        mensajes.append({"role": "assistant", "content": respuesta.content})
        bloques = [{"type": "tool_result", "tool_use_id": i, "content": s, "is_error": e} for i, s, e in resultados]
        if aviso:
            bloques.append({"type": "text", "text": aviso})
        mensajes.append({"role": "user", "content": bloques})


class AgenteOpenAI(_AgenteBase):
    """API Responses de OpenAI. Con store=False, OpenAI no conserva las respuestas; el razonamiento se
    devuelve cifrado en cada paso para que el modelo lo conserve durante el ciclo."""

    def __init__(self, modelo, max_tokens, esfuerzo, max_pasos=6, cliente=None):
        super().__init__(modelo, max_tokens, esfuerzo, max_pasos)
        if cliente is None:
            import openai
            cliente = openai.OpenAI(max_retries=4)  # la clave se lee de OPENAI_API_KEY
        self._cliente = cliente
        self._herramientas = [{"type": "function", "name": d["name"], "description": d["description"],
                               "parameters": d["input_schema"], "strict": True} for d in DEFINICIONES]

    def _inicio(self, pregunta):
        return [{"role": "user", "content": pregunta}]

    def _llamar(self, sistema, mensajes):
        from .llm import motivo_parada_openai, uso_openai
        r = self._cliente.responses.create(
            model=self.modelo,
            max_output_tokens=self.max_tokens,
            reasoning={"effort": self.esfuerzo},
            instructions=sistema,
            tools=self._herramientas,
            input=mensajes,
            store=False,
            include=["reasoning.encrypted_content"],
        )
        llamadas = [(o.call_id, o.name, json.loads(o.arguments)) for o in r.output if o.type == "function_call"]
        return r, r.output_text, llamadas, motivo_parada_openai(r), uso_openai(r)

    def _anadir_paso(self, mensajes, respuesta, resultados, aviso):
        # Elementos de salida completos (razonamiento cifrado y llamadas), como entrada del paso siguiente.
        mensajes.extend(o.model_dump(exclude_none=True) for o in respuesta.output)
        mensajes.extend({"type": "function_call_output", "call_id": i,
                         "output": ("ERROR: " + s) if e else s} for i, s, e in resultados)
        if aviso:
            mensajes.append({"role": "user", "content": aviso})


class AgenteGemini(_AgenteBase):
    """API de Gemini. La ejecución automática de funciones del SDK se desactiva: el ciclo es el común."""

    def __init__(self, modelo, max_tokens, esfuerzo, max_pasos=6, cliente=None):
        super().__init__(modelo, max_tokens, esfuerzo, max_pasos)
        from google.genai import types
        self._types = types
        if cliente is None:
            from .llm import cliente_gemini
            cliente = cliente_gemini()
        self._cliente = cliente
        self._config_herramientas = [types.Tool(function_declarations=[
            types.FunctionDeclaration(name=d["name"], description=d["description"],
                                      parameters_json_schema=d["input_schema"]) for d in DEFINICIONES])]

    def _inicio(self, pregunta):
        return [self._types.Content(role="user", parts=[self._types.Part(text=pregunta)])]

    def _llamar(self, sistema, mensajes):
        from .llm import motivo_parada_gemini, texto_gemini, uso_gemini
        t = self._types
        r = self._cliente.models.generate_content(
            model=self.modelo,
            contents=mensajes,
            config=t.GenerateContentConfig(
                system_instruction=sistema,
                max_output_tokens=self.max_tokens,
                thinking_config=t.ThinkingConfig(thinking_level=self.esfuerzo.upper()),
                tools=self._config_herramientas,
                automatic_function_calling=t.AutomaticFunctionCallingConfig(disable=True),
            ),
        )
        llamadas = [(f.id or f"{f.name}_{i}", f.name, dict(f.args or {})) for i, f in enumerate(r.function_calls or [])]
        return r, texto_gemini(r), llamadas, motivo_parada_gemini(r), uso_gemini(r)

    def _anadir_paso(self, mensajes, respuesta, resultados, aviso):
        t = self._types
        # El contenido del modelo se devuelve tal cual: incluye las firmas de razonamiento (thought_signature).
        mensajes.append(respuesta.candidates[0].content)
        nombres = {f.id or f"{f.name}_{i}": f.name for i, f in enumerate(respuesta.function_calls or [])}
        partes = []
        for i, s, e in resultados:
            fr = t.FunctionResponse(id=i if not i.startswith(nombres[i] + "_") else None, name=nombres[i],
                                    response={"error": s} if e else {"resultado": s})
            partes.append(t.Part(function_response=fr))
        if aviso:
            partes.append(t.Part(text=aviso))
        mensajes.append(t.Content(role="user", parts=partes))


def crear_agente(cfg: dict, cliente=None):
    """Agente según el proveedor indicado en la configuración."""
    proveedor = cfg.get("proveedor", "anthropic")
    clases = {"anthropic": AgenteAnthropic, "openai": AgenteOpenAI, "google": AgenteGemini}
    if proveedor not in clases:
        raise ValueError(f"Proveedor no admitido: {proveedor}")
    return clases[proveedor](cfg["modelo"], cfg["max_tokens"], cfg["esfuerzo"], cfg.get("max_pasos", 6), cliente=cliente)
