# Resumen del piloto: configuración de referencia

- Modelo: claude-haiku-5-5 · huella del prompt: `056016b4e978302e…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (convenciones del conjunto): **122/360 = 33.9 %**
- Criterio estricto (mismas columnas y orden): 120/360 = 33.3 %
- Criterio flexible (admite columnas adicionales): 281/360 = 78.1 %
- Repetición 1: 40/120 = 33.3 %
- Repetición 2: 39/120 = 32.5 %
- Repetición 3: 43/120 = 35.8 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Flexible | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 13.3 % | 43.3 % | 0 |
| Multi-hop específica | 90 | 25.6 % | 86.7 % | 0 |
| Single-hop abstracta | 90 | 32.2 % | 82.2 % | 0 |
| Single-hop específica | 90 | 64.4 % | 100.0 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 56/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 34, 2 de 3: 5, 1 de 3: 10, 0 de 3: 71

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 11 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1690 USD
- Latencia media: 3.0 s
- Tokens medios por llamada: entrada 37, caché escrita 31, caché leída 11139, salida 701
