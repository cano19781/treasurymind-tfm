# Resumen de la ejecución: configuración de referencia

- Modelo: gemini-3.1-flash-lite · huella del prompt: `3466241e980e126c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **277/360 = 76.9 %**
- Criterio estricto (mismas columnas y orden): 210/360 = 58.3 %
- Mismas columnas (sin columnas adicionales): 213/360 = 59.2 %
- Repetición 1: 91/120 = 75.8 %
- Repetición 2: 92/120 = 76.7 %
- Repetición 3: 94/120 = 78.3 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 57.8 % | 54.4 % | 1 |
| Multi-hop específica | 90 | 81.1 % | 42.2 % | 0 |
| Single-hop abstracta | 90 | 78.9 % | 70.0 % | 0 |
| Single-hop específica | 90 | 90.0 % | 70.0 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 86/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 82, 2 de 3: 12, 1 de 3: 7, 0 de 3: 19

## Errores
- otro: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 32 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.5424 USD
- Latencia media: 1.9 s
- Tokens medios por llamada: entrada 2439, caché escrita 0, caché leída 4050, salida 530
