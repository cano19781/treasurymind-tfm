# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: claude-haiku-5-5 · huella del prompt: `633ddbb2d11461d1…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **320/360 = 88.9 %**
- Criterio estricto (mismas columnas y orden): 171/360 = 47.5 %
- Mismas columnas (sin columnas adicionales): 171/360 = 47.5 %
- Repetición 1: 109/120 = 90.8 %
- Repetición 2: 105/120 = 87.5 %
- Repetición 3: 106/120 = 88.3 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 72.2 % | 28.9 % | 0 |
| Multi-hop específica | 90 | 94.4 % | 34.4 % | 0 |
| Single-hop abstracta | 90 | 91.1 % | 61.1 % | 0 |
| Single-hop específica | 90 | 97.8 % | 65.6 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 64/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 99, 2 de 3: 7, 1 de 3: 9, 0 de 3: 5

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 32 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.2376 USD
- Latencia media: 4.2 s
- Tokens medios por llamada: entrada 5, caché escrita 566, caché leída 21508, salida 747

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.5 (máximo 4); llamadas a herramientas medias: 0.5
- Ejecuciones en las que el agente corrigió una consulta con error: 2
- Ejecuciones que agotaron los pasos: 0
