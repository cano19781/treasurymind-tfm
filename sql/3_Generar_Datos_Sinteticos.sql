/* ============================================================================
   TreasuryMind AI - Generación de datos sintéticos del núcleo experimental
   Motor: SQL Server 2016 o superior. Esquema: Agentes

   Uso: ejecutar primero 2_Modelo_Nucleo_DDL.sql (crea las tablas vacías) y
   después este script. Con la misma semilla se obtienen exactamente los
   mismos datos: los valores aleatorios no usan RAND() ni NEWID(), sino un
   hash SHA-256 de la semilla y de una clave (Agentes.fnAleatorio).

   Fecha de referencia: 30-04-2026. Fotos de cartera a cierre de cada mes
   desde 31-01-2025 hasta 30-04-2026.

   Todas las entidades (emisores corporativos, gestoras, fondos,
   contrapartes) son ficticias. Las series de inflación son valores
   aproximados que deben sustituirse por la serie oficial antes de usarlas.
============================================================================ */

SET NOCOUNT ON;
SET DATEFORMAT ymd;   -- las fechas literales del script están en formato AAAA-MM-DD
GO

CREATE OR ALTER FUNCTION Agentes.fnAleatorio (@Semilla INT, @Clave VARCHAR(200))
RETURNS FLOAT
WITH SCHEMABINDING
AS
BEGIN
    -- Número pseudoaleatorio en [0, 1) determinista a partir de la semilla y la clave
    RETURN CAST(CAST(SUBSTRING(HASHBYTES('SHA2_256', CONCAT(@Semilla, '|', @Clave)), 1, 4) AS BIGINT) AS FLOAT) / 4294967296.0;
END;
GO

DECLARE @S INT = 20260430;                 -- semilla de generación
DECLARE @Ref DATE = '2026-04-30';          -- fecha de referencia

IF EXISTS (SELECT 1 FROM Agentes.DimCartera)
    THROW 50001, 'Las tablas ya contienen datos. Ejecute antes 2_Modelo_Nucleo_DDL.sql.', 1;

/* ---------- Auxiliares: fechas de foto y tipos de cambio ---------- */
CREATE TABLE #Fechas (t INT PRIMARY KEY, Fecha DATE NOT NULL);
INSERT #Fechas SELECT n, EOMONTH(DATEADD(month, n - 1, '2025-01-31'))
FROM (SELECT TOP 16 ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS n FROM sys.all_objects) x;

CREATE TABLE #Fx (Divisa CHAR(3) PRIMARY KEY, Fx DECIMAL(18,8));
INSERT #Fx VALUES ('EUR', 1), ('USD', 0.92), ('GBP', 1.17), ('CHF', 1.05), ('JPY', 0.0062);

CREATE TABLE #N (n INT PRIMARY KEY);
INSERT #N SELECT TOP 400 ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) FROM sys.all_objects a CROSS JOIN sys.all_objects b;

/* ---------- DimCartera ---------- */
SET IDENTITY_INSERT Agentes.DimCartera ON;
INSERT Agentes.DimCartera (CarteraId, CodCartera, NomCartera, TipoCartera, ClasificacionContable, CentroGestor, Activa) VALUES
 (1, 'CART_RF_HTC',   'Cartera Renta Fija HTC',         'Renta Fija',   'HTC',   'Tesorería', 1),
 (2, 'CART_RF_HTCS',  'Cartera Renta Fija HTCS',        'Renta Fija',   'HTCS',  'Tesorería', 1),
 (3, 'CART_RV_FVOCI', 'Cartera Capital FVOCI',          'Capital',      'FVOCI', 'Inversiones', 1),
 (4, 'CART_RV_FVTPL', 'Cartera Capital FVTPL',          'Capital',      'FVTPL', 'Inversiones', 1),
 (5, 'CART_ALT',      'Cartera Alternativos FVTPL',     'Alternativos', 'FVTPL', 'Inversiones', 1),
 (6, 'CART_DER',      'Cartera Derivados de Cobertura', 'Derivados',    'FVTPL', 'Tesorería', 1),
 (7, 'CART_RF_HIST',  'Cartera Renta Fija Histórica',   'Renta Fija',   'HTC',   'Tesorería', 0);
SET IDENTITY_INSERT Agentes.DimCartera OFF;

/* ---------- DimModeloNegocio ---------- */
SET IDENTITY_INSERT Agentes.DimModeloNegocio ON;
INSERT Agentes.DimModeloNegocio (ModeloNegocioId, CodModeloNegocio, NomModeloNegocio, TipoCartera, OrdenReporte, CarteraId) VALUES
 (1,  'MN_HTC_SOB',   'Deuda pública a coste amortizado',                 'Renta Fija',   1, 1),
 (2,  'MN_HTC_CORP',  'Renta fija corporativa a coste amortizado',        'Renta Fija',   2, 1),
 (3,  'MN_HTC_PAG',   'Pagarés a coste amortizado',                       'Renta Fija',   3, 1),
 (4,  'MN_HTCS_SOB',  'Deuda pública HTCS',                               'Renta Fija',   1, 2),
 (5,  'MN_HTCS_CORP', 'Renta fija corporativa HTCS',                      'Renta Fija',   2, 2),
 (6,  'MN_HTCS_SWAP', 'Bonos swapeados (cobertura de valor razonable)',   'Renta Fija',   3, 2),
 (7,  'MN_HTCS_INF',  'Bonos ligados a inflación con cobertura',          'Renta Fija',   4, 2),
 (8,  'MN_FVOCI',     'Participaciones estratégicas',                     'Capital',      1, 3),
 (9,  'MN_FVTPL_RV',  'Renta variable cotizada',                          'Capital',      1, 4),
 (10, 'MN_ALT',       'Fondos de inversión alternativa',                  'Alternativos', 1, 5),
 (11, 'MN_DER',       'Derivados de cobertura',                           'Derivados',    1, 6);
SET IDENTITY_INSERT Agentes.DimModeloNegocio OFF;

/* ---------- DimEmisor ---------- */
SET IDENTITY_INSERT Agentes.DimEmisor ON;
INSERT Agentes.DimEmisor (EmisorId, CodEmisor, NomEmisor, Pais, Sector, Industria, TipoEmisor) VALUES
 (1,  'EM001', 'Reino de España',                    'España',         'Gobierno', 'Administración central', 'Soberano'),
 (2,  'EM002', 'República Italiana',                 'Italia',         'Gobierno', 'Administración central', 'Soberano'),
 (3,  'EM003', 'República Francesa',                 'Francia',        'Gobierno', 'Administración central', 'Soberano'),
 (4,  'EM004', 'República Federal de Alemania',      'Alemania',       'Gobierno', 'Administración central', 'Soberano'),
 (5,  'EM005', 'República Portuguesa',               'Portugal',       'Gobierno', 'Administración central', 'Soberano'),
 (6,  'EM006', 'Tesoro de Estados Unidos',           'Estados Unidos', 'Gobierno', 'Administración central', 'Soberano'),
 (7,  'EM007', 'Banco Supranacional Europeo',        'Luxemburgo',     'Gobierno', 'Banca de desarrollo',    'Supranacional'),
 (8,  'EM008', 'Agencia Pública de Financiación',    'España',         'Gobierno', 'Agencia pública',        'Agencia'),
 (9,  'EM009', 'Aldebarán Energía SA',               'España',         'Energía',            'Petróleo y gas',        'Corporativo'),
 (10, 'EM010', 'Banco Altamar SA',                   'España',         'Financiero',         'Banca',                 'Financiero'),
 (11, 'EM011', 'Banca Cassiopea SpA',                'Italia',         'Financiero',         'Banca',                 'Financiero'),
 (12, 'EM012', 'Borealis Utilities SA',              'España',         'Utilities',          'Electricidad',          'Corporativo'),
 (13, 'EM013', 'Capella Telecom SA',                 'Francia',        'Telecomunicaciones', 'Telefonía',             'Corporativo'),
 (14, 'EM014', 'Carina Salud SA',                    'España',         'Salud',              'Hospitales',            'Corporativo'),
 (15, 'EM015', 'Deneb Industrial AG',                'Alemania',       'Industrial',         'Maquinaria',            'Corporativo'),
 (16, 'EM016', 'Electra Redes SpA',                  'Italia',         'Utilities',          'Redes eléctricas',      'Corporativo'),
 (17, 'EM017', 'Fénix Inmobiliaria SA',              'España',         'Inmobiliario',       'Patrimonio en renta',   'Corporativo'),
 (18, 'EM018', 'Gemma Consumo SA',                   'Francia',        'Consumo',            'Distribución',          'Corporativo'),
 (19, 'EM019', 'Hydra Tecnología NV',                'Países Bajos',   'Tecnología',         'Software',              'Corporativo'),
 (20, 'EM020', 'Ícaro Aseguradora SA',               'España',         'Financiero',         'Seguros',               'Financiero'),
 (21, 'EM021', 'Júpiter Holdings SA',                'Luxemburgo',     'Industrial',         'Holding industrial',    'Corporativo'),
 (22, 'EM022', 'Lyra Pharma AG',                     'Suiza',          'Salud',              'Farmacéutica',          'Corporativo'),
 (23, 'EM023', 'Mira Retail plc',                    'Reino Unido',    'Consumo',            'Distribución',          'Corporativo'),
 (24, 'EM024', 'Nova Semiconductores Inc',           'Estados Unidos', 'Tecnología',         'Semiconductores',       'Corporativo'),
 (25, 'EM025', 'Pegaso Energy Inc',                  'Estados Unidos', 'Energía',            'Petróleo y gas',        'Corporativo'),
 (26, 'EM026', 'Polaris Bank plc',                   'Reino Unido',    'Financiero',         'Banca',                 'Financiero'),
 (27, 'EM027', 'Rigel Automoción SA',                'España',         'Industrial',         'Automoción',            'Corporativo'),
 (28, 'EM028', 'Sirio Telecomunicaciones SpA',       'Italia',         'Telecomunicaciones', 'Telefonía',             'Corporativo'),
 (29, 'EM029', 'Tauro Alimentación SA',              'España',         'Consumo',            'Alimentación',          'Corporativo'),
 (30, 'EM030', 'Vega Renovables SA',                 'Portugal',       'Utilities',          'Renovables',            'Corporativo'),
 (31, 'EM031', 'Wezen Electronics KK',               'Japón',          'Tecnología',         'Electrónica',           'Corporativo'),
 (32, 'EM032', 'Zeta Logística SE',                  'Alemania',       'Industrial',         'Logística',             'Corporativo'),
 (33, 'EM033', 'Antares Servicios Financieros SA',   'España',         'Financiero',         'Crédito al consumo',    'Financiero');
SET IDENTITY_INSERT Agentes.DimEmisor OFF;

/* ---------- Especificación de instrumentos (tabla de trabajo) ---------- */
CREATE TABLE #Inst (
    Id INT PRIMARY KEY, Categoria VARCHAR(20), Nom VARCHAR(300), TipoActivo VARCHAR(100), TipoProducto VARCHAR(100),
    Divisa CHAR(3), FechaEmision DATE, FechaVencimiento DATE, EsCallable BIT, EsInflacion BIT, EsDerivado BIT,
    EmisorId INT, ModeloNegocioId INT, CarteraId INT, Cupon DECIMAL(9,4), Nominal DECIMAL(28,6),
    FechaCompra DATE, FechaVenta DATE, PrecioBase FLOAT, Tendencia FLOAT, Rating VARCHAR(20),
    Vertical VARCHAR(100), Vintage INT, CubreId INT, TipoCobertura VARCHAR(10));

-- A) Bonos soberanos (1-30)
INSERT #Inst (Id, Categoria, EmisorId)
SELECT n, 'SOB', CASE WHEN n <= 10 THEN 1 WHEN n <= 16 THEN 2 WHEN n <= 21 THEN 3 WHEN n <= 25 THEN 4 WHEN n <= 28 THEN 5 ELSE 6 END
FROM #N WHERE n <= 30;
UPDATE #Inst SET
    FechaVencimiento = DATEADD(month, CASE Id WHEN 2 THEN 1 WHEN 12 THEN 2 ELSE (Id * 13) % 170 + 4 END, '2026-05-15'),
    TipoActivo = 'Renta Fija', TipoProducto = 'Bono Soberano', EsCallable = 0, EsInflacion = 0, EsDerivado = 0,
    Divisa = CASE WHEN EmisorId = 6 THEN 'USD' ELSE 'EUR' END,
    CarteraId = CASE WHEN Id % 2 = 1 AND EmisorId <> 6 THEN 1 ELSE 2 END
WHERE Categoria = 'SOB';
UPDATE #Inst SET ModeloNegocioId = CASE CarteraId WHEN 1 THEN 1 ELSE 4 END,
    Rating = CASE EmisorId WHEN 1 THEN 'A' WHEN 2 THEN 'BBB' WHEN 3 THEN 'AA-' WHEN 4 THEN 'AAA' WHEN 5 THEN 'A-' ELSE 'AA+' END
WHERE Categoria = 'SOB';

-- B) Bonos corporativos (31-70)
INSERT #Inst (Id, Categoria, EmisorId) SELECT n, 'CORP', 9 + (n % 25) FROM #N WHERE n BETWEEN 31 AND 70;
UPDATE #Inst SET
    FechaVencimiento = DATEADD(month, (Id * 7) % 120 + 6, '2026-05-15'),
    TipoActivo = 'Renta Fija', TipoProducto = 'Bono Corporativo', EsInflacion = 0, EsDerivado = 0,
    EsCallable = CASE WHEN Id % 3 = 0 THEN 1 ELSE 0 END,
    CarteraId = CASE WHEN Id % 2 = 0 THEN 1 ELSE 2 END,
    ModeloNegocioId = CASE WHEN Id IN (35, 45, 55, 65) THEN 6 WHEN Id % 2 = 0 THEN 2 ELSE 5 END,
    Rating = CASE WHEN Agentes.fnAleatorio(@S, CONCAT('rat|', Id)) < 0.25
                  THEN CHOOSE(1 + CAST(Agentes.fnAleatorio(@S, CONCAT('hy|', Id)) * 5 AS INT), 'BB+', 'BB', 'BB-', 'B+', 'B')
                  ELSE CHOOSE(1 + CAST(Agentes.fnAleatorio(@S, CONCAT('ig|', Id)) * 7 AS INT), 'AA-', 'A+', 'A', 'A-', 'BBB+', 'BBB', 'BBB-') END
WHERE Categoria = 'CORP';

-- C) Bonos ligados a la inflación (71-76): CF en impares, VR en pares
INSERT #Inst (Id, Categoria, EmisorId, FechaVencimiento, Rating) VALUES
 (71, 'INF', 1, '2030-11-30', 'A'), (72, 'INF', 1, '2033-11-30', 'A'), (73, 'INF', 2, '2029-05-15', 'BBB'),
 (74, 'INF', 2, '2035-05-15', 'BBB'), (75, 'INF', 3, '2032-07-25', 'AA-'), (76, 'INF', 3, '2036-07-25', 'AA-');
UPDATE #Inst SET TipoActivo = 'Renta Fija', TipoProducto = 'Bono Ligado a Inflación', EsCallable = 0, EsInflacion = 1, EsDerivado = 0,
    Divisa = 'EUR', CarteraId = 2, ModeloNegocioId = 7 WHERE Categoria = 'INF';

-- D) Pagarés (77-84), tres de ellos con vencimiento en junio de 2026
INSERT #Inst (Id, Categoria, EmisorId, FechaEmision, FechaVencimiento, Rating) VALUES
 (77, 'PAG', 10, '2025-11-20', '2026-05-20', 'BBB+'), (78, 'PAG', 12, '2025-12-10', '2026-06-10', 'BBB'),
 (79, 'PAG', 27, '2025-12-19', '2026-06-19', 'BBB-'), (80, 'PAG', 29, '2026-01-29', '2026-06-29', 'BB+'),
 (81, 'PAG', 33, '2026-01-15', '2026-07-15', 'BBB'),  (82, 'PAG', 17, '2026-02-27', '2026-08-28', 'BB'),
 (83, 'PAG', 32, '2025-10-15', '2026-10-15', 'BBB+'), (84, 'PAG', 14, '2025-12-15', '2026-12-15', 'BBB');
UPDATE #Inst SET TipoActivo = 'Renta Fija', TipoProducto = 'Pagaré', EsCallable = 0, EsInflacion = 0, EsDerivado = 0,
    Divisa = 'EUR', CarteraId = 1, ModeloNegocioId = 3, Cupon = 0 WHERE Categoria = 'PAG';

-- E) Acciones (85-109)
INSERT #Inst (Id, Categoria, EmisorId) SELECT n, 'RV', 9 + (n - 85) FROM #N WHERE n BETWEEN 85 AND 109;
UPDATE #Inst SET TipoActivo = 'Renta Variable', TipoProducto = 'Acción', EsCallable = 0, EsInflacion = 0, EsDerivado = 0,
    CarteraId = CASE WHEN Id % 3 = 0 THEN 3 ELSE 4 END, ModeloNegocioId = CASE WHEN Id % 3 = 0 THEN 8 ELSE 9 END
WHERE Categoria = 'RV';

-- Divisa de corporativos y acciones según el país del emisor
UPDATE i SET Divisa = CASE e.Pais WHEN 'Estados Unidos' THEN 'USD' WHEN 'Reino Unido' THEN 'GBP' WHEN 'Suiza' THEN 'CHF' WHEN 'Japón' THEN 'JPY' ELSE 'EUR' END
FROM #Inst i JOIN Agentes.DimEmisor e ON e.EmisorId = i.EmisorId WHERE i.Categoria IN ('CORP', 'RV');

-- F) Derivados de cobertura (110-119): asset swaps de los bonos swapeados e IRS de los ligados a inflación
INSERT #Inst (Id, Categoria, CubreId, TipoCobertura) VALUES
 (110, 'SWAP', 35, 'VR'), (111, 'SWAP', 45, 'VR'), (112, 'SWAP', 55, 'VR'), (113, 'SWAP', 65, 'VR'),
 (114, 'SWAP', 71, 'CF'), (115, 'SWAP', 72, 'VR'), (116, 'SWAP', 73, 'CF'), (117, 'SWAP', 74, 'VR'),
 (118, 'SWAP', 75, 'CF'), (119, 'SWAP', 76, 'VR');
UPDATE s SET TipoActivo = 'Derivado', TipoProducto = CASE WHEN s.CubreId < 71 THEN 'Asset Swap' ELSE 'IRS' END,
    EsCallable = 0, EsInflacion = 0, EsDerivado = 1, Divisa = 'EUR', CarteraId = 6,
    ModeloNegocioId = CASE WHEN s.CubreId < 71 THEN 6 ELSE 11 END, FechaVencimiento = b.FechaVencimiento
FROM #Inst s JOIN #Inst b ON b.Id = s.CubreId WHERE s.Categoria = 'SWAP';

-- G) Fondos alternativos (130-153)
INSERT #Inst (Id, Categoria, Nom, Vertical, Vintage) VALUES
 (130, 'FONDO', 'Altair Buyout Fund II', 'Private Equity', 2016), (131, 'FONDO', 'Fomalhaut Growth Fund III', 'Private Equity', 2016),
 (132, 'FONDO', 'Gienah Buyout Partners I', 'Private Equity', 2016), (133, 'FONDO', 'Altair Buyout Fund III', 'Private Equity', 2019),
 (134, 'FONDO', 'Boreal Private Equity IV', 'Private Equity', 2014), (135, 'FONDO', 'Cefeo Mid-Market Fund', 'Private Equity', 2012),
 (136, 'FONDO', 'Fomalhaut Growth Fund IV', 'Private Equity', 2020), (137, 'FONDO', 'Gienah Buyout Partners II', 'Private Equity', 2021),
 (138, 'FONDO', 'Altair Iberia Fund I', 'Private Equity', 2011), (139, 'FONDO', 'Cefeo Small Cap II', 'Private Equity', 2017),
 (140, 'FONDO', 'Boreal Infrastructure Fund I', 'Infraestructuras', 2013), (141, 'FONDO', 'Deneb Infraestructuras I', 'Infraestructuras', 2012),
 (142, 'FONDO', 'Deneb Infraestructuras II', 'Infraestructuras', 2016), (143, 'FONDO', 'Deneb Energy Transition', 'Infraestructuras', 2021),
 (144, 'FONDO', 'Cefeo Infra Europe', 'Infraestructuras', 2018), (145, 'FONDO', 'Boreal Infrastructure Fund II', 'Infraestructuras', 2019),
 (146, 'FONDO', 'Gienah Core Infra', 'Infraestructuras', 2015), (147, 'FONDO', 'Electra Senior Debt I', 'Direct Lending', 2014),
 (148, 'FONDO', 'Electra Senior Debt II', 'Direct Lending', 2018), (149, 'FONDO', 'Electra Unitranche III', 'Direct Lending', 2022),
 (150, 'FONDO', 'Altair Credit Opportunities', 'Direct Lending', 2017), (151, 'FONDO', 'Cefeo Direct Lending', 'Direct Lending', 2013),
 (152, 'FONDO', 'Fomalhaut Private Credit', 'Direct Lending', 2020), (153, 'FONDO', 'Gienah Lending Partners', 'Direct Lending', 2016);
UPDATE #Inst SET TipoActivo = 'Fondo Alternativo',
    TipoProducto = CASE Vertical WHEN 'Private Equity' THEN 'Fondo Private Equity' WHEN 'Infraestructuras' THEN 'Fondo Infraestructuras' ELSE 'Fondo Direct Lending' END,
    EsCallable = 0, EsInflacion = 0, EsDerivado = 0, Divisa = 'EUR', CarteraId = 5, ModeloNegocioId = 10,
    FechaEmision = DATEFROMPARTS(Vintage, 6, 30), FechaCompra = DATEFROMPARTS(Vintage, 6, 30),
    Nominal = 5000000 + ROUND(Agentes.fnAleatorio(@S, CONCAT('comp|', Id)) * 20, 0) * 1000000
WHERE Categoria = 'FONDO';

/* Atributos comunes de renta fija y renta variable */
UPDATE #Inst SET
    Cupon = ROUND(0.5 + Agentes.fnAleatorio(@S, CONCAT('cup|', Id)) * (CASE WHEN Categoria = 'INF' THEN 1.5 ELSE 4 END), 3),
    FechaEmision = DATEADD(year, -(5 + Id % 8), FechaVencimiento),
    Nominal = (1 + ROUND(Agentes.fnAleatorio(@S, CONCAT('nom|', Id)) * 19, 0)) * 1000000,
    PrecioBase = 92 + Agentes.fnAleatorio(@S, CONCAT('pb|', Id)) * 12,
    Tendencia = -0.01 + Agentes.fnAleatorio(@S, CONCAT('tend|', Id)) * 0.03
WHERE Categoria IN ('SOB', 'CORP', 'INF');
UPDATE #Inst SET Nominal = (2 + ROUND(Agentes.fnAleatorio(@S, CONCAT('nom|', Id)) * 13, 0)) * 1000000,
    PrecioBase = 97 + Agentes.fnAleatorio(@S, CONCAT('pb|', Id)) * 2, Tendencia = 0.02, FechaCompra = FechaEmision
WHERE Categoria = 'PAG';
UPDATE #Inst SET Nominal = (1 + ROUND(Agentes.fnAleatorio(@S, CONCAT('nom|', Id)) * 9, 0)) * 1000000,
    PrecioBase = 10 + Agentes.fnAleatorio(@S, CONCAT('pb|', Id)) * 140,
    Tendencia = -0.30 + Agentes.fnAleatorio(@S, CONCAT('tend|', Id)) * 0.55
WHERE Categoria = 'RV';

/* Fechas de compra y de venta: la mayoría de posiciones vienen de antes del periodo */
UPDATE #Inst SET
    FechaCompra = CASE WHEN Agentes.fnAleatorio(@S, CONCAT('fc|', Id)) < 0.6 OR Id IN (2, 12) THEN '2024-12-16'
                       ELSE DATEADD(day, 15, DATEADD(month, CAST(Agentes.fnAleatorio(@S, CONCAT('mc|', Id)) * 15 AS INT), '2025-01-01')) END
WHERE Categoria IN ('SOB', 'CORP', 'INF', 'RV');
UPDATE #Inst SET FechaCompra = '2024-12-16' WHERE Categoria = 'INF' OR Id IN (35, 45, 55, 65);
UPDATE #Inst SET FechaVenta = DATEADD(month, 3 + CAST(Agentes.fnAleatorio(@S, CONCAT('mv|', Id)) * 6 AS INT), FechaCompra)
WHERE Categoria IN ('SOB', 'CORP', 'RV') AND Id NOT IN (2, 12, 35, 45, 55, 65)
  AND Agentes.fnAleatorio(@S, CONCAT('venta|', Id)) < 0.12;
UPDATE #Inst SET FechaVenta = NULL WHERE FechaVenta > '2026-03-31';

/* Derivados: mismo nominal y fechas que el bono cubierto */
UPDATE s SET Nominal = b.Nominal, FechaCompra = b.FechaCompra, FechaEmision = b.FechaCompra, Cupon = NULL
FROM #Inst s JOIN #Inst b ON b.Id = s.CubreId WHERE s.Categoria = 'SWAP';

/* Nombres de los instrumentos */
UPDATE i SET Nom = CASE
    WHEN i.Categoria IN ('SOB', 'CORP', 'INF') THEN CONCAT(CASE i.Categoria WHEN 'INF' THEN 'Bono ligado a inflación ' ELSE 'Bono ' END, e.NomEmisor, ' ', FORMAT(i.Cupon, '0.000', 'es-ES'), ' % ', YEAR(i.FechaVencimiento))
    WHEN i.Categoria = 'PAG' THEN CONCAT('Pagaré ', e.NomEmisor, ' ', FORMAT(i.FechaVencimiento, 'dd-MM-yyyy'))
    WHEN i.Categoria = 'RV' THEN CONCAT('Acción ', e.NomEmisor)
    ELSE i.Nom END
FROM #Inst i LEFT JOIN Agentes.DimEmisor e ON e.EmisorId = i.EmisorId;
UPDATE s SET Nom = CONCAT(s.TipoProducto, ' cobertura ', b.Nom) FROM #Inst s JOIN #Inst b ON b.Id = s.CubreId WHERE s.Categoria = 'SWAP';

/* ---------- DimInstrumento ---------- */
SET IDENTITY_INSERT Agentes.DimInstrumento ON;
INSERT Agentes.DimInstrumento (InstrumentoId, CodInstrumento, ISIN, NomInstrumento, TipoActivo, TipoProducto, Divisa, FechaEmision,
    FechaVencimiento, EsCallable, EsPuttable, EsInflacion, EsDerivado, EmisorId, ModeloNegocioId, TipoInstrumentoCapital,
    EsFondoCosteCero, EsPosicionSobrevenida, CumpleTestInstrumentoPatrimonio, VerticalAlternativos, Vintage)
SELECT Id, CONCAT('INS', FORMAT(Id, '00000')),
       CASE WHEN Categoria IN ('SWAP', 'FONDO') THEN NULL ELSE CONCAT('ZZ', FORMAT(Id, '0000000000')) END,
       Nom, TipoActivo, TipoProducto, Divisa, FechaEmision, FechaVencimiento, EsCallable, 0, EsInflacion, EsDerivado,
       EmisorId, ModeloNegocioId,
       CASE WHEN Categoria = 'RV' THEN 'Acción cotizada' WHEN Categoria = 'FONDO' THEN 'Participación en fondo' END,
       0, 0, CASE WHEN Categoria = 'RV' THEN 1 WHEN Categoria = 'FONDO' THEN 0 END, Vertical, Vintage
FROM #Inst;
SET IDENTITY_INSERT Agentes.DimInstrumento OFF;

/* ---------- DimInstrumentoMercado y BridgeInstrumentoMercado (renta fija cotizada y acciones) ---------- */
SET IDENTITY_INSERT Agentes.DimInstrumentoMercado ON;
INSERT Agentes.DimInstrumentoMercado (InstrumentoMercadoId, ISIN, TickerMercado, CodInstrumentoMercado, NomInstrumento, TipoActivo, Divisa, EmisorId, Rating, PaisRiesgo, SectorMercado)
SELECT i.Id, CONCAT('ZZ', FORMAT(i.Id, '0000000000')), CONCAT('TK', FORMAT(i.Id, '0000')), CONCAT('MKT', FORMAT(i.Id, '00000')),
       i.Nom, i.TipoActivo, i.Divisa, i.EmisorId, i.Rating,
       CASE WHEN i.EmisorId = 21 THEN 'Francia' ELSE e.Pais END,
       CASE WHEN i.EmisorId = 21 THEN 'Financiero' WHEN i.EmisorId = 33 THEN 'Inmobiliario' WHEN i.EmisorId = 20 THEN 'Seguros' ELSE e.Sector END
FROM #Inst i JOIN Agentes.DimEmisor e ON e.EmisorId = i.EmisorId
WHERE i.Categoria IN ('SOB', 'CORP', 'INF', 'RV');
SET IDENTITY_INSERT Agentes.DimInstrumentoMercado OFF;

INSERT Agentes.BridgeInstrumentoMercado (InstrumentoId, InstrumentoMercadoId, ISIN, TickerMercado, CodInstrumentoOrigen, CodInstrumentoMercado,
    TipoMatch, PrioridadMatch, EsMatchPrincipal, FechaInicioVigencia, EstadoMatch)
SELECT m.InstrumentoMercadoId, m.InstrumentoMercadoId, m.ISIN, m.TickerMercado, CONCAT('INS', FORMAT(m.InstrumentoMercadoId, '00000')),
       m.CodInstrumentoMercado, 'ISIN', 1, 1, '2024-01-01', 'ACTIVO'
FROM Agentes.DimInstrumentoMercado m;

/* ---------- DimContraparte y DimGestora ---------- */
SET IDENTITY_INSERT Agentes.DimContraparte ON;
INSERT Agentes.DimContraparte (ContraparteId, CodContraparte, NomContraparte, TipoContraparte, Pais, RatingInterno) VALUES
 (1, 'CP001', 'Banco Orion',                      'Banco',                  'España',         'A'),
 (2, 'CP002', 'Banco Vega',                       'Banco',                  'Francia',        'A+'),
 (3, 'CP003', 'Banco Lyra',                       'Banco',                  'Alemania',       'AA-'),
 (4, 'CP004', 'Banco Atria',                      'Banco',                  'Italia',         'BBB+'),
 (5, 'CP005', 'Sirius Valores',                   'Broker',                 'España',         'BBB'),
 (6, 'CP006', 'Procyon Markets',                  'Broker',                 'Reino Unido',    'A-'),
 (7, 'CP007', 'Cámara Europea de Compensación',   'Cámara de Compensación', 'Alemania',       'AA'),
 (8, 'CP008', 'Cámara Ibérica de Compensación',   'Cámara de Compensación', 'España',         'AA-'),
 (9, 'CP009', 'Banco Mizar',                      'Banco',                  'Estados Unidos', 'A');
SET IDENTITY_INSERT Agentes.DimContraparte OFF;

SET IDENTITY_INSERT Agentes.DimGestora ON;
INSERT Agentes.DimGestora (GestoraId, NomGestora, Pais) VALUES
 (1, 'Altair Capital', 'España'), (2, 'Boreal Partners', 'Reino Unido'), (3, 'Cefeo Asset Management', 'Francia'),
 (4, 'Deneb Infraestructuras', 'España'), (5, 'Electra Credit', 'Luxemburgo'), (6, 'Fomalhaut Equity', 'Estados Unidos'),
 (7, 'Gienah Capital', 'Países Bajos');
SET IDENTITY_INSERT Agentes.DimGestora OFF;

/* ---------- DimFondoAlternativo ---------- */
INSERT Agentes.DimFondoAlternativo (InstrumentoId, NomFondo, GestoraId, Vertical, Vintage)
SELECT Id, Nom, g.GestoraId, Vertical, Vintage
FROM #Inst i JOIN Agentes.DimGestora g ON i.Nom LIKE LEFT(g.NomGestora, CHARINDEX(' ', g.NomGestora + ' ') - 1) + ' %'
WHERE i.Categoria = 'FONDO';

/* ---------- Precios: un precio por instrumento y fecha (t = 0 es 31-12-2024) ---------- */
CREATE TABLE #Precio (Id INT, t INT, Fecha DATE, Precio FLOAT, PRIMARY KEY (Id, t));
INSERT #Precio
SELECT i.Id, f.t, f.Fecha,
       i.PrecioBase * (1 + i.Tendencia * f.t / 12.0 + (CASE WHEN i.Categoria = 'RV' THEN 0.10 ELSE 0.02 END) * (Agentes.fnAleatorio(@S, CONCAT('p|', i.Id, '|', f.t)) - 0.5))
FROM #Inst i
CROSS JOIN (SELECT t, Fecha FROM #Fechas UNION ALL SELECT 0, '2024-12-31') f
WHERE i.Categoria IN ('SOB', 'CORP', 'INF', 'RV', 'PAG');
-- Los pagarés convergen a 100 al vencimiento
UPDATE p SET Precio = 100 - (100 - i.PrecioBase) * CASE WHEN DATEDIFF(day, i.FechaEmision, i.FechaVencimiento) > 0
         THEN CAST(DATEDIFF(day, p.Fecha, i.FechaVencimiento) AS FLOAT) / DATEDIFF(day, i.FechaEmision, i.FechaVencimiento) ELSE 0 END
FROM #Precio p JOIN #Inst i ON i.Id = p.Id WHERE i.Categoria = 'PAG';

INSERT Agentes.FactPrecioMercado (FechaPrecio, InstrumentoMercadoId, PrecioLimpio, PrecioSucio, PrecioCierre, PrecioInicioAnio, RentabilidadYTD, Yield, Fuente)
SELECT p.Fecha, p.Id, ROUND(p.Precio, 6),
       ROUND(p.Precio + CASE WHEN i.Categoria = 'RV' THEN 0 ELSE ISNULL(i.Cupon, 0) * (MONTH(p.Fecha) % 12) / 12.0 END, 6),
       ROUND(p.Precio, 6), ROUND(ini.Precio, 6), ROUND(p.Precio / ini.Precio - 1, 8),
       CASE WHEN i.Categoria = 'RV' THEN NULL ELSE ROUND(i.Cupon + (100 - p.Precio) / NULLIF(DATEDIFF(day, p.Fecha, i.FechaVencimiento) / 365.25, 0), 6) END,
       'SINTETICO'
FROM #Precio p
JOIN #Inst i ON i.Id = p.Id
JOIN #Precio ini ON ini.Id = p.Id AND ini.Fecha = CASE WHEN YEAR(p.Fecha) = 2026 THEN '2025-12-31' ELSE '2024-12-31' END
WHERE p.t > 0 AND i.Categoria IN ('SOB', 'CORP', 'INF', 'RV');

/* ---------- Posiciones vivas por fecha de foto ---------- */
CREATE TABLE #Pos (Id INT, t INT, Fecha DATE, PRIMARY KEY (Id, t));
INSERT #Pos
SELECT i.Id, f.t, f.Fecha
FROM #Inst i CROSS JOIN #Fechas f
WHERE i.FechaCompra <= f.Fecha
  AND (i.FechaVenta IS NULL OR i.FechaVenta > f.Fecha)
  AND (i.FechaVencimiento IS NULL OR i.FechaVencimiento > f.Fecha);

INSERT Agentes.FactPosicion (FechaPosicion, CarteraId, InstrumentoId, Nominal, Cantidad, Divisa, NominalEUR, EstadoPosicion)
SELECT p.Fecha, i.CarteraId, i.Id, i.Nominal,
       CASE WHEN i.Categoria = 'RV' THEN ROUND(i.Nominal / i.PrecioBase, 0) END,
       i.Divisa, ROUND(i.Nominal * fx.Fx, 2), 'Viva'
FROM #Pos p JOIN #Inst i ON i.Id = p.Id JOIN #Fx fx ON fx.Divisa = i.Divisa;

/* ---------- Valoración ---------- */
CREATE TABLE #Val (Id INT, t INT, Fecha DATE, CarteraId INT, Categoria VARCHAR(20), VM FLOAT, VMEUR FLOAT, VC FLOAT, VCEUR FLOAT, Precio FLOAT, TIR FLOAT, Anios FLOAT, PRIMARY KEY (Id, t));
INSERT #Val
SELECT p.Id, p.t, p.Fecha, i.CarteraId, i.Categoria,
       v.VM, v.VM * fx.Fx, v.VC, v.VC * fx.Fx, pr.Precio,
       CASE WHEN i.Categoria IN ('SOB', 'CORP', 'INF', 'PAG') THEN (ISNULL(i.Cupon, 0) + (100 - pr.Precio) / NULLIF(DATEDIFF(day, p.Fecha, i.FechaVencimiento) / 365.25, 0)) / 100 END,
       DATEDIFF(day, p.Fecha, i.FechaVencimiento) / 365.25
FROM #Pos p
JOIN #Inst i ON i.Id = p.Id
JOIN #Fx fx ON fx.Divisa = i.Divisa
LEFT JOIN #Precio pr ON pr.Id = p.Id AND pr.t = p.t
CROSS APPLY (SELECT
    CASE WHEN i.Categoria IN ('SOB', 'CORP', 'INF', 'PAG') THEN i.Nominal * pr.Precio / 100
         WHEN i.Categoria = 'RV' THEN ROUND(i.Nominal / i.PrecioBase, 0) * pr.Precio
         WHEN i.Categoria = 'FONDO' THEN i.Nominal * (0.85 + 0.6 * Agentes.fnAleatorio(@S, CONCAT('vf|', i.Id))) * (1 + 0.006 * p.t)
         ELSE i.Nominal * 0.04 * (Agentes.fnAleatorio(@S, CONCAT('vs|', i.Id, '|', p.t)) - 0.5) END AS VM,
    CASE WHEN i.Categoria IN ('SOB', 'CORP', 'INF', 'PAG') THEN i.Nominal * i.PrecioBase / 100
         WHEN i.Categoria = 'RV' THEN i.Nominal
         WHEN i.Categoria = 'FONDO' THEN i.Nominal * 0.9
         ELSE 0 END AS VC) v;

INSERT Agentes.FactValoracion (FechaValoracion, CarteraId, InstrumentoId, ValorMercado, ValorMercadoEUR, ValorContable, ValorContableEUR, PrecioLimpio, PrecioSucio, TIR, AccruedInterest)
SELECT v.Fecha, v.CarteraId, v.Id, ROUND(v.VM, 2), ROUND(v.VMEUR, 2), ROUND(v.VC, 2), ROUND(v.VCEUR, 2),
       ROUND(v.Precio, 6), ROUND(v.Precio + ISNULL(i.Cupon, 0) * (MONTH(v.Fecha) % 12) / 12.0, 6), ROUND(v.TIR, 6),
       CASE WHEN v.Categoria IN ('SOB', 'CORP', 'INF') THEN ROUND(i.Nominal * i.Cupon / 100 * (MONTH(v.Fecha) % 12) / 12.0, 2) END
FROM #Val v JOIN #Inst i ON i.Id = v.Id;

/* ---------- Riesgo (renta fija y derivados) ---------- */
CREATE TABLE #Rsk (Id INT, t INT, Fecha DATE, CarteraId INT, Dur FLOAT, ModDur FLOAT, DV01 FLOAT, PRIMARY KEY (Id, t));
INSERT #Rsk
SELECT v.Id, v.t, v.Fecha, v.CarteraId, d.Dur, d.Dur / (1 + ISNULL(v.TIR, 0)), -d.Dur / (1 + ISNULL(v.TIR, 0)) * v.VMEUR * 0.0001
FROM #Val v CROSS APPLY (SELECT CASE WHEN v.Anios < 1 THEN v.Anios ELSE v.Anios * 0.93 END AS Dur) d
WHERE v.Categoria IN ('SOB', 'CORP', 'INF', 'PAG');
INSERT #Rsk
SELECT s.Id, b.t, b.Fecha, 6, b.Dur, b.ModDur, -b.DV01 * (0.9 + 0.1 * Agentes.fnAleatorio(@S, CONCAT('hr|', s.Id)))
FROM #Inst s JOIN #Rsk b ON b.Id = s.CubreId JOIN #Pos p ON p.Id = s.Id AND p.t = b.t
WHERE s.Categoria = 'SWAP';

INSERT Agentes.FactRiesgo (FechaRiesgo, CarteraId, InstrumentoId, Duration, ModifiedDuration, DV01, PV01, Convexidad, SensibilidadTipos)
SELECT Fecha, CarteraId, Id, ROUND(Dur, 6), ROUND(ModDur, 6), ROUND(DV01, 4), ROUND(DV01, 4), ROUND(Dur * Dur / 100, 6), ROUND(DV01 * 100, 4)
FROM #Rsk;

/* ---------- Contabilidad ---------- */
INSERT Agentes.FactContabilidad (FechaContable, CarteraId, InstrumentoId, ClasificacionIFRS, CosteAmortizadoEUR, ValorLibroEUR,
    ResultadoRealizadoEUR, ResultadoNoRealizadoEUR, CuentaContable, DotacionEUR)
SELECT v.Fecha, v.CarteraId, v.Id, c.ClasificacionContable, ca.CA,
       CASE WHEN c.ClasificacionContable = 'HTC' THEN ca.CA ELSE ROUND(v.VMEUR, 2) END,
       ROUND(CASE WHEN v.Categoria IN ('SOB', 'CORP', 'INF') THEN i.Nominal * fx.Fx * i.Cupon / 1200
                  WHEN v.Categoria = 'RV' THEN i.Nominal * fx.Fx * 0.002 * (Agentes.fnAleatorio(@S, CONCAT('rr|', v.Id, '|', v.t)) - 0.3)
                  ELSE 0 END, 2),
       CASE WHEN c.ClasificacionContable = 'HTC' THEN 0 ELSE ROUND(v.VMEUR - v.VCEUR, 2) END,
       CONCAT(CASE c.ClasificacionContable WHEN 'HTC' THEN '4100' WHEN 'HTCS' THEN '4200' WHEN 'FVOCI' THEN '4300' ELSE '4400' END, '-', FORMAT(v.Id, '000')),
       CASE WHEN c.ClasificacionContable IN ('HTC', 'HTCS') AND i.Rating IN ('BB+', 'BB', 'BB-', 'B+', 'B')
            THEN ROUND(v.VMEUR * 0.0005 * Agentes.fnAleatorio(@S, CONCAT('dot|', v.Id, '|', v.t)), 2) ELSE 0 END
FROM #Val v
JOIN #Inst i ON i.Id = v.Id
JOIN #Fx fx ON fx.Divisa = i.Divisa
JOIN Agentes.DimCartera c ON c.CarteraId = v.CarteraId
CROSS APPLY (SELECT CASE WHEN c.ClasificacionContable IN ('HTC', 'HTCS') AND v.Categoria IN ('SOB', 'CORP', 'INF', 'PAG')
    THEN ROUND(v.VCEUR + (i.Nominal * fx.Fx - v.VCEUR) *
         CAST(DATEDIFF(day, i.FechaCompra, v.Fecha) AS FLOAT) / NULLIF(DATEDIFF(day, i.FechaCompra, i.FechaVencimiento), 0), 2) END AS CA) ca;

/* ---------- Coberturas ---------- */
INSERT Agentes.FactCobertura (FechaCobertura, InstrumentoCubiertoId, InstrumentoCoberturaId, TipoCobertura, HedgeRatio, ValorCoberturaEUR,
    ResultadoNetoContableEUR, Efectividad, EstadoCobertura)
SELECT p.Fecha, s.CubreId, s.Id, s.TipoCobertura,
       ROUND(0.95 + 0.10 * Agentes.fnAleatorio(@S, CONCAT('hr|', s.Id)), 6),
       ROUND(vs.VMEUR, 2),
       ROUND((vb.VMEUR - vb.VCEUR) * 0.08 + vs.VMEUR * 0.05 + 20000 * (Agentes.fnAleatorio(@S, CONCAT('rn|', s.Id, '|', p.t)) - 0.5), 2),
       ROUND(0.82 + 0.17 * Agentes.fnAleatorio(@S, CONCAT('ef|', s.Id, '|', p.t)), 6),
       CASE WHEN s.Id = 110 AND p.Fecha >= '2026-02-28' THEN 'Discontinuada' ELSE 'Activa' END
FROM #Inst s
JOIN #Pos p ON p.Id = s.Id
JOIN #Val vs ON vs.Id = s.Id AND vs.t = p.t
JOIN #Val vb ON vb.Id = s.CubreId AND vb.t = p.t
WHERE s.Categoria = 'SWAP';

/* ---------- Calendario de calls ---------- */
INSERT Agentes.FactCalendarioCall (InstrumentoId, FechaCall, PrecioCall, TipoCall)
SELECT i.Id, DATEADD(year, -k.k, i.FechaVencimiento), 100, CHOOSE(1 + i.Id % 3, 'Europea', 'Americana', 'Bermuda')
FROM #Inst i CROSS JOIN (VALUES (1), (2), (3)) k(k)
WHERE i.EsCallable = 1;

/* ---------- Flujos de caja ---------- */
-- Cupones anuales en el aniversario de la emisión (2025-2027)
INSERT Agentes.FactCashFlow (InstrumentoId, CarteraId, FechaFlujo, TipoFlujo, Importe, ImporteEUR, Divisa, EsRealizado)
SELECT i.Id, i.CarteraId, d.Fecha, 'CUPON', ROUND(i.Nominal * i.Cupon / 100, 2), ROUND(i.Nominal * i.Cupon / 100 * fx.Fx, 2), i.Divisa,
       CASE WHEN d.Fecha <= @Ref THEN 1 ELSE 0 END
FROM #Inst i
JOIN #Fx fx ON fx.Divisa = i.Divisa
CROSS JOIN (VALUES (2025), (2026), (2027)) y(y)
CROSS APPLY (SELECT DATEFROMPARTS(y.y, MONTH(i.FechaEmision), CASE WHEN DAY(i.FechaEmision) > 28 THEN 28 ELSE DAY(i.FechaEmision) END) AS Fecha) d
WHERE i.Categoria IN ('SOB', 'CORP', 'INF')
  AND d.Fecha >= '2025-01-01' AND d.Fecha <= i.FechaVencimiento
  AND i.FechaCompra <= d.Fecha AND (i.FechaVenta IS NULL OR i.FechaVenta > d.Fecha);
-- Amortizaciones al vencimiento (hasta 2027)
INSERT Agentes.FactCashFlow (InstrumentoId, CarteraId, FechaFlujo, TipoFlujo, Importe, ImporteEUR, Divisa, EsRealizado)
SELECT i.Id, i.CarteraId, i.FechaVencimiento, 'AMORTIZACION', i.Nominal, ROUND(i.Nominal * fx.Fx, 2), i.Divisa,
       CASE WHEN i.FechaVencimiento <= @Ref THEN 1 ELSE 0 END
FROM #Inst i JOIN #Fx fx ON fx.Divisa = i.Divisa
WHERE i.Categoria IN ('SOB', 'CORP', 'INF', 'PAG') AND i.FechaVencimiento <= '2027-12-31'
  AND i.FechaCompra <= i.FechaVencimiento AND i.FechaVenta IS NULL;
-- Dividendos semestrales cobrados (enero de 2025 a la fecha de referencia)
INSERT Agentes.FactCashFlow (InstrumentoId, CarteraId, FechaFlujo, TipoFlujo, Importe, ImporteEUR, Divisa, EsRealizado)
SELECT i.Id, i.CarteraId, d.Fecha, 'DIVIDENDO', ROUND(div.Imp, 2), ROUND(div.Imp * fx.Fx, 2), i.Divisa, 1
FROM #Inst i
JOIN #Fx fx ON fx.Divisa = i.Divisa
CROSS JOIN (VALUES (2025, 0), (2025, 6), (2026, 0), (2026, 6)) y(y, desp)
CROSS APPLY (SELECT DATEFROMPARTS(y.y, 1 + (i.Id % 5) + y.desp, 15) AS Fecha) d
CROSS APPLY (SELECT i.Nominal * (0.005 + 0.015 * Agentes.fnAleatorio(@S, CONCAT('div|', i.Id, '|', d.Fecha))) AS Imp) div
WHERE i.Categoria = 'RV' AND d.Fecha <= @Ref
  AND i.FechaCompra <= d.Fecha AND (i.FechaVenta IS NULL OR i.FechaVenta > d.Fecha);
-- Fondos: llamadas de capital, distribuciones y comisiones trimestrales
INSERT Agentes.FactCashFlow (InstrumentoId, CarteraId, FechaFlujo, TipoFlujo, Importe, ImporteEUR, Divisa, EsRealizado)
SELECT i.Id, i.CarteraId, f.Fecha, tf.Tipo, ROUND(i.Nominal * tf.Pct * Agentes.fnAleatorio(@S, CONCAT('ff|', i.Id, '|', f.t, '|', tf.Tipo)), 2),
       ROUND(i.Nominal * tf.Pct * Agentes.fnAleatorio(@S, CONCAT('ff|', i.Id, '|', f.t, '|', tf.Tipo)), 2), 'EUR', 1
FROM #Inst i
CROSS JOIN #Fechas f
CROSS JOIN (VALUES ('DISTRIBUCION', 0.04), ('LLAMADA_CAPITAL', 0.03), ('COMISION', 0.004)) tf(Tipo, Pct)
WHERE i.Categoria = 'FONDO' AND MONTH(f.Fecha) IN (3, 6, 9, 12)
  AND (tf.Tipo <> 'LLAMADA_CAPITAL' OR i.Vintage >= 2019);

/* ---------- Operaciones ---------- */
CREATE TABLE #Op (Fecha DATE, Id INT, CarteraId INT, Tipo VARCHAR(50), CV VARCHAR(20), Nominal FLOAT, Contraparte INT, Clave VARCHAR(50));
-- Altas: compras de cada posición
INSERT #Op SELECT FechaCompra, Id, CarteraId,
       CASE Categoria WHEN 'FONDO' THEN 'Suscripción' WHEN 'SWAP' THEN 'Alta Derivado' ELSE 'Contado' END, 'Compra', Nominal,
       CASE WHEN Categoria = 'FONDO' THEN NULL ELSE 1 + CAST(Agentes.fnAleatorio(@S, CONCAT('cpa|', Id)) * 6 AS INT) END, CONCAT('alta|', Id)
FROM #Inst;
-- Bajas: ventas de las posiciones cerradas
INSERT #Op SELECT FechaVenta, Id, CarteraId, 'Contado', 'Venta', Nominal, 1 + CAST(Agentes.fnAleatorio(@S, CONCAT('cpb|', Id)) * 6 AS INT), CONCAT('baja|', Id)
FROM #Inst WHERE FechaVenta IS NOT NULL;
-- Operativa adicional de renta fija y renta variable entre enero de 2025 y la fecha de referencia
INSERT #Op
SELECT DATEADD(day, CAST(Agentes.fnAleatorio(@S, CONCAT('od|', n.n)) * 484 AS INT), '2025-01-02'), i.Id, i.CarteraId, 'Contado',
       CASE WHEN Agentes.fnAleatorio(@S, CONCAT('ocv|', n.n)) < 0.55 THEN 'Compra' ELSE 'Venta' END,
       ROUND(i.Nominal * (0.05 + 0.2 * Agentes.fnAleatorio(@S, CONCAT('on|', n.n))), -3),
       1 + CAST(Agentes.fnAleatorio(@S, CONCAT('ocp|', n.n)) * 9 AS INT), CONCAT('op|', n.n)
FROM #N n
CROSS APPLY (SELECT TOP 1 * FROM #Inst x WHERE x.Categoria IN ('SOB', 'CORP', 'RV')
             ORDER BY ABS(x.Id - (1 + CAST(Agentes.fnAleatorio(@S, CONCAT('oi|', n.n)) * 109 AS INT)))) i
WHERE n.n <= 300;
-- Operaciones fijas para los casos del conjunto de evaluación
INSERT #Op VALUES
 ('2026-01-20', 33, 1, 'Contado', 'Compra', 1500000, 1, 'fija|1'), ('2026-02-12', 89, 4, 'Contado', 'Compra', 800000, 1, 'fija|2'),
 ('2026-03-30', 41, 2, 'Contado', 'Compra', 2000000, 2, 'fija|3'), ('2026-03-31', 47, 2, 'Contado', 'Venta', 500000, 5, 'fija|4'),
 ('2026-04-14', 30, 2, 'Contado', 'Compra', 1000000, 9, 'fija|5'), ('2026-04-15', 92, 4, 'Contado', 'Venta', 400000, 6, 'fija|6'),
 ('2026-04-29', 18, 2, 'Contado', 'Compra', 3000000, 3, 'fija|7'), ('2026-04-30', 100, 4, 'Contado', 'Compra', 600000, 1, 'fija|8'),
 ('2026-04-30', 31, 2, 'Contado', 'Venta', 1000000, 4, 'fija|9');

INSERT Agentes.FactOperacion (CodOperacionOrigen, FechaOperacion, FechaLiquidacion, CarteraId, InstrumentoId, ContraparteId,
    TipoOperacion, CompraVenta, Nominal, Precio, Importe, Divisa, EstadoOperacion)
SELECT CONCAT('OP', FORMAT(ROW_NUMBER() OVER (ORDER BY o.Fecha, o.Clave), '000000')), o.Fecha, liq.Fecha, i.CarteraId, o.Id, o.Contraparte,
       o.Tipo, o.CV, o.Nominal, ROUND(pr.Precio, 6),
       ROUND(CASE WHEN i.Categoria = 'RV' THEN o.Nominal ELSE o.Nominal * ISNULL(pr.Precio, 100) / 100 END, 2), i.Divisa,
       CASE WHEN liq.Fecha > @Ref THEN 'Pendiente'
            WHEN o.Clave LIKE 'op|%' AND Agentes.fnAleatorio(@S, CONCAT('canc|', o.Clave)) < 0.06 THEN 'Cancelada'
            ELSE 'Liquidada' END
FROM #Op o
JOIN #Inst i ON i.Id = o.Id
CROSS APPLY (SELECT DATEADD(day, CASE WHEN i.Divisa = 'EUR' THEN 2 ELSE 3 END, o.Fecha) AS Fecha) liq
OUTER APPLY (SELECT TOP 1 p.Precio FROM #Precio p WHERE p.Id = o.Id AND p.Fecha <= EOMONTH(o.Fecha) ORDER BY p.Fecha DESC) pr;

/* ---------- Fondos: métricas trimestrales y comisiones ---------- */
CREATE TABLE #Cal (Fecha DATE PRIMARY KEY);
INSERT #Cal SELECT EOMONTH(DATEADD(month, 3 * n - 1, '2011-01-01')) FROM #N WHERE n <= 61;   -- 31-03-2011 ... 31-03-2026

CREATE TABLE #Q (FondoAlternativoId INT PRIMARY KEY, Q FLOAT, MultMOIC FLOAT);
INSERT #Q
SELECT f.FondoAlternativoId,
       CASE f.NomFondo WHEN 'Altair Buyout Fund II' THEN 1.40 WHEN 'Fomalhaut Growth Fund III' THEN 1.25 ELSE 0.3 + 0.9 * Agentes.fnAleatorio(@S, CONCAT('q|', f.FondoAlternativoId)) END,
       CASE f.NomFondo WHEN 'Altair Buyout Fund II' THEN 1.08 WHEN 'Fomalhaut Growth Fund III' THEN 1.35 ELSE 1.08 + 0.12 * Agentes.fnAleatorio(@S, CONCAT('mm|', f.FondoAlternativoId)) END
FROM Agentes.DimFondoAlternativo f;

INSERT Agentes.FactMetricasFondoAlternativo (Fecha, FondoAlternativoId, TVPI, DPI, RVPI, MOIC, IRR)
SELECT c.Fecha, f.FondoAlternativoId, ROUND(m.TVPI, 6), ROUND(m.DPI, 6), ROUND(m.TVPI - m.DPI, 6), ROUND(m.TVPI * q.MultMOIC, 6),
       ROUND(0.12 * q.Q * (1 - EXP(-a.Edad / 3)) - 0.02, 6)
FROM Agentes.DimFondoAlternativo f
JOIN #Q q ON q.FondoAlternativoId = f.FondoAlternativoId
JOIN #Cal c ON c.Fecha > DATEFROMPARTS(f.Vintage, 6, 30)
CROSS APPLY (SELECT DATEDIFF(day, DATEFROMPARTS(f.Vintage, 6, 30), c.Fecha) / 365.25 AS Edad) a
CROSS APPLY (SELECT 0.92 + q.Q * (1 - EXP(-a.Edad / 4)) + 0.03 * (Agentes.fnAleatorio(@S, CONCAT('tv|', f.FondoAlternativoId, '|', c.Fecha)) - 0.5) AS TVPI) t
CROSS APPLY (SELECT t.TVPI, t.TVPI * CASE WHEN a.Edad <= 3 THEN 0 WHEN a.Edad >= 11 THEN 1 ELSE (a.Edad - 3) / 8 END AS DPI) m;

INSERT Agentes.FactComisionGestion (Fecha, InstrumentoId, GestoraId, ComisionGestionPct, ComisionGestionEUR)
SELECT DATEFROMPARTS(y.n, 12, 31), f.InstrumentoId, f.GestoraId, pc.Pct, ROUND(pc.Pct / 100 * i.Nominal, 2)
FROM Agentes.DimFondoAlternativo f
JOIN #Inst i ON i.Id = f.InstrumentoId
JOIN (SELECT n + 2000 AS n FROM #N WHERE n <= 30) y ON y.n BETWEEN CASE WHEN f.Vintage > 2015 THEN f.Vintage ELSE 2015 END AND 2025
CROSS APPLY (SELECT ROUND(CASE f.GestoraId WHEN 1 THEN 2.0 WHEN 2 THEN 1.6 WHEN 3 THEN 1.5 WHEN 4 THEN 1.2 WHEN 5 THEN 1.0 WHEN 6 THEN 1.8 ELSE 1.4 END
                   + 0.2 * (Agentes.fnAleatorio(@S, CONCAT('cg|', f.InstrumentoId, '|', y.n)) - 0.5), 4) AS Pct) pc;

/* ---------- Inflación anual (valores aproximados; sustituir por la serie oficial) ---------- */
INSERT Agentes.FactInflacionAnual (Anio, Pais, Divisa, InflacionPct, Fuente)
SELECT v.Anio, p.Pais, p.Divisa, CHOOSE(p.k, v.ES, v.EA, v.US), 'Aproximado: sustituir por la serie oficial'
FROM (VALUES
 (2010, 1.8, 1.6, 1.6), (2011, 3.2, 2.7, 3.2), (2012, 2.4, 2.5, 2.1), (2013, 1.4, 1.4, 1.5), (2014, -0.2, 0.4, 1.6),
 (2015, -0.5, 0.2, 0.1), (2016, -0.2, 0.2, 1.3), (2017, 2.0, 1.5, 2.1), (2018, 1.7, 1.8, 2.4), (2019, 0.7, 1.2, 1.8),
 (2020, -0.3, 0.3, 1.2), (2021, 3.1, 2.6, 4.7), (2022, 8.4, 8.4, 8.0), (2023, 3.5, 5.4, 4.1), (2024, 2.8, 2.4, 2.9),
 (2025, 2.7, 2.1, 2.7)) v(Anio, ES, EA, US)
CROSS JOIN (VALUES (1, 'España', 'EUR'), (2, 'Zona Euro', 'EUR'), (3, 'Estados Unidos', 'USD')) p(k, Pais, Divisa);

/* ---------- Resumen ---------- */
SELECT t.name AS Tabla, SUM(p.rows) AS Filas
FROM sys.tables t JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
WHERE t.schema_id = SCHEMA_ID('Agentes')
GROUP BY t.name ORDER BY t.name;
GO
