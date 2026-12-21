"""Pruebas del ciclo de razonamiento y acción con un cliente y una base de datos simulados (sin llamadas reales)."""
from types import SimpleNamespace as NS

import pyodbc

from treasurymind.agente import AVISO_ULTIMO_PASO, AgenteAnthropic
from treasurymind.db import Resultado, validar_solo_lectura
from treasurymind.herramientas import Herramientas, separar_tablas

DDL = """CREATE TABLE Agentes.DimCartera (
    CarteraId INT NOT NULL PRIMARY KEY,
    CodCartera VARCHAR(50) NOT NULL
);

CREATE TABLE Agentes.FactPosicion (
    CarteraId INT NOT NULL,
    Nominal DECIMAL(18,2) NULL
);"""


class BDSimulada:
    def __init__(self):
        self.consultas = []

    def ejecutar(self, sql):
        validar_solo_lectura(sql)
        self.consultas.append(sql)
        if "Nominall" in sql:
            raise pyodbc.ProgrammingError("42S22", "El nombre de columna 'Nominall' no es válido.")
        return Resultado(["Total"], [(1500.0,)])


def bloque_texto(t):
    return NS(type="text", text=t)


def bloque_herramienta(id_, nombre, entrada):
    return NS(type="tool_use", id=id_, name=nombre, input=entrada)


def respuesta(bloques, stop):
    uso = NS(input_tokens=100, output_tokens=50, cache_read_input_tokens=1000, cache_creation_input_tokens=0)
    return NS(content=bloques, stop_reason=stop, usage=uso, model="claude-haiku-5-5")


class ClienteSimulado:
    """Devuelve las respuestas preparadas y guarda una copia de los mensajes de cada petición."""

    def __init__(self, respuestas):
        self._respuestas = list(respuestas)
        self.peticiones = []
        self.messages = self

    def create(self, **kw):
        self.peticiones.append({**kw, "messages": [dict(m) for m in kw["messages"]]})
        return self._respuestas.pop(0)


def test_separar_tablas():
    tablas = separar_tablas(DDL)
    assert set(tablas) == {"dimcartera", "factposicion"}


def test_herramienta_esquema_y_tabla_inexistente():
    h = Herramientas(BDSimulada(), DDL)
    texto, error = h.ejecutar("consultar_esquema", {"tablas": ["FactPosicion", "Agentes.NoExiste"]})
    assert "CREATE TABLE Agentes.FactPosicion" in texto and "NoExiste" in texto and not error
    texto, error = h.ejecutar("consultar_esquema", {"tablas": []})
    assert "Agentes.DimCartera" in texto and not error


def test_herramienta_rechaza_escritura():
    h = Herramientas(BDSimulada(), DDL)
    texto, error = h.ejecutar("ejecutar_sql", {"sql": "DELETE FROM Agentes.FactPosicion"})
    assert error and "rechazada" in texto
    assert h.ultima_sql_correcta == ""


def test_ciclo_con_autocorreccion():
    sql_mala = "SELECT SUM(Nominall) AS Total FROM Agentes.FactPosicion"
    sql_buena = "SELECT SUM(Nominal) AS Total FROM Agentes.FactPosicion"
    cliente = ClienteSimulado([
        respuesta([bloque_herramienta("t1", "consultar_esquema", {"tablas": ["FactPosicion"]})], "tool_use"),
        respuesta([bloque_herramienta("t2", "ejecutar_sql", {"sql": sql_mala})], "tool_use"),
        respuesta([bloque_herramienta("t3", "ejecutar_sql", {"sql": sql_buena})], "tool_use"),
        respuesta([bloque_texto(f"```sql\n{sql_buena}\n```")], "end_turn"),
    ])
    bd = BDSimulada()
    r = AgenteAnthropic("claude-haiku-5-5", 1000, "medium", max_pasos=6, cliente=cliente).resolver(
        "sistema", "¿Nominal total?", Herramientas(bd, DDL))
    assert r.sql == sql_buena
    assert r.pasos == 4 and r.llamadas_herramientas == 3 and r.errores_corregidos == 1
    assert r.stop_reason == "end_turn"
    assert r.tokens_cache_lectura == 4000 and r.tokens_entrada == 400
    assert [t["error"] for t in r.traza] == [False, True, False]
    # El error de SQL Server se devuelve al modelo marcado como error.
    resultado_error = cliente.peticiones[2]["messages"][-1]["content"][0]
    assert resultado_error["is_error"] and "no es válido" in resultado_error["content"]
    # Las herramientas se declaran en modo estricto y el prompt de sistema va en caché.
    p = cliente.peticiones[0]
    assert all(t["strict"] for t in p["tools"])
    assert p["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_limite_de_pasos_usa_la_ultima_consulta_correcta():
    sql = "SELECT SUM(Nominal) AS Total FROM Agentes.FactPosicion"
    cliente = ClienteSimulado([
        respuesta([bloque_herramienta("t1", "ejecutar_sql", {"sql": sql})], "tool_use"),
        respuesta([bloque_herramienta("t2", "ejecutar_sql", {"sql": sql + " WHERE 1=1"})], "tool_use"),
    ])
    r = AgenteAnthropic("claude-haiku-5-5", 1000, "medium", max_pasos=2, cliente=cliente).resolver(
        "sistema", "p", Herramientas(BDSimulada(), DDL))
    assert r.stop_reason == "max_pasos" and r.pasos == 2
    assert r.sql == sql                       # la llamada pendiente del último paso no se ejecuta
    # Antes del último paso se avisa al modelo de que debe responder.
    assert cliente.peticiones[1]["messages"][-1]["content"][-1] == {"type": "text", "text": AVISO_ULTIMO_PASO}


class ElementoOpenAI(NS):
    def model_dump(self, exclude_none=True):
        return {k: v for k, v in vars(self).items() if v is not None or not exclude_none}


def respuesta_openai(salida, texto=""):
    uso = NS(input_tokens=1100, output_tokens=40, input_tokens_details=NS(cached_tokens=1000))
    return NS(output=salida, output_text=texto, status="completed", incomplete_details=None, usage=uso, model="gpt-6-luna")


class ClienteOpenAISimulado:
    def __init__(self, respuestas):
        self._respuestas = list(respuestas)
        self.peticiones = []
        self.responses = self

    def create(self, **kw):
        self.peticiones.append({**kw, "input": list(kw["input"])})
        return self._respuestas.pop(0)


def test_agente_openai():
    from treasurymind.agente import AgenteOpenAI
    sql = "SELECT SUM(Nominal) AS Total FROM Agentes.FactPosicion"
    cliente = ClienteOpenAISimulado([
        respuesta_openai([ElementoOpenAI(type="reasoning", id="rs1", encrypted_content="xyz"),
                          ElementoOpenAI(type="function_call", call_id="c1", name="ejecutar_sql",
                                         arguments='{"sql": "SELECT SUM(Nominall) AS Total FROM Agentes.FactPosicion"}')]),
        respuesta_openai([ElementoOpenAI(type="function_call", call_id="c2", name="ejecutar_sql",
                                         arguments='{"sql": "' + sql + '"}')]),
        respuesta_openai([ElementoOpenAI(type="message")], texto=f"```sql\n{sql}\n```"),
    ])
    r = AgenteOpenAI("gpt-6-luna", 1000, "medium", cliente=cliente).resolver("sistema", "p", Herramientas(BDSimulada(), DDL))
    assert r.sql == sql and r.pasos == 3 and r.errores_corregidos == 1
    assert r.tokens_cache_lectura == 3000 and r.tokens_entrada == 300   # la caché se separa de la entrada
    p = cliente.peticiones[0]
    assert p["store"] is False and all(t["strict"] for t in p["tools"])
    entrada = cliente.peticiones[1]["input"]
    assert entrada[1] == {"type": "reasoning", "id": "rs1", "encrypted_content": "xyz"}   # el razonamiento se devuelve
    assert entrada[3]["type"] == "function_call_output" and entrada[3]["output"].startswith("ERROR:")
