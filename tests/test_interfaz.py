import datetime
import decimal

from treasurymind.servicio import Respuesta, valor_para_mostrar
from treasurymind.web import _formatear, pagina


def test_formato_numeros_en_espanol():
    assert _formatear(1234567.891) == ("1.234.567,89", True)
    assert _formatear(2027) == ("2027", True)
    assert _formatear(150000) == ("150.000", True)
    assert _formatear(None) == ("—", False)


def test_valores_de_la_base_de_datos():
    assert valor_para_mostrar(decimal.Decimal("10.50")) == 10.5
    assert valor_para_mostrar(datetime.datetime(2026, 4, 30)) == "2026-04-30"
    assert valor_para_mostrar(datetime.date(2027, 1, 15)) == "2027-01-15"


def test_la_pagina_escapa_el_contenido():
    r = Respuesta(pregunta="<script>alert(1)</script>", estado="ok", sql="SELECT 1 AS x",
                  columnas=["x"], filas=[["<b>"]], total_filas=1, configuracion="prueba", fecha="2026-12-02T10:00:00")
    html = pagina(None, ["¿Ejemplo?"], r.pregunta, r)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert "SELECT 1 AS x" in html


def test_error_sin_resultado():
    r = Respuesta(pregunta="p", estado="rechazada", sql="DELETE FROM t", mensaje="palabra no permitida: DELETE",
                  configuracion="prueba", fecha="2026-12-02T10:00:00")
    html = pagina(None, [], "p", r)
    assert "Consulta rechazada" in html
    assert "<table>" not in html
