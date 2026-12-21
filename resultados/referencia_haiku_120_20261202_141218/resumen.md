# Resumen de la ejecución: configuración de referencia

- Modelo: claude-haiku-5-5 · huella del prompt: `073683500c33cb89…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **310/360 = 86.1 %**
- Criterio estricto (mismas columnas y orden): 129/360 = 35.8 %
- Mismas columnas (sin columnas adicionales): 130/360 = 36.1 %
- Repetición 1: 102/120 = 85.0 %
- Repetición 2: 104/120 = 86.7 %
- Repetición 3: 104/120 = 86.7 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 68.9 % | 16.7 % | 0 |
| Multi-hop específica | 90 | 95.6 % | 27.8 % | 0 |
| Single-hop abstracta | 90 | 80.0 % | 34.4 % | 0 |
| Single-hop específica | 90 | 100.0 % | 65.6 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 65/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 96, 2 de 3: 7, 1 de 3: 8, 0 de 3: 9

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 30 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1888 USD
- Latencia media: 3.5 s
- Tokens medios por llamada: entrada 37, caché escrita 33, caché leída 11806, salida 797
