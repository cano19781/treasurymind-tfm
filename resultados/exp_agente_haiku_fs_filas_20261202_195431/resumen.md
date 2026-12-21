# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: claude-haiku-5-5 · huella del prompt: `c52e4ad4ba2ea64c…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **322/360 = 89.4 %**
- Criterio estricto (mismas columnas y orden): 169/360 = 46.9 %
- Mismas columnas (sin columnas adicionales): 173/360 = 48.1 %
- Repetición 1: 106/120 = 88.3 %
- Repetición 2: 105/120 = 87.5 %
- Repetición 3: 111/120 = 92.5 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 76.7 % | 31.1 % | 0 |
| Multi-hop específica | 90 | 93.3 % | 34.4 % | 0 |
| Single-hop abstracta | 90 | 88.9 % | 60.0 % | 0 |
| Single-hop específica | 90 | 98.9 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 63/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 100, 2 de 3: 7, 1 de 3: 8, 0 de 3: 5

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 33 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.2367 USD
- Latencia media: 3.9 s
- Tokens medios por llamada: entrada 5, caché escrita 368, caché leída 24811, salida 726

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.3 (máximo 3); llamadas a herramientas medias: 0.3
- Ejecuciones en las que el agente corrigió una consulta con error: 1
- Ejecuciones que agotaron los pasos: 0
