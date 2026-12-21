# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gemini-3.1-flash-lite · huella del prompt: `633ddbb2d11461d1…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **256/360 = 71.1 %**
- Criterio estricto (mismas columnas y orden): 214/360 = 59.4 %
- Mismas columnas (sin columnas adicionales): 217/360 = 60.3 %
- Repetición 1: 85/120 = 70.8 %
- Repetición 2: 87/120 = 72.5 %
- Repetición 3: 84/120 = 70.0 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 61.1 % | 60.0 % | 1 |
| Multi-hop específica | 90 | 74.4 % | 45.6 % | 0 |
| Single-hop abstracta | 90 | 71.1 % | 66.7 % | 0 |
| Single-hop específica | 90 | 77.8 % | 68.9 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 82/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 74, 2 de 3: 13, 1 de 3: 8, 0 de 3: 25

## Errores
- objeto_o_columna: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 27 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 1.0635 USD
- Latencia media: 3.0 s
- Tokens medios por llamada: entrada 7779, caché escrita 0, caché leída 11409, salida 483

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 2.4 (máximo 6); llamadas a herramientas medias: 1.4
- Ejecuciones en las que el agente corrigió una consulta con error: 8
- Ejecuciones que agotaron los pasos: 0
