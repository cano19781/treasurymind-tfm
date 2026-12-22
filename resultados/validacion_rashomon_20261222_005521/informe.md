# Validación cruzada del análisis Rashomon

1000 particiones aleatorias de las 120 preguntas en dos mitades, estratificadas por tipo de pregunta y ambigüedad (semilla 20261222). La mitad de selección fija la mejor configuración y el conjunto Rashomon (ε = 5 pp); la mitad de evaluación mide H2 y el mecanismo de control.

## Composición del conjunto en la mitad de selección

- Igual al del análisis completo: 54,8 % de las particiones.
- Formado solo por configuraciones de Claude Haiku 5.5: 78,6 %.
- Mejor configuración de Claude Haiku 5.5: 98,7 %.

| Conjunto (10 más frecuentes) | Particiones |
|---|---|
| exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 54,8 % |
| exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl | 10,4 % |
| exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_filas | 6,7 % |
| exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas | 6,7 % |
| exp_agente_gpt_zs_filas + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 3,8 % |
| exp_agente_gpt_fs_ddl + exp_agente_gpt_fs_filas + exp_agente_gpt_zs_ddl + exp_agente_gpt_zs_filas + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 2,3 % |
| exp_agente_gpt_zs_ddl + exp_agente_gpt_zs_filas + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 2,2 % |
| exp_agente_gpt_fs_ddl + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 1,9 % |
| exp_agente_gpt_fs_ddl + exp_agente_gpt_zs_ddl + exp_agente_gpt_zs_filas + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl + exp_agente_haiku_zs_filas | 1,5 % |
| exp_agente_gpt_zs_filas + exp_agente_haiku_fs_ddl + exp_agente_haiku_fs_filas + exp_agente_haiku_zs_ddl | 1,4 % |

| Mejor configuración | Particiones |
|---|---|
| exp_agente_haiku_fs_filas | 54,2 % |
| exp_agente_haiku_fs_ddl | 39,8 % |
| exp_agente_haiku_zs_ddl | 2,8 % |
| exp_agente_haiku_zs_filas | 1,9 % |
| exp_agente_gpt_zs_filas | 0,7 % |
| exp_agente_gpt_fs_ddl | 0,4 % |
| exp_agente_gpt_zs_ddl | 0,1 % |
| exp_agente_gpt_fs_filas | 0,1 % |

## Resultados en la mitad de evaluación (mediana e intervalo del 2,5 % al 97,5 % de las particiones)

| Métrica | Validación cruzada | Análisis completo (120 preguntas) |
|---|---|---|
| AUROC del desacuerdo | 0,806 (0,695–0,904) | 0,820 |
| Precisión sin control | 88,3 % (82,2 %–92,8 %) | 89,4 % |
| Cobertura con τ = 1 | 73,6 % (59,3 %–87,8 %) | 73,3 % |
| Precisión con τ = 1 | 96,1 % (91,0 %–100,0 %) | 96,6 % |
| Ganancia de precisión (pp) | 7,6 (4,1–13,8) | 7,1 |

AUROC > 0,5 en el 100,0 % de las particiones; ganancia de precisión positiva en el 100,0 %. Particiones con un conjunto de una sola configuración: 0.
