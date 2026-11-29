# Gate 2: autoevaluación (27-11-2026)

Puntajes propios de 0 a 100 con los pesos de la lección 20449, estimados después del ensayo real del 27-11 ([`gate2_ensayo.md`](gate2_ensayo.md)). Son una estimación honesta, no una nota: los puntos débiles van en la columna de evidencia.

## Criterios no compensables

| Criterio | Estado | Evidencia |
|---|---|---|
| `pipeline_corre_de_punta_a_punta` | True | Corrida real de `servicio_rag.py` con código de salida 0 sobre `astroturismo_real` (3948 chunks); `test_1_servicio_corre_de_punta_a_punta` y `test_1b_clon_limpio_usa_la_coleccion_del_repo` |
| `respuestas_citan_fuente` | True | La respuesta real termina con `Fuentes: [1] …042_Observatorio_Migrantes.txt; …`; una respuesta sin cita queda en estado `sin_cita` con aviso (`test_2b_sin_cita_no_queda_ok`) |
| `logs_sin_contenido_crudo` | True | `logs_rag.jsonl` guarda largo y huella; `registros_latencia_costo.jsonl` guarda texto solo de preguntas fijas de evaluación; `trazas_agente.jsonl` guarda largo y huella del mensaje del turista (`test_3_*`, `test_3b_*`); `preflight.py` OK |
| `supervision_humana_funciona` | True | La acción de mayor riesgo (reservar cupos, R4) pasa por el `interrupt()` de `grafo_reserva.py`: solo `Command(resume=True)` reserva, no se aprueba dos veces ni otra reserva distinta a la revisada (`test_4c_*`, `test_grafo_reserva.py`, `python src/grafo_reserva.py`). La activación de un prompt pasa por el `interrupt()` de `grafo_supervision.py` con el diff (`test_4_*`, `test_4b_*`) |

## Dimensiones

| Dimensión | Peso | Puntaje | Evidencia y debilidades |
|---|---:|---:|---|
| pipeline_funcional | 0,25 | 90 | Índice persistido en `vectorstore/` con reindexado incremental (Bloque 25) y limpieza de chunks sin gastar embeddings; servicio único; un clon limpio usa `corpus/` |
| recuperacion_citacion | 0,15 | 80 | Citas validadas y fuentes con nombre de archivo. Medido sobre el corpus turístico con 20 preguntas de turista (`CASOS_TURISTA`), k=3. El 27-11 dio recall 0,49 y MRR 0,42: en 7 de 9 fallos el chunk no nombraba el lugar. El 28-11, con nombre y comuna en los chunks de observatorios (`indexar_corpus.ENCABEZADOS`), recall 0,82 y MRR 0,68. El 29-11, con nombre, comuna y dirección también en las 722 piezas de fichas de oferentes (3981 chunks), recall 0,91, precisión 0,46 y MRR 0,80 (directas: recall 1,00; parafraseadas: 0,87; amplias: 0,75). El prompt activo `bdf353c850b0` (aprobado con `grafo_supervision.py`) pide nombrar el lugar: la respuesta real dice "Observatorio Migrantes, Paihuano" en vez de "la fuente [1]". Débil: 2 preguntas (perro en Combarbalá y luna llena) se re-etiquetaron después de ver los resultados, porque el chunk traído sí respondía; la precisión sigue baja (0,46); los sinónimos no mostraron efecto en dos mediciones; la muestra de 20 respuestas (R8) no se ha repetido con el índice nuevo |
| costo_latencia | 0,10 | 85 | `registros_latencia_costo.jsonl` con corridas reales por etapa, tokens y costo (Bloque 28) |
| personalizacion | 0,15 | 85 | `docs/decision_personalizacion.md`: decisión propia (RAG, sin PEFT) con puntaje y sensibilidad (Bloque 30) |
| observabilidad | 0,15 | 90 | Un `trace_id` por consulta en todos los eventos, consumo real y costo (Bloque 31); la traza se reconstruye solo desde `logs_rag.jsonl` |
| seguridad_gobernanza | 0,20 | 85 | Filtro de inyección sobre la pregunta y los `Document` recuperados en los tres flujos (`seguridad_rag.py`; 0 falsos positivos en 4003 chunks reales), prompts versionados con huella, `interrupt()` sobre la reserva y sobre el prompt, y matriz de 9 riesgos con los 2 ALTO conectados a supervisión. Débil: la supervisión de R2 es un procedimiento (correr `preflight.py` antes del push) y falta una corrida real de la reserva con el grafo |

```python
pesos = {"pipeline_funcional": 0.25, "recuperacion_citacion": 0.15, "costo_latencia": 0.10,
         "personalizacion": 0.15, "observabilidad": 0.15, "seguridad_gobernanza": 0.20}
mi_puntaje = {"pipeline_funcional": 90, "recuperacion_citacion": 80, "costo_latencia": 85,
              "personalizacion": 85, "observabilidad": 90, "seguridad_gobernanza": 85}
# promedio ponderado = 86.25; no compensables: los 4 en True
```

**Promedio ponderado: 86,25** (umbral 80), con los cuatro no compensables en True. Después del commit de entrega (`3ab6246`), el 27-11 en la tarde, seguridad subió de 80 a 85 por la reserva con `interrupt()` y el filtro en los tres flujos. Recuperación bajó de 75 a 60 con la primera medición sobre el corpus turístico (recall 0,49). Volvió a 75 el 28-11 (recall 0,82), después de anteponer el nombre del lugar a los chunks de observatorios, y subió a 80 el 29-11 (recall 0,91, MRR 0,80) con el mismo encabezado en las fichas de oferentes. No sube más porque 2 etiquetas se corrigieron después de ver los resultados.

## Qué falta antes de dar por cerrada la entrega

- Ensayo de instalación limpia: clonar el repo en una carpeta nueva, crear un `.venv` nuevo, `pip install -r requirements.txt`, `python src/verificar_entorno.py`, `python -m pytest -q` y `python src/servicio_rag.py --simulado`.
- `git status` limpio y `git log -1` con el commit de entrega.
