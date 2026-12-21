# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gemini-3.1-flash-lite · huella del prompt: `c52e4ad4ba2ea64c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **251/360 = 69.7 %**
- Criterio estricto (mismas columnas y orden): 215/360 = 59.7 %
- Mismas columnas (sin columnas adicionales): 220/360 = 61.1 %
- Repetición 1: 83/120 = 69.2 %
- Repetición 2: 84/120 = 70.0 %
- Repetición 3: 84/120 = 70.0 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 61.1 % | 61.1 % | 2 |
| Multi-hop específica | 90 | 64.4 % | 44.4 % | 0 |
| Single-hop abstracta | 90 | 70.0 % | 66.7 % | 0 |
| Single-hop específica | 90 | 83.3 % | 72.2 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 85/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 73, 2 de 3: 11, 1 de 3: 10, 0 de 3: 26

## Errores
- otro: 2

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 28 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 1.0736 USD
- Latencia media: 3.1 s
- Tokens medios por llamada: entrada 6620, caché escrita 0, caché leída 24403, salida 478

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 2.4 (máximo 6); llamadas a herramientas medias: 1.4
- Ejecuciones en las que el agente corrigió una consulta con error: 6
- Ejecuciones que agotaron los pasos: 0
