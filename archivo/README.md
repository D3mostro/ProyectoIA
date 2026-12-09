# Archivo: scripts de experimentación

Scripts que sirvieron para medir y decidir antes de armar el servicio. La aplicación (`servicio/`, `interfaz/`, `frontend/` y los módulos de `src/` que estos usan) no los importa. Se conservan como evidencia de esas decisiones, junto con sus pruebas.

| Archivo | Para qué sirvió |
|---|---|
| `src/metricas.py`, `src/revision_manual.py` | Métrica de coincidencia de palabras y revisión a mano de los casos extremos (`resultados_metricas.json`, `revision_manual.json`) |
| `src/cadena_tres_pasos.py` | Cadena de prompts en tres pasos con LangChain |
| `src/comparar_modelos.py` | Comparación de modelos de Gemini (latencia, costo y calidad) |
| `src/comparar_chunking.py` | Comparación de estrategias de chunking |
| `src/prueba_embeddings.py` | Prueba de conexión con el modelo de embeddings |
| `src/dataset_tuning.py` | Dataset validado para un posible ajuste fino (PEFT) |
| `src/decision.py` | Método de decisión de personalización (RAG frente a ajuste fino) |
| `src/presupuesto_alcance.py` | Presupuesto de horas y alcance del proyecto |
| `prompts/` | Banco de prompts y prueba de consistencia contra la API real |

## Cómo correr las pruebas

Desde la raíz del repositorio, con el entorno virtual activo:

```powershell
python -m pytest -q archivo/src
```

`python -m pytest -q` también las incluye (`pytest.ini`). `archivo/conftest.py` agrega `src/` y `archivo/src/` a las rutas de importación. No llaman a la API ni gastan cuota.

`archivo/prompts/test_consistencia.py` no es una prueba unitaria: llama a la API real y gasta cuota.

## Cómo correr un script

Algunos scripts importan módulos de `src/`. Desde la raíz:

```powershell
$env:PYTHONPATH = "src;archivo/src"
python archivo/src/comparar_modelos.py
```
