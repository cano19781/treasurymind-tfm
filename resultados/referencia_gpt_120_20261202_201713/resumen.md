# Resumen de la ejecución: configuración de referencia

- Modelo: gpt-6-luna · huella del prompt: `3466241e980e126c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **293/360 = 81.4 %**
- Criterio estricto (mismas columnas y orden): 189/360 = 52.5 %
- Mismas columnas (sin columnas adicionales): 192/360 = 53.3 %
- Repetición 1: 99/120 = 82.5 %
- Repetición 2: 98/120 = 81.7 %
- Repetición 3: 96/120 = 80.0 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 75.6 % | 56.7 % | 0 |
| Multi-hop específica | 90 | 80.0 % | 37.8 % | 0 |
| Single-hop abstracta | 90 | 82.2 % | 52.2 % | 0 |
| Single-hop específica | 90 | 87.8 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 84/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 92, 2 de 3: 6, 1 de 3: 5, 0 de 3: 17

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 28 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.0934 USD
- Latencia media: 3.1 s
- Tokens medios por llamada: entrada 3, caché escrita 24, caché leída 6021, salida 392
