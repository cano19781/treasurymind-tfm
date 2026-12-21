# Resumen de la ejecución: agente con ciclo de razonamiento y acción

- Modelo: gemini-3.1-flash-lite · huella del prompt: `424a0424479299df…`
- Preguntas: 120 · repeticiones: 3 · llamadas: 360

## Precisión de ejecución
- Criterio principal (admite columnas adicionales; convenciones del conjunto): **266/360 = 73.9 %**
- Criterio estricto (mismas columnas y orden): 212/360 = 58.9 %
- Mismas columnas (sin columnas adicionales): 216/360 = 60.0 %
- Repetición 1: 86/120 = 71.7 %
- Repetición 2: 93/120 = 77.5 %
- Repetición 3: 87/120 = 72.5 %

## Por tipo de pregunta

| Tipo | Llamadas | Principal | Mismas columnas | Errores de ejecución |
|---|---|---|---|---|
| Multi-hop abstracta | 90 | 58.9 % | 57.8 % | 1 |
| Multi-hop específica | 90 | 81.1 % | 42.2 % | 0 |
| Single-hop abstracta | 90 | 71.1 % | 66.7 % | 0 |
| Single-hop específica | 90 | 84.4 % | 73.3 % | 0 |

## Variabilidad entre repeticiones (misma configuración)
- Preguntas con el mismo resultado en todas las repeticiones: 81/120
- Preguntas según el número de repeticiones correctas: 3 de 3: 77, 2 de 3: 14, 1 de 3: 7, 0 de 3: 22

## Errores
- objeto_o_columna: 1

## Preguntas ambiguas
- Llamadas: 42 · correctas según la convención: 30 (un fallo puede corresponder a otra interpretación válida)

## Coste y latencia
- Coste total: 1.0570 USD
- Latencia media: 14.7 s
- Tokens medios por llamada: entrada 7163, caché escrita 0, caché leída 8874, salida 616

## Ciclo de razonamiento y acción
- Pasos medios por pregunta: 2.2 (máximo 6); llamadas a herramientas medias: 1.2
- Ejecuciones en las que el agente corrigió una consulta con error: 4
- Ejecuciones que agotaron los pasos: 0
