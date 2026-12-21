# Resumen de la ejecución: configuración de referencia

- Modelo: claude-haiku-5-5 · huella del prompt: `3466241e980e126c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **327/360 = 90.8 %**
- Criterio estricto (mismas columnas y orden): 136/360 = 37.8 %
- Mismas columnas (sin columnas adicionales): 140/360 = 38.9 %
- Repetición 1: 108/120 = 90.0 %
- Repetición 2: 110/120 = 91.7 %
- Repetición 3: 109/120 = 90.8 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 72.2 % | 23.3 % | 0 |
| Multi-hop específica | 90 | 97.8 % | 27.8 % | 0 |
| Single-hop abstracta | 90 | 93.3 % | 38.9 % | 0 |
| Single-hop específica | 90 | 100.0 % | 65.6 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 63/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 105, 2 de 3: 4, 1 de 3: 4, 0 de 3: 7

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 30 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1889 USD
- Latencia media: 3.5 s
- Tokens medios por llamada: entrada 37, caché escrita 33, caché leída 11908, salida 795
