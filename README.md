# TreasuryMind AI

Código del Trabajo Fin de Máster «Agente de IA generativa basado en Text-to-SQL para Tesorería y Mercados: Análisis del efecto Rashomon» (Máster Universitario en Inteligencia Artificial, UNIR).

Autor: Rogger Arichuna Herrera Canonico.

## Contenido

| Carpeta | Contenido |
|---|---|
| `sql/` | Modelo de datos del núcleo experimental (21 tablas) y generador reproducible de datos sintéticos (semilla 20260430) |
| `data/` | Conjunto de evaluación: 120 preguntas con su SQL de referencia |
| `prompts/` | Prompts de sistema versionados |
| `config/` | Configuración de cada experimento |
| `src/treasurymind/` | Acceso de solo lectura a la base de datos, lectura del conjunto de evaluación, cliente del modelo de lenguaje, configuración de referencia y métrica de precisión de ejecución |
| `scripts/` | Scripts de ejecución |
| `tests/` | Pruebas unitarias |
| `resultados/` | Una carpeta por ejecución: configuración, prompt, resultados por llamada y resumen |

Todos los datos son sintéticos o públicos. Las entidades del modelo son ficticias.

## Requisitos

- Python 3.12.
- SQL Server 2016 o posterior (probado con SQL Server 2025 Express) y ODBC Driver 18 for SQL Server.
- Una clave de la API de cada proveedor que se vaya a usar: Anthropic (`ANTHROPIC_API_KEY`), OpenAI (`OPENAI_API_KEY`) o Google (`GEMINI_API_KEY`, proveedor `google`). El proveedor se indica con `"proveedor"` en la configuración (por defecto, `anthropic`).

## Puesta en marcha

1. Crear la base de datos `TreasuryMindTFM` y ejecutar, en este orden, `sql/2_Modelo_Nucleo_DDL.sql` y `sql/3_Generar_Datos_Sinteticos.sql`.
2. Crear el entorno e instalar las dependencias:
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
3. Copiar `.env.example` como `.env` y escribir la clave de la API.
4. Ejecutar las pruebas: `.venv\Scripts\python -m pytest`.

## Piloto de la configuración de referencia

La configuración de referencia genera la consulta SQL en un único paso, sin ciclo de razonamiento y acción, y se evalúa con la precisión de ejecución. El piloto descrito en la memoria (apartado 5.6) se ejecutó sobre las 120 preguntas del conjunto de evaluación con tres repeticiones (`config/piloto_120.json`). La configuración `config/piloto.json`, que se usa por defecto, se limita a las 30 preguntas *single-hop* específicas y sirvió para la primera comprobación del entorno.

```
.venv\Scripts\python scripts/ejecutar_piloto.py --solo-referencias                  # comprueba el entorno sin llamar al modelo
.venv\Scripts\python scripts/ejecutar_piloto.py --limite 2 --repeticiones 1         # prueba corta
.venv\Scripts\python scripts/ejecutar_piloto.py --config config/piloto_120.json     # piloto de la memoria (120 preguntas × 3)
```

Las consultas generadas se validan antes de ejecutarse (solo se admite una sentencia `SELECT` o `WITH`) y se ejecutan dentro de una transacción que siempre se deshace.

## Agente con ciclo de razonamiento y acción (ReAct)

El agente (`src/treasurymind/agente.py`) dispone de dos herramientas de solo lectura (`src/treasurymind/herramientas.py`): `consultar_esquema`, que devuelve la definición de las tablas indicadas, y `ejecutar_sql`, que ejecuta una consulta y devuelve las primeras filas o el error, de modo que el agente puede corregirla. El número de pasos está limitado (`max_pasos` en la configuración) y cada ejecución guarda su traza en `trazas.jsonl`.

```
.venv\Scripts\python scripts/ejecutar_piloto.py --config config/agente_haiku_120.json --limite 3 --repeticiones 1   # prueba corta
.venv\Scripts\python scripts/ejecutar_piloto.py --config config/agente_haiku_120.json                               # 120 preguntas × 3
```

## Interfaz web

La interfaz de consulta se construye solo con la biblioteca estándar de Python y únicamente acepta conexiones desde la propia máquina:

```
.venv\Scripts\python scripts/interfaz.py      # abrir http://127.0.0.1:8501
```

Por defecto responde con el agente; con `--config config/piloto_120.json` usa la configuración de referencia. Para cada pregunta muestra el resultado, la consulta SQL ejecutada y los datos de trazabilidad (configuración, versión del prompt, pasos del ciclo, tokens y tiempo). Cada consulta se registra en `resultados/interfaz/registro.jsonl`.

## Licencia

El código se distribuye bajo la licencia MIT (véase [LICENSE](LICENSE)).

El modelo de datos y los datos sintéticos (`sql/`), el conjunto de evaluación (`data/`) y los resultados de las ejecuciones (`resultados/`) se publican bajo la licencia [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.es): pueden reutilizarse citando al autor y este trabajo.
