# Análisis del efecto Rashomon

Preregistro: `config/analisis_rashomon.json` (fijado el 2026-12-02T18:35). Generado el 02-12-2026 22:47.
Preguntas: 120 · repeticiones: 3 · resultados re-ejecutados con firma distinta de la registrada: 0

## 1. Precisión de ejecución por configuración

| Configuración | Precisión | Carpeta |
|---|---|---|
| exp_agente_haiku_fs_filas | 89.4 % | exp_agente_haiku_fs_filas_20261202_195431 |
| exp_agente_haiku_fs_ddl | 88.9 % | exp_agente_haiku_fs_ddl_20261202_192930 |
| exp_agente_haiku_zs_ddl | 86.4 % | exp_agente_haiku_zs_ddl_20261202_183458 |
| exp_agente_haiku_zs_filas | 86.1 % | exp_agente_haiku_zs_filas_20261202_190249 |
| exp_agente_gpt_zs_filas | 81.4 % | exp_agente_gpt_zs_filas_20261202_190237 |
| exp_agente_gpt_fs_ddl | 81.1 % | exp_agente_gpt_fs_ddl_20261202_193207 |
| exp_agente_gpt_zs_ddl | 80.6 % | exp_agente_gpt_zs_ddl_20261202_183459 |
| exp_agente_gpt_fs_filas | 79.2 % | exp_agente_gpt_fs_filas_20261202_195607 |
| exp_agente_gemini_zs_ddl | 73.9 % | exp_agente_gemini_zs_ddl_20261202_184441 |
| exp_agente_gemini_zs_filas | 72.8 % | exp_agente_gemini_zs_filas_20261202_212252 |
| exp_agente_gemini_fs_ddl | 71.1 % | exp_agente_gemini_fs_ddl_20261202_214151 |
| exp_agente_gemini_fs_filas | 69.7 % | exp_agente_gemini_fs_filas_20261202_220003 |
| referencia_haiku_120 | 90.8 % | referencia_haiku_120_20261202_201753 |
| referencia_gpt_120 | 81.4 % | referencia_gpt_120_20261202_201713 |
| referencia_gemini_120 | 76.9 % | referencia_gemini_120_20261202_221835 |

## 2. Conjunto Rashomon (ε = 5 pp)

Mejor configuración: **exp_agente_haiku_fs_filas** (89.4 %). Umbral: 84.4 %.
Miembros (4): exp_agente_haiku_fs_filas, exp_agente_haiku_fs_ddl, exp_agente_haiku_zs_ddl, exp_agente_haiku_zs_filas

## 3. Multiplicidad

| Métrica | Coincidencia por proyección | Igualdad exacta |
|---|---|---|
| Tasa media de desacuerdo por pregunta | 16.1 % | 42.3 % |
| Preguntas con algún desacuerdo | 48 | 82 |
| Ambigüedad (Marx et al., 2020) | 22.5 % | 50.0 % |
| Discrepancia (Marx et al., 2020) | 15.8 % | 37.5 % |
| Resultados distintos por pregunta (media / máx.) | 1.28 / 3 | 1.79 / 4 |
| SQL distintas entre las ejecuciones correctas de una pregunta (media / máx.) | 7.09 / 12 | — |

Distribución del número de resultados distintos: 1: 93, 2: 20, 3: 7

## 4. Fuentes de variabilidad

| Grupo | Preguntas | Intra-configuración | Inter-configuración |
|---|---|---|---|
| Todas | 120 | 13.8 % | 16.1 % |
| Ambiguas | 14 | 26.8 % | 35.3 % |
| No ambiguas | 106 | 12.0 % | 13.5 % |
| Multi-hop abstracta | 30 | 23.3 % | 28.7 % |
| Multi-hop específica | 30 | 16.4 % | 19.3 % |
| Single-hop abstracta | 30 | 12.2 % | 13.3 % |
| Single-hop específica | 30 | 3.1 % | 3.0 % |

Intra-configuración por configuración: exp_agente_haiku_fs_filas 11.9 %, exp_agente_haiku_fs_ddl 13.3 %, exp_agente_haiku_zs_ddl 14.2 %, exp_agente_haiku_zs_filas 15.6 %

## 5. H2: desacuerdo y errores

- AUROC del desacuerdo para detectar respuestas incorrectas: **0.820** (IC 95 %: 0.732–0.904); con igualdad exacta: 0.763
- Regresión logística (incorrecta ~ desacuerdo): pendiente 3.571 (IC 95 % bootstrap: 2.644–4.883)

| Desacuerdo de las demás configuraciones | Respuestas | Incorrectas |
|---|---|---|
| 0 (todas coinciden) | 1057 | 3.5 % |
| (25 %, 50 %] | 164 | 25.0 % |
| (50 %, 75 %] | 127 | 38.6 % |
| (75 %, 100 %] | 92 | 54.3 % |

## 6. Mecanismo de control (precisión frente a cobertura)

Sin control, la mejor configuración responde siempre con una precisión de 89.4 %.

**Mejor configuración; se abstiene si coinciden con ella menos de τ de las demás del conjunto**

| τ | Cobertura | Precisión de las emitidas |
|---|---|---|
| 0.00 | 100.0 % | 89.4 % |
| 0.33 | 95.3 % | 91.5 % |
| 0.67 | 85.6 % | 92.9 % |
| 1.00 | 73.3 % | 96.6 % |

**Resultado mayoritario del conjunto; se abstiene si su proporción es inferior a τ**

| τ | Cobertura | Precisión de las emitidas |
|---|---|---|
| 0.25 | 100.0 % | 88.9 % |
| 0.50 | 98.9 % | 89.3 % |
| 0.75 | 86.9 % | 92.0 % |
| 1.00 | 73.3 % | 96.6 % |

**Mejor configuración; se abstiene si coinciden con ella menos de τ de sus otras repeticiones**

| τ | Cobertura | Precisión de las emitidas |
|---|---|---|
| 0.00 | 100.0 % | 89.4 % |
| 0.50 | 93.1 % | 91.3 % |
| 1.00 | 83.1 % | 95.7 % |

## 7. Sensibilidad a ε

| ε (pp) | Configuraciones | Ambigüedad | Discrepancia | Desacuerdo medio | AUROC |
|---|---|---|---|---|---|
| 2.0 | 2 | 9.2 % | 9.2 % | 13.1 % | 0.722 |
| 3.0 | 2 | 9.2 % | 9.2 % | 13.1 % | 0.722 |
| 5.0 | 4 | 22.5 % | 15.8 % | 16.1 % | 0.820 |
| 7.5 | 4 | 22.5 % | 15.8 % | 16.1 % | 0.820 |
| 10.0 | 7 | 35.8 % | 22.5 % | 18.5 % | 0.830 |

## 8. H1: agente frente a la configuración de referencia (mismo prompt, zero-shot con DDL)

| Modelo | Agente | Referencia | Diferencia (IC 95 %) | Solo agente / solo referencia | p (McNemar) | Trazabilidad |
|---|---|---|---|---|---|---|
| haiku | 86.4 % | 90.8 % | -4.4 pp (-8.9 a -0.3) | 3 / 7 | 0.3438 | 100.0 % |
| gpt | 80.6 % | 81.4 % | -0.8 pp (-5.0 a +3.1) | 4 / 5 | 1.0000 | 100.0 % |
| gemini | 73.9 % | 76.9 % | -3.1 pp (-6.4 a +0.3) | 1 / 4 | 0.3750 | 100.0 % |
