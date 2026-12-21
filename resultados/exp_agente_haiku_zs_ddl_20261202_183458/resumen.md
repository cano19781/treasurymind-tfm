# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: claude-haiku-5-5 · huella del prompt: `424a0424479299df…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **311/360 = 86.4 %**
- Criterio estricto (mismas columnas y orden): 146/360 = 40.6 %
- Mismas columnas (sin columnas adicionales): 149/360 = 41.4 %
- Repetición 1: 103/120 = 85.8 %
- Repetición 2: 103/120 = 85.8 %
- Repetición 3: 105/120 = 87.5 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 65.6 % | 23.3 % | 0 |
| Multi-hop específica | 90 | 94.4 % | 27.8 % | 0 |
| Single-hop abstracta | 90 | 86.7 % | 47.8 % | 0 |
| Single-hop específica | 90 | 98.9 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 57/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 96, 2 de 3: 9, 1 de 3: 5, 0 de 3: 10

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 29 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.2661 USD
- Latencia media: 4.6 s
- Tokens medios por llamada: entrada 5, caché escrita 748, caché leída 22525, salida 840

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.7 (máximo 4); llamadas a herramientas medias: 0.8
- Ejecuciones en las que el agente corrigió una consulta con error: 5
- Ejecuciones que agotaron los pasos: 0
