# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gpt-6-luna · huella del prompt: `c52e4ad4ba2ea64c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **285/360 = 79.2 %**
- Criterio estricto (mismas columnas y orden): 211/360 = 58.6 %
- Mismas columnas (sin columnas adicionales): 215/360 = 59.7 %
- Repetición 1: 93/120 = 77.5 %
- Repetición 2: 96/120 = 80.0 %
- Repetición 3: 96/120 = 80.0 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 74.4 % | 67.8 % | 1 |
| Multi-hop específica | 90 | 78.9 % | 48.9 % | 0 |
| Single-hop abstracta | 90 | 83.3 % | 53.3 % | 0 |
| Single-hop específica | 90 | 80.0 % | 68.9 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 79/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 88, 2 de 3: 8, 1 de 3: 5, 0 de 3: 19

## Errores
- otro: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 29 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1416 USD
- Latencia media: 3.5 s
- Tokens medios por llamada: entrada 4, caché escrita 240, caché leída 15039, salida 425

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.4 (máximo 3); llamadas a herramientas medias: 0.4
- Ejecuciones en las que el agente corrigió una consulta con error: 1
- Ejecuciones que agotaron los pasos: 0
