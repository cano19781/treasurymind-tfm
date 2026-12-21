# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gpt-6-luna · huella del prompt: `424a0424479299df…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **290/360 = 80.6 %**
- Criterio estricto (mismas columnas y orden): 198/360 = 55.0 %
- Mismas columnas (sin columnas adicionales): 202/360 = 56.1 %
- Repetición 1: 98/120 = 81.7 %
- Repetición 2: 94/120 = 78.3 %
- Repetición 3: 98/120 = 81.7 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 80.0 % | 66.7 % | 0 |
| Multi-hop específica | 90 | 84.4 % | 42.2 % | 0 |
| Single-hop abstracta | 90 | 73.3 % | 48.9 % | 0 |
| Single-hop específica | 90 | 84.4 % | 66.7 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 86/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 90, 2 de 3: 7, 1 de 3: 6, 0 de 3: 17

## Errores
- Ninguno

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 30 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 0.1544 USD
- Latencia media: 4.6 s
- Tokens medios por llamada: entrada 5, caché escrita 408, caché leída 11016, salida 535

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 1.7 (máximo 4); llamadas a herramientas medias: 0.7
- Ejecuciones en las que el agente corrigió una consulta con error: 0
- Ejecuciones que agotaron los pasos: 0
