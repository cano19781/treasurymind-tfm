# Resumen de la ejecución: configuración de referencia

- Modelo: claude-haiku-5-5 · huella del prompt: `3466241e980e126c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **332/360 = 92.2 %**
- Criterio estricto (mismas columnas y orden): 132/360 = 36.7 %
- Mismas columnas (sin columnas adicionales): 135/360 = 37.5 %
- Repetición 1: 111/120 = 92.5 %
- Repetición 2: 112/120 = 93.3 %
- Repetición 3: 109/120 = 90.8 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 78.9 % | 21.1 % | 0 |
| Multi-hop específica | 90 | 95.6 % | 24.4 % | 0 |
| Single-hop abstracta | 90 | 94.4 % | 37.8 % | 0 |
| Single-hop específica | 90 | 100.0 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 68/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 105, 2 de 3: 6, 1 de 3: 5, 0 de 3: 4

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 35 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1904 USD
- Latencia media: 3.5 s
- Tokens medios por llamada: entrada 37, caché escrita 33, caché leída 11908, salida 804
