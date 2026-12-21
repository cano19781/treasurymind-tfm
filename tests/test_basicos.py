import datetime
import decimal

import pytest

from treasurymind.db import Resultado, SQLRechazada, validar_solo_lectura
from treasurymind.evaluacion import comparar, es_ordenada, normalizar
from treasurymind.referencia import extraer_sql


@pytest.mark.parametrize("sql", [
    "SELECT 1",
    "select * from Agentes.DimCartera;",
    "WITH t AS (SELECT 1 AS a) SELECT a FROM t",
    "-- comentario\nSELECT 1",
])
def test_acepta_consultas_de_lectura(sql):
    assert validar_solo_lectura(sql)


@pytest.mark.parametrize("sql", [
    "DELETE FROM Agentes.DimCartera",
    "SELECT * INTO #t FROM Agentes.DimCartera",
    "SELECT 1; DROP TABLE Agentes.DimCartera",
    "UPDATE Agentes.DimCartera SET Activa = 0",
    "EXEC sp_who",
    "SELECT 1 /* ; */ ; SELECT 2",
    "",
])
def test_rechaza_consultas_no_permitidas(sql):
    with pytest.raises(SQLRechazada):
        validar_solo_lectura(sql)


def test_normalizacion():
    assert normalizar(decimal.Decimal("10.004")) == "10.00"
    assert normalizar(10) == normalizar(10.0) == "10.00"
    assert normalizar(None) == "NULL"
    assert normalizar(datetime.datetime(2026, 4, 30)) == "2026-04-30"
    assert normalizar("  ABC ") == "ABC"


def test_comparacion_ignora_orden_de_filas_y_columnas():
    ref = Resultado(["a", "b"], [(1, "x"), (2, "y")])
    gen = Resultado(["b2", "a2"], [("y", 2), ("x", 1)])
    r = comparar(ref, gen)
    assert r["principal"] and r["mismas_columnas"] and not r["estricta"]


def test_comparacion_detecta_diferencias():
    ref = Resultado(["a"], [(1,), (2,)])
    assert not comparar(ref, Resultado(["a"], [(1,)]))["principal"]
    assert not comparar(ref, Resultado(["a"], [(1,), (3,)]))["principal"]


def test_flexible_admite_columnas_adicionales():
    ref = Resultado(["isin"], [("ES1",), ("ES2",)])
    gen = Resultado(["isin", "nombre"], [("ES2", "B"), ("ES1", "A")])
    r = comparar(ref, gen)
    assert r["principal"] and not r["mismas_columnas"]


def test_las_columnas_deben_coincidir_fila_a_fila():
    # Mismos valores en cada columna, pero emparejados en filas distintas: no es correcta.
    ref = Resultado(["cartera", "importe"], [("A", 1), ("B", 2)])
    gen = Resultado(["cartera", "importe", "extra"], [("A", 2, "x"), ("B", 1, "y")])
    assert not comparar(ref, gen)["principal"]
    # Columna adicional con los mismos valores que otra: se prueba cada asignación posible.
    gen2 = Resultado(["copia", "cartera", "importe"], [(1, "A", 1), (2, "B", 2)])
    assert comparar(ref, gen2)["principal"]


def test_orden_en_consultas_con_top():
    assert es_ordenada("SELECT TOP 5 * FROM t ORDER BY x")
    ref = Resultado(["a"], [(1,), (2,)])
    assert not comparar(ref, Resultado(["a"], [(2,), (1,)]), ordenada=True)["principal"]


def test_extraer_sql():
    assert extraer_sql("Aquí está:\n```sql\nSELECT 1\n```") == "SELECT 1"
    assert extraer_sql("SELECT 2") == "SELECT 2"
