# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gpt-6-luna · huella del prompt: `633ddbb2d11461d1…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **292/360 = 81.1 %**
- Criterio estricto (mismas columnas y orden): 215/360 = 59.7 %
- Mismas columnas (sin columnas adicionales): 219/360 = 60.8 %
- Repetición 1: 98/120 = 81.7 %
- Repetición 2: 96/120 = 80.0 %
- Repetición 3: 98/120 = 81.7 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 74.4 % | 66.7 % | 1 |
| Multi-hop específica | 90 | 80.0 % | 44.4 % | 0 |
| Single-hop abstracta | 90 | 86.7 % | 63.3 % | 0 |
| Single-hop específica | 90 | 83.3 % | 68.9 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 82/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 91, 2 de 3: 5, 1 de 3: 9, 0 de 3: 15

## Errores
- otro: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 32 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1318 USD
- Latencia media: 4.0 s
- Tokens medios por llamada: entrada 4, caché escrita 290, caché leída 10413, salida 451

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.5 (máximo 4); llamadas a herramientas medias: 0.5
- Ejecuciones en las que el agente corrigió una consulta con error: 1
- Ejecuciones que agotaron los pasos: 0
