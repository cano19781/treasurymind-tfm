# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gpt-6-luna · huella del prompt: `4b434f9cf13db29b…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **293/360 = 81.4 %**
- Criterio estricto (mismas columnas y orden): 199/360 = 55.3 %
- Mismas columnas (sin columnas adicionales): 202/360 = 56.1 %
- Repetición 1: 97/120 = 80.8 %
- Repetición 2: 99/120 = 82.5 %
- Repetición 3: 97/120 = 80.8 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 77.8 % | 62.2 % | 0 |
| Multi-hop específica | 90 | 87.8 % | 43.3 % | 0 |
| Single-hop abstracta | 90 | 73.3 % | 48.9 % | 1 |
| Single-hop específica | 90 | 86.7 % | 70.0 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 82/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 90, 2 de 3: 7, 1 de 3: 9, 0 de 3: 14

## Errores
- rechazada: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 31 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1900 USD
- Latencia media: 4.9 s
- Tokens medios por llamada: entrada 6, caché escrita 489, caché leída 18599, salida 560

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.8 (máximo 5); llamadas a herramientas medias: 0.8
- Ejecuciones en las que el agente corrigió una consulta con error: 0
- Ejecuciones que agotaron los pasos: 0
