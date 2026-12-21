# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gemini-3.1-flash-lite · huella del prompt: `4b434f9cf13db29b…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **262/360 = 72.8 %**
- Criterio estricto (mismas columnas y orden): 210/360 = 58.3 %
- Mismas columnas (sin columnas adicionales): 214/360 = 59.4 %
- Repetición 1: 88/120 = 73.3 %
- Repetición 2: 89/120 = 74.2 %
- Repetición 3: 85/120 = 70.8 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 62.2 % | 60.0 % | 0 |
| Multi-hop específica | 90 | 78.9 % | 44.4 % | 0 |
| Single-hop abstracta | 90 | 64.4 % | 60.0 % | 0 |
| Single-hop específica | 90 | 85.6 % | 73.3 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 79/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 77, 2 de 3: 10, 1 de 3: 11, 0 de 3: 22

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 34 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 1.1428 USD
- Latencia media: 3.1 s
- Tokens medios por llamada: entrada 6987, caché escrita 0, caché leída 20009, salida 618

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 2.2 (máximo 5); llamadas a herramientas medias: 1.2
- Ejecuciones en las que el agente corrigió una consulta con error: 7
- Ejecuciones que agotaron los pasos: 0
