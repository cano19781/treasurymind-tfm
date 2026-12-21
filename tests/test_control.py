from treasurymind.control import AsistenteControlado, decidir
from treasurymind.db import Resultado
from treasurymind.evaluacion import coinciden
from treasurymind.servicio import Respuesta
from treasurymind.web import pagina


def _resp(columnas, filas, estado="ok", sql="SELECT 1"):
    res = Resultado(columnas, filas) if estado == "ok" else None
    return Respuesta(pregunta="p", estado=estado, sql=sql, columnas=columnas, filas=filas, total_filas=len(filas),
                     configuracion="prueba", fecha="2026-12-03T10:00:00", tokens_entrada=100, tokens_salida=10,
                     resultado=res)


def test_coinciden_por_proyeccion():
    a = Resultado(["isin", "importe"], [("ES1", 10.0), ("ES2", 20.0)])
    b = Resultado(["importe"], [(20.0,), (10.0,)])          # columna menos y otro orden de filas
    c = Resultado(["importe"], [(10.0,), (30.0,)])
    assert coinciden(a, b) and coinciden(b, a)
    assert not coinciden(a, c)
    assert not coinciden(a, None)


def test_decidir_unanimidad():
    p = _resp(["x"], [(1,)])
    iguales = [_resp(["x"], [(1,)]) for _ in range(3)]
    c = decidir(p, iguales, ["a", "b", "c"], tau=1.0, modo="aviso")
    assert c.fiable and c.coincidencias == 3 and c.tokens_entrada == 400

    distintas = [_resp(["x"], [(1,)]), _resp(["x"], [(2,)]), _resp([], [], estado="error")]
    c = decidir(p, distintas, ["a", "b", "c"], tau=1.0, modo="aviso")
    assert not c.fiable and c.coincidencias == 1
    assert [d["coincide"] for d in c.detalle] == [True, False, False]
    assert decidir(p, distintas, ["a", "b", "c"], tau=1 / 3, modo="aviso").fiable


def test_asistente_controlado_presenta_la_primera_configuracion():
    class Falso:
        def __init__(self, valor):
            self.valor = valor

        def consultar(self, pregunta):
            return _resp(["x"], [(self.valor,)], sql=f"SELECT {self.valor}")

    ac = AsistenteControlado([Falso(1), Falso(1), Falso(2)], ["a", "b", "c"], tau=1.0, modo="aviso")
    r = ac.consultar("p")
    assert r.sql == "SELECT 1" and r.control.coincidencias == 1 and not r.control.fiable


def test_pagina_con_aviso_y_abstencion():
    p = _resp(["x"], [(1,)])
    otras = [_resp(["x"], [(1,)]), _resp(["x"], [(2,)], sql="SELECT <2>")]
    p.control = decidir(p, otras, ["conf_b", "conf_c"], tau=1.0, modo="aviso")
    html = pagina(None, [], "p", p)
    assert "Aviso de fiabilidad" in html and "Solo 1 de las 2" in html
    assert "conf_c" in html and "SELECT &lt;2&gt;" in html
    assert "<table>" in html and "<details><summary>Ver el resultado" not in html

    p.control = decidir(p, otras, ["conf_b", "conf_c"], tau=1.0, modo="abstencion")
    html = pagina(None, [], "p", p)
    assert "El asistente se abstiene" in html and "Ver el resultado no verificado" in html

    p.control = decidir(p, otras[:1], ["conf_b"], tau=1.0, modo="aviso")
    assert "Respuesta verificada" in pagina(None, [], "p", p)


def test_pagina_sin_control():
    html = pagina(None, [], "p", _resp(["x"], [(1,)]))
    assert "Mecanismo de control:</b> desactivado" in html and "fiab" not in html.split("</style>")[1]
