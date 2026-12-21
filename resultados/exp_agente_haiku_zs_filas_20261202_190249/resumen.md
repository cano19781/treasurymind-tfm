# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: claude-haiku-5-5 · huella del prompt: `4b434f9cf13db29b…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **310/360 = 86.1 %**
- Criterio estricto (mismas columnas y orden): 154/360 = 42.8 %
- Mismas columnas (sin columnas adicionales): 157/360 = 43.6 %
- Repetición 1: 104/120 = 86.7 %
- Repetición 2: 102/120 = 85.0 %
- Repetición 3: 104/120 = 86.7 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 66.7 % | 25.6 % | 0 |
| Multi-hop específica | 90 | 95.6 % | 33.3 % | 0 |
| Single-hop abstracta | 90 | 82.2 % | 48.9 % | 0 |
| Single-hop específica | 90 | 100.0 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 63/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 94, 2 de 3: 10, 1 de 3: 8, 0 de 3: 8

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 31 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.2727 USD
- Latencia media: 4.4 s
- Tokens medios por llamada: entrada 5, caché escrita 552, caché leída 26150, salida 853

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.4 (máximo 4); llamadas a herramientas medias: 0.4
- Ejecuciones en las que el agente corrigió una consulta con error: 2
- Ejecuciones que agotaron los pasos: 0
