/* ============================================================================
   TreasuryMind AI - Modelo de datos del núcleo experimental (solo DDL)
   Motor: SQL Server 2016 o superior. Esquema: Agentes

   Modelo diseñado para el TFM e inspirado en la estructura habitual de los
   sistemas de Tesorería y Mercados. No procede de ninguna entidad concreta y
   se rellenará exclusivamente con datos sintéticos o públicos.

   Núcleo experimental: 21 tablas
     Dimensiones (8): DimCartera, DimModeloNegocio, DimEmisor, DimInstrumento,
                      DimInstrumentoMercado, BridgeInstrumentoMercado,
                      DimContraparte, DimGestora
     Hechos de cartera (8): FactPosicion, FactValoracion, FactContabilidad,
                      FactRiesgo, FactCobertura, FactOperacion, FactCashFlow,
                      FactCalendarioCall
     Mercado (2): FactPrecioMercado, FactInflacionAnual
     Fondos alternativos (3): DimFondoAlternativo, FactComisionGestion,
                      FactMetricasFondoAlternativo

   Cambios respecto al modelo completo (1_Tablas_ModeloCompleto_DDL.txt):
     - Excluidas: tablas _Unificado, FactCurvaInflacion, FactCurvaTipos,
       FactTipoCambio, FactRating y LimiteRiesgo.
     - DimInstrumento: nueva FK EmisorId; eliminadas GrupoReporte/GrupoCapital.
     - Nombres generalizados: CodOperacionMurex -> CodOperacionOrigen,
       CodInstrumentoMurex -> CodInstrumentoOrigen, TickerBloomberg ->
       TickerMercado, SectorBloomberg -> SectorMercado.
     - Dividendos modelados en FactCashFlow (TipoFlujo = 'DIVIDENDO').
     - Restricciones UNIQUE en las fotos diarias y CHECK con los catálogos
       cerrados de valores, necesarias para generar datos reproducibles.
============================================================================ */

SET NOCOUNT ON;
GO

/* 1. BORRADO - orden inverso de dependencias */
DROP TABLE IF EXISTS Agentes.FactMetricasFondoAlternativo;
DROP TABLE IF EXISTS Agentes.FactComisionGestion;
DROP TABLE IF EXISTS Agentes.DimFondoAlternativo;
DROP TABLE IF EXISTS Agentes.FactCalendarioCall;
DROP TABLE IF EXISTS Agentes.FactCashFlow;
DROP TABLE IF EXISTS Agentes.FactCobertura;
DROP TABLE IF EXISTS Agentes.FactContabilidad;
DROP TABLE IF EXISTS Agentes.FactRiesgo;
DROP TABLE IF EXISTS Agentes.FactValoracion;
DROP TABLE IF EXISTS Agentes.FactOperacion;
DROP TABLE IF EXISTS Agentes.FactPosicion;
DROP TABLE IF EXISTS Agentes.BridgeInstrumentoMercado;
DROP TABLE IF EXISTS Agentes.FactPrecioMercado;
DROP TABLE IF EXISTS Agentes.FactInflacionAnual;
DROP TABLE IF EXISTS Agentes.DimInstrumentoMercado;
DROP TABLE IF EXISTS Agentes.DimInstrumento;
DROP TABLE IF EXISTS Agentes.DimModeloNegocio;
DROP TABLE IF EXISTS Agentes.DimContraparte;
DROP TABLE IF EXISTS Agentes.DimGestora;
DROP TABLE IF EXISTS Agentes.DimCartera;
DROP TABLE IF EXISTS Agentes.DimEmisor;
GO

IF SCHEMA_ID('Agentes') IS NULL EXEC('CREATE SCHEMA Agentes');
GO

/* 2. DIMENSIONES */

CREATE TABLE Agentes.DimEmisor (
    EmisorId    INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodEmisor   VARCHAR(100) NULL,
    NomEmisor   VARCHAR(300) NOT NULL,
    Pais        VARCHAR(100) NULL,       -- país de domicilio, en español ('España', 'Italia', 'Francia'...)
    Sector      VARCHAR(100) NULL,
    Industria   VARCHAR(100) NULL,
    TipoEmisor  VARCHAR(100) NULL,
    CONSTRAINT CK_DimEmisor_Tipo CHECK (TipoEmisor IN ('Soberano','Supranacional','Agencia','Financiero','Corporativo')),
    CONSTRAINT CK_DimEmisor_Sector CHECK (Sector IN ('Gobierno','Financiero','Utilities','Energía','Industrial','Consumo','Salud','Tecnología','Telecomunicaciones','Inmobiliario'))
);
GO

CREATE TABLE Agentes.DimCartera (
    CarteraId              INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodCartera             VARCHAR(50) NOT NULL UNIQUE,
    NomCartera             VARCHAR(200) NULL,
    TipoCartera            VARCHAR(50) NULL,
    ClasificacionContable  VARCHAR(50) NULL,
    CentroGestor           VARCHAR(100) NULL,
    Activa                 BIT NOT NULL DEFAULT 1,
    CONSTRAINT CK_DimCartera_Tipo CHECK (TipoCartera IN ('Renta Fija','Capital','Derivados','Alternativos')),
    CONSTRAINT CK_DimCartera_Clasif CHECK (ClasificacionContable IN ('HTC','HTCS','FVOCI','FVTPL'))
);
GO

CREATE TABLE Agentes.DimModeloNegocio (
    ModeloNegocioId   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodModeloNegocio  VARCHAR(100) NOT NULL,
    NomModeloNegocio  VARCHAR(300) NOT NULL,
    TipoCartera       VARCHAR(50) NULL,
    OrdenReporte      INT NOT NULL DEFAULT 0,
    CarteraId         INT NULL,
    CONSTRAINT UQ_DimModeloNegocio_Cod UNIQUE (CodModeloNegocio),
    CONSTRAINT FK_DimModeloNegocio_DimCartera FOREIGN KEY (CarteraId) REFERENCES Agentes.DimCartera(CarteraId)
);
GO

CREATE TABLE Agentes.DimInstrumento (
    InstrumentoId                    INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodInstrumento                   VARCHAR(100) NOT NULL UNIQUE,
    ISIN                             VARCHAR(20) NULL,
    NomInstrumento                   VARCHAR(300) NULL,
    TipoActivo                       VARCHAR(100) NULL,
    TipoProducto                     VARCHAR(100) NULL,
    Divisa                           CHAR(3) NULL,
    FechaEmision                     DATE NULL,
    FechaVencimiento                 DATE NULL,
    EsCallable                       BIT NOT NULL DEFAULT 0,
    EsPuttable                       BIT NOT NULL DEFAULT 0,
    EsInflacion                      BIT NOT NULL DEFAULT 0,
    EsDerivado                       BIT NOT NULL DEFAULT 0,
    EmisorId                         INT NULL,     -- nuevo: emisor del instrumento (NULL en derivados y fondos)
    ModeloNegocioId                  INT NULL,
    TipoInstrumentoCapital           VARCHAR(100) NULL,
    EsFondoCosteCero                 BIT NOT NULL DEFAULT 0,
    EsPosicionSobrevenida            BIT NOT NULL DEFAULT 0,
    CumpleTestInstrumentoPatrimonio  BIT NULL,
    VerticalAlternativos             VARCHAR(100) NULL,
    Vintage                          INT NULL,
    CONSTRAINT FK_DimInstrumento_Emisor FOREIGN KEY (EmisorId) REFERENCES Agentes.DimEmisor(EmisorId),
    CONSTRAINT FK_DimInstrumento_ModeloNegocio FOREIGN KEY (ModeloNegocioId) REFERENCES Agentes.DimModeloNegocio(ModeloNegocioId),
    CONSTRAINT CK_DimInstrumento_TipoActivo CHECK (TipoActivo IN ('Renta Fija','Renta Variable','Derivado','Fondo Alternativo')),
    CONSTRAINT CK_DimInstrumento_TipoProducto CHECK (TipoProducto IN ('Bono Soberano','Bono Corporativo','Bono Ligado a Inflación','Pagaré','Acción','IRS','Asset Swap','Fondo Private Equity','Fondo Infraestructuras','Fondo Direct Lending')),
    CONSTRAINT CK_DimInstrumento_Vertical CHECK (VerticalAlternativos IN ('Private Equity','Infraestructuras','Direct Lending'))
);
GO

CREATE TABLE Agentes.DimInstrumentoMercado (
    InstrumentoMercadoId   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    ISIN                   VARCHAR(20) NULL,
    TickerMercado          VARCHAR(100) NULL,
    CodInstrumentoMercado  VARCHAR(100) NULL,
    NomInstrumento         VARCHAR(300) NULL,
    TipoActivo             VARCHAR(100) NULL,
    Divisa                 CHAR(3) NULL,
    EmisorId               INT NULL,
    Rating                 VARCHAR(20) NULL,     -- escala tipo S&P: AAA ... D
    PaisRiesgo             VARCHAR(100) NULL,    -- país de riesgo (puede diferir de DimEmisor.Pais)
    SectorMercado          VARCHAR(100) NULL,
    CONSTRAINT FK_DimInstrumentoMercado_Emisor FOREIGN KEY (EmisorId) REFERENCES Agentes.DimEmisor(EmisorId),
    CONSTRAINT CK_DimInstrumentoMercado_Rating CHECK (Rating IN ('AAA','AA+','AA','AA-','A+','A','A-','BBB+','BBB','BBB-','BB+','BB','BB-','B+','B','B-','CCC','D'))
);
GO

CREATE TABLE Agentes.BridgeInstrumentoMercado (
    BridgeInstrumentoMercadoId  BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    InstrumentoId               INT NOT NULL,
    InstrumentoMercadoId        INT NOT NULL,
    ISIN                        VARCHAR(20) NULL,
    TickerMercado               VARCHAR(100) NULL,
    CodInstrumentoOrigen        VARCHAR(100) NULL,
    CodInstrumentoMercado       VARCHAR(100) NULL,
    TipoMatch                   VARCHAR(50) NOT NULL,
    PrioridadMatch              INT NOT NULL DEFAULT 1,
    EsMatchPrincipal            BIT NOT NULL DEFAULT 1,
    FechaInicioVigencia         DATE NULL,
    FechaFinVigencia            DATE NULL,
    EstadoMatch                 VARCHAR(50) NOT NULL DEFAULT 'ACTIVO',
    Observaciones               VARCHAR(1000) NULL,
    CONSTRAINT FK_Bridge_Instrumento        FOREIGN KEY (InstrumentoId)        REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_Bridge_InstrumentoMercado FOREIGN KEY (InstrumentoMercadoId) REFERENCES Agentes.DimInstrumentoMercado(InstrumentoMercadoId),
    CONSTRAINT CK_Bridge_TipoMatch   CHECK (TipoMatch   IN ('ISIN','TICKER','CODIGO_INTERNO','ISIN_TICKER','MANUAL','ALGORITMICO')),
    CONSTRAINT CK_Bridge_EstadoMatch CHECK (EstadoMatch IN ('ACTIVO','INACTIVO','PENDIENTE_REVISION','RECHAZADO'))
);
GO

CREATE UNIQUE INDEX UX_Bridge_Principal
    ON Agentes.BridgeInstrumentoMercado (InstrumentoId)
    WHERE EsMatchPrincipal = 1 AND EstadoMatch = 'ACTIVO';
GO

CREATE TABLE Agentes.DimContraparte (
    ContraparteId    INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodContraparte   VARCHAR(100) NOT NULL UNIQUE,
    NomContraparte   VARCHAR(300) NULL,
    TipoContraparte  VARCHAR(100) NULL,
    Pais             VARCHAR(100) NULL,
    RatingInterno    VARCHAR(20) NULL,
    CONSTRAINT CK_DimContraparte_Tipo CHECK (TipoContraparte IN ('Banco','Broker','Cámara de Compensación','Gestora'))
);
GO

CREATE TABLE Agentes.DimGestora (
    GestoraId   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    NomGestora  VARCHAR(200) NOT NULL UNIQUE,
    Pais        VARCHAR(100) NULL
);
GO

/* 3. DATOS DE MERCADO */

CREATE TABLE Agentes.FactPrecioMercado (
    PrecioMercadoId       BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaPrecio           DATE NOT NULL,
    InstrumentoMercadoId  INT NOT NULL,
    PrecioLimpio          DECIMAL(28,10) NULL,
    PrecioSucio           DECIMAL(28,10) NULL,
    PrecioCierre          DECIMAL(28,10) NULL,
    PrecioInicioAnio      DECIMAL(28,10) NULL,
    RentabilidadYTD       DECIMAL(18,8) NULL,    -- en tanto por uno (0,05 = 5 %)
    Yield                 DECIMAL(18,8) NULL,
    Fuente                VARCHAR(50) NOT NULL DEFAULT 'SINTETICO',
    CONSTRAINT FK_FactPrecioMercado_Instrumento FOREIGN KEY (InstrumentoMercadoId) REFERENCES Agentes.DimInstrumentoMercado(InstrumentoMercadoId),
    CONSTRAINT UQ_FactPrecioMercado UNIQUE (FechaPrecio, InstrumentoMercadoId)
);
GO

CREATE TABLE Agentes.FactInflacionAnual (
    InflacionAnualId  BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Anio              INT NOT NULL,
    Pais              VARCHAR(100) NULL,      -- 'España', 'Zona Euro', 'Estados Unidos'
    Divisa            CHAR(3) NULL,
    InflacionPct      DECIMAL(18,8) NOT NULL, -- en puntos porcentuales (3,1 = 3,1 %)
    Fuente            VARCHAR(100) NULL,      -- fuente pública de la serie
    CONSTRAINT UQ_FactInflacionAnual UNIQUE (Anio, Pais)
);
GO

/* 4. HECHOS DE CARTERA (fotos a fin de mes y a la fecha de referencia) */

CREATE TABLE Agentes.FactPosicion (
    PosicionId      BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaPosicion   DATE NOT NULL,
    CarteraId       INT NOT NULL,
    InstrumentoId   INT NOT NULL,
    Nominal         DECIMAL(28,6) NULL,
    Cantidad        DECIMAL(28,6) NULL,
    Divisa          CHAR(3) NULL,
    NominalEUR      DECIMAL(28,6) NULL,
    EstadoPosicion  VARCHAR(50) NULL,
    FechaCarga      DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT FK_FactPosicion_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT FK_FactPosicion_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactPosicion UNIQUE (FechaPosicion, CarteraId, InstrumentoId),
    CONSTRAINT CK_FactPosicion_Estado CHECK (EstadoPosicion IN ('Viva','Vencida'))
);
GO

CREATE TABLE Agentes.FactValoracion (
    ValoracionId      BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaValoracion   DATE NOT NULL,
    CarteraId         INT NOT NULL,
    InstrumentoId     INT NOT NULL,
    ValorMercado      DECIMAL(28,6) NULL,
    ValorMercadoEUR   DECIMAL(28,6) NULL,
    ValorContable     DECIMAL(28,6) NULL,
    ValorContableEUR  DECIMAL(28,6) NULL,
    PlusMinusEUR      AS (ValorMercadoEUR - ValorContableEUR),
    PrecioLimpio      DECIMAL(28,10) NULL,
    PrecioSucio       DECIMAL(28,10) NULL,
    TIR               DECIMAL(18,8) NULL,
    AccruedInterest   DECIMAL(28,6) NULL,
    CONSTRAINT FK_FactValoracion_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT FK_FactValoracion_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactValoracion UNIQUE (FechaValoracion, CarteraId, InstrumentoId)
);
GO

CREATE TABLE Agentes.FactContabilidad (
    ContabilidadId             BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaContable              DATE NOT NULL,
    CarteraId                  INT NOT NULL,
    InstrumentoId              INT NOT NULL,
    ClasificacionIFRS          VARCHAR(50) NULL,
    CosteAmortizadoEUR         DECIMAL(28,6) NULL,
    ValorLibroEUR              DECIMAL(28,6) NULL,
    ResultadoRealizadoEUR      DECIMAL(28,6) NULL,   -- resultado del mes (no acumulado)
    ResultadoNoRealizadoEUR    DECIMAL(28,6) NULL,
    CuentaContable             VARCHAR(100) NULL,
    DotacionEUR                DECIMAL(28,6) NULL,   -- dotación por deterioro del mes
    CosteAmortizadoCapitalEUR  DECIMAL(28,6) NULL,
    FondoValorCosteCeroEUR     DECIMAL(28,6) NULL,
    CONSTRAINT FK_FactContabilidad_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT FK_FactContabilidad_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactContabilidad UNIQUE (FechaContable, CarteraId, InstrumentoId),
    CONSTRAINT CK_FactContabilidad_IFRS CHECK (ClasificacionIFRS IN ('HTC','HTCS','FVOCI','FVTPL'))
);
GO

CREATE TABLE Agentes.FactRiesgo (
    RiesgoId           BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaRiesgo        DATE NOT NULL,
    CarteraId          INT NOT NULL,
    InstrumentoId      INT NOT NULL,
    Duration           DECIMAL(18,8) NULL,
    ModifiedDuration   DECIMAL(18,8) NULL,
    DV01               DECIMAL(28,8) NULL,   -- variación del valor en EUR ante +1 pb (negativa en posiciones largas)
    PV01               DECIMAL(28,8) NULL,
    Convexidad         DECIMAL(18,8) NULL,
    SensibilidadTipos  DECIMAL(28,8) NULL,
    CONSTRAINT FK_FactRiesgo_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT FK_FactRiesgo_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactRiesgo UNIQUE (FechaRiesgo, CarteraId, InstrumentoId)
);
GO

CREATE TABLE Agentes.FactCobertura (
    CoberturaId               BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    FechaCobertura            DATE NOT NULL,
    InstrumentoCubiertoId     INT NOT NULL,
    InstrumentoCoberturaId    INT NOT NULL,
    TipoCobertura             VARCHAR(100) NULL,   -- CF = flujos de efectivo; VR = valor razonable
    HedgeRatio                DECIMAL(18,8) NULL,
    ValorCoberturaEUR         DECIMAL(28,6) NULL,
    ResultadoNetoContableEUR  DECIMAL(28,6) NULL,   -- resultado conjunto elemento cubierto + cobertura
    Efectividad               DECIMAL(18,8) NULL,   -- en tanto por uno
    EstadoCobertura           VARCHAR(50) NULL,
    CONSTRAINT FK_FactCobertura_Cubierto  FOREIGN KEY (InstrumentoCubiertoId)  REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_FactCobertura_Cobertura FOREIGN KEY (InstrumentoCoberturaId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactCobertura UNIQUE (FechaCobertura, InstrumentoCubiertoId, InstrumentoCoberturaId),
    CONSTRAINT CK_FactCobertura_Tipo CHECK (TipoCobertura IN ('CF','VR')),
    CONSTRAINT CK_FactCobertura_Estado CHECK (EstadoCobertura IN ('Activa','Discontinuada'))
);
GO

CREATE TABLE Agentes.FactOperacion (
    OperacionId         BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CodOperacionOrigen  VARCHAR(100) NOT NULL,
    FechaOperacion      DATE NOT NULL,          -- fecha de contratación
    FechaLiquidacion    DATE NULL,              -- fecha valor
    CarteraId           INT NOT NULL,
    InstrumentoId       INT NOT NULL,
    ContraparteId       INT NULL,
    TipoOperacion       VARCHAR(50) NULL,
    CompraVenta         VARCHAR(20) NULL,
    Nominal             DECIMAL(28,6) NULL,
    Precio              DECIMAL(28,10) NULL,
    Importe             DECIMAL(28,6) NULL,     -- en la divisa de la operación
    Divisa              CHAR(3) NULL,
    EstadoOperacion     VARCHAR(50) NULL,
    CONSTRAINT FK_FactOperacion_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT FK_FactOperacion_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_FactOperacion_Contraparte FOREIGN KEY (ContraparteId) REFERENCES Agentes.DimContraparte(ContraparteId),
    CONSTRAINT UQ_FactOperacion_Cod UNIQUE (CodOperacionOrigen),
    CONSTRAINT CK_FactOperacion_Tipo CHECK (TipoOperacion IN ('Contado','Suscripción','Reembolso','Vencimiento','Amortización Anticipada','Alta Derivado','Cancelación Derivado')),
    CONSTRAINT CK_FactOperacion_CV CHECK (CompraVenta IN ('Compra','Venta')),
    CONSTRAINT CK_FactOperacion_Estado CHECK (EstadoOperacion IN ('Liquidada','Pendiente','Cancelada'))
);
GO

CREATE TABLE Agentes.FactCashFlow (
    CashFlowId     BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    InstrumentoId  INT NOT NULL,
    CarteraId      INT NULL,
    FechaFlujo     DATE NOT NULL,
    TipoFlujo      VARCHAR(50) NULL,
    Importe        DECIMAL(28,6) NULL,
    ImporteEUR     DECIMAL(28,6) NULL,
    Divisa         CHAR(3) NULL,
    EsRealizado    BIT NOT NULL DEFAULT 0,      -- 1 = cobrado/pagado; 0 = previsto
    CONSTRAINT FK_FactCashFlow_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_FactCashFlow_Cartera     FOREIGN KEY (CarteraId)     REFERENCES Agentes.DimCartera(CarteraId),
    CONSTRAINT CK_FactCashFlow_Tipo CHECK (TipoFlujo IN ('CUPON','AMORTIZACION','DIVIDENDO','COMISION','DISTRIBUCION','LLAMADA_CAPITAL'))
);
GO

CREATE TABLE Agentes.FactCalendarioCall (
    CalendarioCallId  BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    InstrumentoId     INT NOT NULL,
    FechaCall         DATE NOT NULL,
    PrecioCall        DECIMAL(28,10) NULL,
    TipoCall          VARCHAR(50) NULL,
    CONSTRAINT FK_FactCalendarioCall_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT UQ_FactCalendarioCall UNIQUE (InstrumentoId, FechaCall),
    CONSTRAINT CK_FactCalendarioCall_Tipo CHECK (TipoCall IN ('Europea','Americana','Bermuda'))
);
GO

/* 5. FONDOS ALTERNATIVOS */

CREATE TABLE Agentes.DimFondoAlternativo (
    FondoAlternativoId  INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    InstrumentoId       INT NOT NULL,
    NomFondo            VARCHAR(300) NOT NULL,
    GestoraId           INT NULL,
    Vertical            VARCHAR(100) NULL,
    Vintage             INT NULL,                -- añada (año de lanzamiento)
    CONSTRAINT FK_FondoAlt_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_FondoAlt_Gestora     FOREIGN KEY (GestoraId)     REFERENCES Agentes.DimGestora(GestoraId),
    CONSTRAINT CK_FondoAlt_Vertical CHECK (Vertical IN ('Private Equity','Infraestructuras','Direct Lending'))
);
GO

CREATE TABLE Agentes.FactComisionGestion (
    ComisionGestionId   BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Fecha               DATE NOT NULL,
    InstrumentoId       INT NOT NULL,
    GestoraId           INT NOT NULL,
    ComisionGestionPct  DECIMAL(18,8) NOT NULL,  -- en puntos porcentuales anuales (2 = 2 %)
    ComisionGestionEUR  DECIMAL(28,6) NULL,
    CONSTRAINT FK_Comision_Instrumento FOREIGN KEY (InstrumentoId) REFERENCES Agentes.DimInstrumento(InstrumentoId),
    CONSTRAINT FK_Comision_Gestora     FOREIGN KEY (GestoraId)     REFERENCES Agentes.DimGestora(GestoraId),
    CONSTRAINT UQ_FactComisionGestion UNIQUE (Fecha, InstrumentoId)
);
GO

CREATE TABLE Agentes.FactMetricasFondoAlternativo (
    MetricaFondoId      BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Fecha               DATE NOT NULL,          -- cierres trimestrales
    FondoAlternativoId  INT NOT NULL,
    TVPI                DECIMAL(18,8) NULL,
    DPI                 DECIMAL(18,8) NULL,
    RVPI                DECIMAL(18,8) NULL,
    MOIC                DECIMAL(18,8) NULL,
    IRR                 DECIMAL(18,8) NULL,     -- en tanto por uno
    CONSTRAINT FK_MetricasFondo_Fondo FOREIGN KEY (FondoAlternativoId) REFERENCES Agentes.DimFondoAlternativo(FondoAlternativoId),
    CONSTRAINT UQ_FactMetricasFondo UNIQUE (Fecha, FondoAlternativoId)
);
GO

/* 6. ÍNDICES */
CREATE INDEX IX_FactPosicion_FechaCartera     ON Agentes.FactPosicion     (FechaPosicion, CarteraId);
CREATE INDEX IX_FactValoracion_FechaCartera   ON Agentes.FactValoracion   (FechaValoracion, CarteraId);
CREATE INDEX IX_FactContabilidad_FechaCartera ON Agentes.FactContabilidad (FechaContable, CarteraId);
CREATE INDEX IX_FactRiesgo_FechaCartera       ON Agentes.FactRiesgo       (FechaRiesgo, CarteraId);
CREATE INDEX IX_FactCashFlow_Fecha            ON Agentes.FactCashFlow     (FechaFlujo, TipoFlujo);
CREATE INDEX IX_Bridge_ISIN                   ON Agentes.BridgeInstrumentoMercado (ISIN);
GO
