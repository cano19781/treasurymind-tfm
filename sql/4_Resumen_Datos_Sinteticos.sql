-- Resumen estadístico de los datos sintéticos (Tabla 14). Solo lectura.
-- Fecha de referencia: 30-04-2026. Desviación típica muestral; cuartiles por interpolación lineal.
WITH v AS (
    SELECT 1 AS orden, N'Nominal de las posiciones (mill. EUR)' AS variable, CAST(NominalEUR AS FLOAT) / 1e6 AS valor
      FROM Agentes.FactPosicion WHERE FechaPosicion = '20260430'
    UNION ALL SELECT 2, N'Valor de mercado (mill. EUR)', CAST(ValorMercadoEUR AS FLOAT) / 1e6
      FROM Agentes.FactValoracion WHERE FechaValoracion = '20260430'
    UNION ALL SELECT 3, N'Plusvalías/minusvalías latentes (mill. EUR)', CAST(PlusMinusEUR AS FLOAT) / 1e6
      FROM Agentes.FactValoracion WHERE FechaValoracion = '20260430'
    UNION ALL SELECT 4, N'TIR (%)', CAST(TIR AS FLOAT) * 100
      FROM Agentes.FactValoracion WHERE FechaValoracion = '20260430'
    UNION ALL SELECT 5, N'Duración modificada (años)', CAST(ModifiedDuration AS FLOAT)
      FROM Agentes.FactRiesgo WHERE FechaRiesgo = '20260430'
    UNION ALL SELECT 6, N'DV01 (miles EUR)', CAST(DV01 AS FLOAT) / 1e3
      FROM Agentes.FactRiesgo WHERE FechaRiesgo = '20260430'
    UNION ALL SELECT 7, N'Efectividad de las coberturas (%)', CAST(Efectividad AS FLOAT) * 100
      FROM Agentes.FactCobertura WHERE FechaCobertura = '20260430'
    UNION ALL SELECT 8, N'Rentabilidad YTD instrumentos de mercado (%)', CAST(RentabilidadYTD AS FLOAT) * 100
      FROM Agentes.FactPrecioMercado WHERE FechaPrecio = '20260430'
    UNION ALL SELECT 9, N'Nominal de las operaciones (mill., divisa)', CAST(Nominal AS FLOAT) / 1e6
      FROM Agentes.FactOperacion
    UNION ALL SELECT 10, N'Importe de los flujos de caja (miles EUR)', CAST(ImporteEUR AS FLOAT) / 1e3
      FROM Agentes.FactCashFlow
    UNION ALL SELECT 11, N'TVPI fondos alternativos 31-03-2026', CAST(TVPI AS FLOAT)
      FROM Agentes.FactMetricasFondoAlternativo WHERE Fecha = '20260331'
    UNION ALL SELECT 12, N'Inflación anual 2010-2025 (p. p.)', CAST(InflacionPct AS FLOAT)
      FROM Agentes.FactInflacionAnual WHERE Anio BETWEEN 2010 AND 2025
),
cuartiles AS (
    SELECT DISTINCT orden,
           PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY valor) OVER (PARTITION BY orden) AS q1,
           PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY valor) OVER (PARTITION BY orden) AS mediana,
           PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY valor) OVER (PARTITION BY orden) AS q3
      FROM v WHERE valor IS NOT NULL
)
SELECT a.variable,
       a.n,
       ROUND(a.media, 2)   AS media,
       ROUND(a.desv, 2)    AS desv_tipica,
       ROUND(a.minimo, 2)  AS minimo,
       ROUND(c.q1, 2)      AS p25,
       ROUND(c.mediana, 2) AS mediana,
       ROUND(c.q3, 2)      AS p75,
       ROUND(a.maximo, 2)  AS maximo
  FROM (SELECT orden, variable, COUNT(valor) AS n, AVG(valor) AS media, STDEV(valor) AS desv,
               MIN(valor) AS minimo, MAX(valor) AS maximo
          FROM v GROUP BY orden, variable) AS a
  JOIN cuartiles AS c ON c.orden = a.orden
 ORDER BY a.orden;
