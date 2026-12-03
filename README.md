# Planificador de astroturismo en Chile

Miniaplicación en Python que consume la API de Google Gemini para responder consultas de astroturismo en Chile (qué se puede ver en un lugar y fecha, y cuándo conviene observar). Proyecto de la **Especialización en Desarrollo con IA Generativa (Accenture / Skillnest)**, Módulos 1 a 3.

**Usuario objetivo:** turistas y familias que planifican una salida a observar el cielo en Chile, sobre todo con tours y observatorios turísticos (decisión del 27-11-2026).

> **Estado actual (Gate 2):** el asistente responde con RAG sobre un corpus de astroturismo, cita el archivo de cada fuente y deja trazas sin el texto de la pregunta ni de la respuesta. El servicio único es `src/servicio_rag.py` y los cuatro criterios no compensables del Gate 2 se prueban en `src/test_gate2.py`. Ver [Gate 2: usar el asistente](#gate-2-usar-el-asistente-desde-un-clon-limpio) y la [Hoja de ruta](#hoja-de-ruta).

---

## Requisitos

- Para levantar la solución con contenedores: Docker con Compose (Docker Desktop en Windows y macOS). Comprueba con `docker compose version` y con `docker ps`, que no debe dar error de conexión.
- Los puertos 8000 (API), 8080 (interfaz) y 3000 (front web) libres en tu equipo. Si dejaste `uvicorn` corriendo, detenlo con Ctrl+C.
- Para desarrollar y correr los verificadores: Python 3.10 o superior (desarrollado con 3.13) y Git.
- Opcional: una llave de API de Gemini (gratis en [Google AI Studio](https://aistudio.google.com/apikey)). Sin ella todo arranca, y se puede usar el modo simulado.

## Instalación

Los comandos son para **Windows (PowerShell)**; entre paréntesis, el equivalente en Linux/macOS.

```powershell
# 1. Clonar el repositorio
git clone https://github.com/D3mostro/ProyectoIA.git
cd ProyectoIA

# 2. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\Activate.ps1          # (Linux/macOS: source .venv/bin/activate)

# 3. Instalar las dependencias (las del servicio y las de prueba; la imagen de Docker usa solo requirements.txt)
pip install -r requirements-dev.txt

# 4. Crear el archivo de credenciales
copy .env.example .env              # (Linux/macOS: cp .env.example .env)
```

Luego abre `.env` y completa los valores, como explica la sección [Configuración](#configuración). Si no tienes una clave de Gemini, cambia `SERVICIO_SIMULADO=0` por `SERVICIO_SIMULADO=1`: con el valor por omisión y sin clave, `/consulta` responde 503. El archivo `.env` está en `.gitignore` y **nunca** se sube al repositorio.

## Configuración

Todas las variables van en el archivo `.env` de la raíz (copia de `.env.example`). Docker Compose lo lee solo; `.env` no entra a la imagen (`.dockerignore`) ni al repositorio (`.gitignore`).

| Variable | Tipo | Qué hace | De dónde sale |
|---|---|---|---|
| `GEMINI_API_KEY` | **Secreto** | Clave para los embeddings y el modelo. Vacía: el servicio arranca igual, `/salud` dice `"modelo": "sin clave"` y `/consulta` responde 503 | Tu cuenta en [Google AI Studio](https://aistudio.google.com/apikey). Nunca la compartas ni la escribas en otro archivo |
| `ENTORNO` | Configuración | `desarrollo` o `produccion`. Por omisión, `desarrollo` | Lo eliges tú |
| `SERVICIO_SIMULADO` | Configuración | `1`: modo simulado, sin Gemini ni cuota (índice y modelo falsos). `0`: modo real, necesita la clave y el índice | Usa `1` para probar sin clave |

**El índice.** En modo real, la API lee el índice de Chroma de la carpeta `vectorstore/` de tu equipo, que se monta en el contenedor (no viaja en la imagen porque guarda el texto del corpus). En Linux el contenedor corre como el usuario 10001, que debe poder leer y escribir esa carpeta: `chmod -R a+rwX vectorstore` (créala antes con `mkdir vectorstore`, o Docker la crea como root). En un clon limpio esa carpeta no existe y el corpus turístico no se publica: `python src/indexar_corpus.py` (unos 19 embeddings) crea un índice solo con los documentos de la app, que no responde preguntas sobre observatorios ni tours. Para comprobar el despliegue desde un clon limpio usa `SERVICIO_SIMULADO=1`. Los logs del contenedor quedan en el volumen `registros` de Docker; se leen con `docker compose exec api cat /app/registros/logs_rag.jsonl`.

**Ojo con la terminal.** Si `GEMINI_API_KEY` (u otra variable) también está definida en la terminal, Compose usa la de la terminal y no la del `.env`. Compruébalo con `/salud`, que dice si hay clave sin mostrarla.

## Cómo arrancar

Desde la raíz del repositorio, con Docker abierto y el `.env` listo:

```
docker compose up -d --build
```

La primera vez construye las dos imágenes (varios minutos: instala LangChain y Chroma). Cuando termina, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web mínima: http://127.0.0.1:8080
- Front web en React (carpeta `frontend/`): http://127.0.0.1:3000

Sin Docker, solo la API: `uvicorn servicio.main:app --reload` (también en http://127.0.0.1:8000).

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` con `(healthy)`. Si dice `starting`, espera unos segundos.
2. Abre http://127.0.0.1:8000/salud. Debe responder `"estado"`, `"modo"` (`real` o `simulado`), `"modelo"` (`configurado` o `sin clave`) y la colección con sus chunks. Nunca muestra la clave.
3. Abre http://127.0.0.1:8080, escribe "¿Qué observatorio de Vicuña acepta mascotas?" y pulsa Preguntar: debe aparecer una respuesta con `"estado"` y una lista `"fuentes"` (en modo real y con el corpus turístico indexado, `"ok"` con fuentes). En "La noche", elige un lugar y la fecha de hoy: debe mostrar la fase de la Luna y la nubosidad.
4. Verificadores (con `pip install -r requirements-dev.txt`):
   - `python verificar_dockerfile.py` y `python verificar_dockerfile.py interfaz/Dockerfile`: "8 de 8 reglas cumplidas" en cada uno.
   - `python buscar_secretos.py astroturismo/api:0.1`: "5 de 5 comprobaciones cumplidas".
   - `python verificar_stack.py`: levanta la composición, ejecuta la tabla de `casos.py` contra la API y la apaga; "7 de 7 comprobaciones cumplidas". En modo real gasta 2 embeddings y 2 llamadas a Gemini.
   - `python verificar_entrega.py`: "7 de 7 comprobaciones cumplidas". En un clon sin `docs/verificacion_cruzada.md` dan 5 de 7 (ENT-4 y ENT-6): pasan al registrar la verificación cruzada.

## Cómo detener

```
docker compose down
```

Detiene y elimina los contenedores y la red; deja las imágenes para la próxima vez. Para borrar también las imágenes: `docker compose down --rmi all`.

## Verificación cruzada

El registro de la revisión del despliegue está en `docs/verificacion_cruzada.md`.

## Gate 2: usar el asistente (desde un clon limpio)

Con el entorno instalado y `.env` listo, desde la raíz del repositorio:

```powershell
# 0. Revisar el entorno: paquetes, clave (sin imprimirla), .env ignorado e índice
python src/verificar_entorno.py

# 1. Pruebas (sin API ni cuota): incluye los 4 criterios no compensables del Gate 2
python -m pytest -q
python -m pytest src/test_gate2.py -v

# 2. Servicio en modo simulado (sin API): índice temporal y modelo falso
python src/servicio_rag.py --simulado

# 3. Indexar el corpus del repo (corpus/*.md, 19 chunks, unos 19 embeddings la primera vez)
python src/indexar_corpus.py

# 4. Consultar de verdad (1 embedding + 1 llamada a Gemini por pregunta)
python src/servicio_rag.py "¿Qué pasa si nadie aprueba mi reserva a tiempo?"
```

Salida esperada del paso 4: la colección usada, el estado (`ok`, `reconoce_limite`, `sin_cita`, `bloqueada` o `sin_contexto`), la respuesta y una línea `Fuentes: [1] archivo.md`. Las trazas quedan en `logs_rag.jsonl` (fuera de Git) con un `trace_id` por consulta, largo y huella de la pregunta y la respuesta, nunca su texto.

**Qué colección usa.** `servicio_rag.py` busca primero `astroturismo_real`, el corpus turístico (174 archivos .txt de Wikipedia, observatorios turísticos, documentos oficiales y fichas de oferentes de la Fundación Cielos de Chile). Ese corpus no está en el repositorio por licencias, así que en un clon limpio no existe y el servicio usa `astroturismo` (los 6 .md de `corpus/`). Para elegir una a mano: `--coleccion astroturismo`.

**Corpus turístico (solo en el PC del autor).** Se indexa con `python src/indexar_corpus.py --corpus "../../Corpus RAG astroturismo" --patron "*.txt" --coleccion astroturismo_real`. Antes de indexar, `auditar_corpus.py` revisa cada archivo (fecha de descarga, fuente, codificación, duplicados) y `limpieza_corpus.py` descarta chunks que no ayudan a responder (5067 a 3948 chunks el 27-11-2026, sin gastar embeddings). En Windows, si se redirige la salida a un archivo, usar `$env:PYTHONUTF8=1` antes del comando.

**Cómo cumple cada criterio no compensable** (`src/test_gate2.py`):

| Criterio | Cómo se cumple | Prueba |
|---|---|---|
| El pipeline corre de punta a punta | `servicio_rag.py` une índice persistido, recuperación, filtro de inyección, prompt aprobado, modelo y trazas | `test_1_servicio_corre_de_punta_a_punta`, `test_1b_clon_limpio_usa_la_coleccion_del_repo` |
| Las respuestas citan su fuente | La respuesta termina con `Fuentes: [n] archivo`; si el modelo no cita nada ni reconoce el límite, el estado es `sin_cita` y trae un aviso | `test_2_respuesta_trae_el_nombre_del_archivo`, `test_2b_sin_cita_no_queda_ok` |
| Logs sin contenido crudo | `logs_rag.jsonl` guarda largo y huella; `registros_latencia_costo.jsonl` guarda texto solo de las preguntas fijas de evaluación; `trazas_agente.jsonl` guarda largo y huella del mensaje del turista (las líneas viejas son las 4 conversaciones de demo del B23) | `test_3_trazas_del_servicio_sin_texto_crudo`, `test_3b_registros_versionados_sin_texto_libre`, `test_3c_jsonl_versionados_solo_traen_texto_de_preguntas_fijas` |
| La supervisión humana funciona | La acción de mayor riesgo, reservar cupos (R4 de la matriz), pasa por el `interrupt()` de `grafo_reserva.py`: solo se ejecuta si una persona aprueba con `True`. Una versión nueva del prompt solo se activa con el `interrupt()` de `grafo_supervision.py` | `test_4c_la_reserva_pasa_por_interrupt_y_solo_true_reserva`, `test_4_supervision_pausa_y_solo_una_persona_activa`, `test_4b_rechazo_mantiene_la_version` |

El filtro de inyección (`src/seguridad_rag.py`) corre en los tres flujos que llaman al modelo: el servicio (`logging_rag.procesar_consulta`), `recuperacion.responder` y `registro_rag`. La consulta que va al embedding agrega el vocabulario del corpus a palabras de turista ("silla de ruedas" → "movilidad reducida", "perro" → "mascotas"; `recuperacion.consulta_para_buscar`).

Antes de cada push: `python src/preflight.py` (revisa `.gitignore`, el índice, datos personales en los `.jsonl` versionados y la vigencia de las páginas de observatorios). La matriz de riesgos está en [`docs/matriz_riesgos.md`](docs/matriz_riesgos.md) el ensayo real del 27-11-2026 en [`docs/gate2_ensayo.md`](docs/gate2_ensayo.md) y la autoevaluación en [`docs/gate2_autoevaluacion.md`](docs/gate2_autoevaluacion.md).

## Cómo ejecutar

Desde la raíz del repositorio, con el entorno virtual activo:

| Qué hace | Comando |
|---|---|
| Prueba de conexión: una consulta de astroturismo con *system instruction* (muestra latencia y costo) | `python src/consumir_gemini.py` |
| Comparación de los tres modelos candidatos (latencia y respuestas) | `python src/comparar_modelos.py` |
| Prueba de consistencia del banco de prompts (3 intentos por prompt; guarda `prompts/registro_resultados.json`) | `python prompts/test_consistencia.py` |
| Ensayo de rate limit: 10 consultas seguidas con reintento y costo acumulado (Bloque 13; registro en [docs/registro_rate_limit.md](docs/registro_rate_limit.md)) | `python src/cliente.py` |
| Pipeline de texto: coincidencia de palabras antes y después de limpiar (guarda `src/registro_pipeline_texto.json`) | `python src/pipeline_texto.py` |
| Métricas de precisión, cobertura y F1 sobre 20 respuestas reales (guarda `src/resultados_metricas.json`; si se corta, al volver a correrlo retoma lo que falta) | `python src/metricas.py` |
| Revisión manual de 10 casos con la rúbrica del Bloque 17 (guarda `src/revision_manual.json`) | `python src/revision_manual.py` |
| Chain de tres pasos con LangChain: clasificar, redactar y revisar una consulta (3 llamadas al modelo, Bloque 18) | `python src/cadena_tres_pasos.py` |
| Enrutamiento condicional con manejo de errores: clasifica la consulta y la deriva a una de cinco rutas (2 llamadas por consulta, Bloques 19 y 20) | `python src/enrutamiento.py` |
| Agente con dos herramientas: fase lunar y nubosidad, con su traza de decisión (Bloque 21; la primera vez descarga `de421.bsp`, unos 17 MB, en `data/`) | `python src/agente_con_herramientas.py` |
| Primer embedding real con Gemini (Bloque 24, demo) | `python src/prueba_embeddings.py` |
| Chunking de tamaño fijo vs. recursivo, sin llamar a la API (Bloque 24) | `python src/comparar_chunking.py` |
| Indexa `corpus/` en Chroma (`vectorstore/`) y verifica la reconexión y una búsqueda (Bloque 24); reindexar solo embebe lo nuevo (Bloque 25) | `python src/indexar_corpus.py` |
| Recuperación con citas y respuesta (Bloque 26) | `python src/recuperacion.py` |
| Evaluación de la recuperación con k=3 y k=5 (Bloque 27; escribe `resultados_evaluacion.txt`). Con el corpus turístico usa 20 preguntas de turista/familia | `python src/evaluacion_recuperacion.py -k 3 5` · `--comparar-sinonimos` · `--casos app` |
| Latencia y costo por etapa del RAG (Bloque 28; escribe `registros_latencia_costo.jsonl`) | `python src/registro_rag.py` |
| Dataset de ejemplos para personalización, validado sin API (Bloque 29) | `python src/dataset_tuning.py` |
| Decisión de personalización con puntaje (Bloque 30; ver `docs/decision_personalizacion.md`) | `python src/decision.py` |
| Muestra de 20 respuestas reales para revisar formato (Bloque 30) y 6 del perfil turista/familia | `python src/muestra_formato.py --revisar` · `--confirmar` · `--confirmar --familia` |
| Logging con `trace_id`, consumo y filtro de inyección (Bloque 31) | `python src/logging_rag.py --demo` |
| Registro de versiones del prompt y aprobación humana con `interrupt()` (Bloque 32) | `python src/registro_prompts.py --listar` · `python src/grafo_supervision.py --demo` |
| Aprobación humana de la reserva con `interrupt()` (Gate 2, sin API) | `python src/grafo_reserva.py` |
| Matriz de riesgos (Bloque 32; escribe `docs/matriz_riesgos.md`) | `python src/matriz_riesgos.py --exportar` |
| **Servicio RAG completo (Gate 2)** | `python src/servicio_rag.py "pregunta"` · `--simulado` |
| Ficha de diseño funcional (Bloques 33 y 34; ver `docs/ficha_diseno_funcional.md`) | `python src/verificar_ficha_completa.py` · `python src/resumen_ficha.py` · `python src/presupuesto_alcance.py` |
| **Servicio HTTP con FastAPI (Bloque 35)**: `/consulta`, `/luna`, `/nubes` y `/salud`; documentación en http://127.0.0.1:8000/docs | `uvicorn servicio.main:app --reload` |
| Verifica el servicio contra los criterios CA-01 a CA-08 de la ficha (real: 2 embeddings + 2 llamadas a Gemini y 1 a Open-Meteo) | `python verificar_servicio.py` · `--simulado` (sin API) |
| **Imagen de Docker (Bloque 37)**: revisa el Dockerfile sin construirlo, construye la imagen y la verifica en un contenedor simulado (puerto 8099) | `python verificar_dockerfile.py` · `docker build -t astroturismo:0.1 .` · `python verificar_imagen.py astroturismo:0.1` |
| Tabla de casos válidos e inválidos (`casos.py`) contra el servicio en marcha (Bloque 36; real: 1 embedding + 1 llamada a Gemini y 2 a Open-Meteo) | `python cliente_externo.py` · `python registrar_pruebas.py` (escribe `docs/registro_pruebas.md`) |

Salida esperada de `consumir_gemini.py`: la respuesta del modelo, la latencia en segundos y el costo estimado en USD. Si la llave falta o es incorrecta, el programa lo informa con un mensaje claro.

### Pruebas unitarias

Las pruebas usan mocks (no llaman a la API ni gastan cuota) y viven en `src/`, junto al código que prueban, como indica el curso, salvo la tabla de casos de la API, que está en `tests/test_api.py` (Bloque 36). Son más de 500 (`src/test_*.py`, un archivo por módulo); la tabla resume las del Módulo 1 y `src/test_gate2.py` resume el Gate 2. Se corren desde la raíz del repositorio:

```powershell
python -m pytest -v
```

| Archivo | Qué prueba |
|---|---|
| `test_cliente.py` | Clasificación de errores HTTP, reintento con backoff, registro de costo y `consultar_modelo` |
| `test_pipeline_texto.py` | Limpieza, tokenización, bolsa de palabras y coincidencia |
| `test_metricas.py` | Precisión, cobertura, F1, casos vacíos, resumen, peores casos y los tres límites de la métrica (sinónimo, dato equivocado, negación) |
| `test_cadena_tres_pasos.py` | Que la chain llame tres veces al modelo (mock) y que la salida de cada paso llegue al siguiente |
| `test_enrutamiento.py` | Que cada categoría vaya a su ruta, que una categoría inesperada caiga en la ruta general, que la ruta reciba consulta y categoría, y la normalización de la clasificación |
| `test_agente_con_herramientas.py` | Agente (Bloque 21) con modelo simulado: lee la herramienta usada en `intermediate_steps`, encadena dos, no usa ninguna en una pregunta general, respeta `max_iterations`, y cada herramienta devuelve texto ante sus errores. No prueba la elección real del modelo: eso se revisa con la corrida real |
| `test_orquestacion.py` | Manejo de errores (Bloque 20): clasificación vacía, prompts distintos por ruta, fallback ante fallo del modelo y su registro en el log, fallo de la clasificación y flujo completo con una ruta caída |

`pytest.ini` limita la búsqueda a `src/` y `tests/` (`testpaths = src tests`). Así `pytest` no recolecta `prompts/test_consistencia.py`, que no es una prueba unitaria (llama a la API real). También funciona `cd src` y luego `python -m pytest -v` (solo las de `src/`).

## Estructura del repositorio

```
.
├── src/
│   ├── consumir_gemini.py     # Cliente de Gemini: arma, envía y valida peticiones
│   ├── comparar_modelos.py    # Mide latencia de los modelos candidatos
│   ├── cliente.py             # Cliente modular: reintento con backoff y registro de costo
│   ├── pipeline_texto.py      # Limpieza, tokenización y bolsa de palabras
│   ├── metricas.py            # Precisión, cobertura y F1 sobre las salidas del modelo
│   ├── casos_evaluacion.py    # 20 consultas con referencia escrita a mano
│   ├── revision_manual.py     # Rúbrica aplicada a mano a 10 casos (Bloque 17)
│   ├── cadena_tres_pasos.py   # Chain LangChain: clasificar, redactar, revisar (Bloque 18)
│   ├── enrutamiento.py        # Enrutamiento condicional con RunnableBranch y manejo de errores (Bloques 19 y 20)
│   ├── agente_con_herramientas.py  # Agente con fase lunar y nubosidad (Bloque 21)
│   ├── indexar_corpus.py      # Indexación del corpus en Chroma (Bloque 24)
│   ├── prueba_embeddings.py   # Primer embedding (Bloque 24, demo)
│   ├── comparar_chunking.py   # Fijo vs. recursivo (Bloque 24, demo)
│   ├── limpieza_corpus.py     # Descarta chunks que no ayudan a responder (27-11)
│   ├── auditar_corpus.py      # Revisa los .txt del corpus antes de indexar (27-11)
│   ├── recuperacion.py        # Recuperación con citas y tope de fichas de oferentes (Bloque 26)
│   ├── evaluacion_recuperacion.py  # Precisión y recall de la recuperación (Bloque 27)
│   ├── registro_rag.py        # Latencia y costo por etapa (Bloque 28)
│   ├── muestra_formato.py     # Muestras de respuestas reales (Bloque 30 y perfil familia)
│   ├── logging_rag.py         # Logging con trace_id y filtro de inyección (Bloque 31)
│   ├── registro_prompts.py    # Versiones del prompt con huella (Bloque 32)
│   ├── grafo_supervision.py   # Aprobación humana con interrupt() (Bloque 32)
│   ├── grafo_reserva.py       # Aprobación humana de la reserva con interrupt() (Gate 2)
│   ├── seguridad_rag.py       # Filtro de inyección compartido por los 3 flujos (Gate 2)
│   ├── matriz_riesgos.py      # Matriz de riesgos (Bloque 32)
│   ├── preflight.py           # Chequeo antes de cada push (Bloques 28 y 32)
│   ├── servicio_rag.py        # Servicio RAG completo (Gate 2)
│   ├── test_gate2.py          # Los 4 criterios no compensables del Gate 2
│   ├── verificar_entorno.py   # Revisa paquetes, clave, .gitignore e índice (Gate 2)
│   ├── presupuesto_alcance.py # Horas del MVP según el método del Bloque 33
│   ├── verificar_ficha.py     # Verifica las secciones 1 a 3 de la ficha (Bloque 33)
│   ├── ficha_datos.py         # Lee la ficha: RF, RNF, criterios e hitos (Bloque 34)
│   ├── resumen_ficha.py       # Cobertura de criterios y horas del plan (Bloque 34)
│   ├── verificar_ficha_completa.py  # Ficha completa y revisión del alcance (Bloque 34)
│   ├── test_servicio_api.py   # El servicio FastAPI: contrato, 422 y 503 (Bloque 35)
│   ├── test_cliente.py        # Pruebas unitarias (pytest)
│   ├── test_pipeline_texto.py
│   ├── test_metricas.py
│   ├── test_cadena_tres_pasos.py
│   ├── test_enrutamiento.py
│   ├── test_orquestacion.py
│   ├── test_agente_con_herramientas.py
│   ├── test_indexar_corpus.py
│   ├── registro_pipeline_texto.json   # (se genera al ejecutar pipeline_texto.py)
│   ├── resultados_metricas.json       # (se genera al ejecutar metricas.py)
│   └── revision_manual.json           # (se genera al ejecutar revision_manual.py)
├── servicio/                  # Servicio HTTP con FastAPI (Bloque 35)
│   ├── esquemas.py            # Contrato: modelos Pydantic con descripción en cada campo
│   ├── logica.py              # Funcionalidad sin HTTP; errores de entrada (422) y de servicio (503)
│   ├── errores.py             # Formato común de errores: codigo, mensaje y campos (Bloque 36)
│   └── main.py                # Endpoints con sus errores documentados
├── verificar_servicio.py      # Criterios de aceptación de la ficha contra el servicio (Bloque 35)
├── casos.py                   # Tabla de casos válidos e inválidos de la API (Bloque 36)
├── cliente_externo.py         # Ejecuta la tabla contra el servicio en marcha con httpx2 (Bloque 36)
├── registrar_pruebas.py       # Revisa la cobertura de la tabla y escribe docs/registro_pruebas.md (Bloque 36)
├── Dockerfile                 # Imagen del servicio: sin clave ni índice, usuario sin privilegios (Bloque 37)
├── .dockerignore              # Lo que no entra a la imagen: .env, .git, .venv, vectorstore, pruebas (Bloque 37)
├── verificar_dockerfile.py    # 8 reglas del Dockerfile sin construirlo (Bloque 37)
├── verificar_imagen.py        # Arranca la imagen, la prueba con casos.py y la elimina (Bloque 37)
├── data/                      # de421.bsp, las efemérides de la Luna (fuera de Git; solo .gitkeep)
├── compose.yaml               # La API y la interfaz juntas con un comando (Bloque 38)
├── .env.example               # Variables necesarias, sin valores secretos (Bloque 38)
├── interfaz/                  # Interfaz web mínima: main.py, Dockerfile, requirements.txt (Bloque 38)
├── buscar_secretos.py         # Secretos en archivos, git, .env.example e imagen (Bloque 38)
├── verificar_stack.py         # Levanta la composición, la prueba y la apaga (Bloque 38)
├── verificar_entrega.py       # Composición, README, verificación cruzada y secretos (Bloque 38)
├── prompts/
│   ├── banco.py               # Banco de prompts: system instruction + esquema JSON
│   ├── test_consistencia.py   # Ejecuta cada prompt varias veces y cuenta respuestas válidas
│   └── registro_resultados.json   # (se genera al ejecutar la prueba)
├── corpus/                   # 6 documentos .md sobre la app, fuente del RAG (Bloque 24)
├── vectorstore/              # (se genera con indexar_corpus.py; fuera de Git)
├── docs/
│   ├── decision-arquitectura.md   # Elección del modelo y su justificación
│   ├── limites_metrica.md         # Qué no puede medir el F1 (Bloque 17)
│   ├── registro_rate_limit.md     # Registro del ensayo de rate limit (Bloque 13)
│   ├── ficha_diseno_funcional.md  # Problema, requerimientos, arquitectura, criterios y plan (Bloques 33 y 34)
│   ├── diagrama_arquitectura.png  # Arquitectura de la solución final (Bloque 33)
│   ├── registro_pruebas.md        # (se genera con registrar_pruebas.py; Bloque 36)
│   ├── verificacion_cruzada.md    # Revisión del despliegue siguiendo solo el README (Bloque 38)
│   ├── diagrama_arquitectura_gate1.png  # Flujo de la miniaplicación del Gate 1 (Bloque 8)
│   └── Evidencia_conexion_Autenticada_Gemini.png
├── tests/
│   ├── test_api.py            # La tabla de casos.py desde dentro, con TestClient (Bloque 36)
│   ├── test_dockerfile.py     # Las reglas de verificar_dockerfile.py, sin Docker (Bloque 37)
│   └── test_secretos_entrega.py  # buscar_secretos, verificar_entrega y la interfaz (Bloque 38)
├── pytest.ini                 # Indica a pytest que las pruebas están en src/ y tests/
├── requirements.txt           # Dependencias del servicio, fijadas (las instala la imagen)
├── requirements-dev.txt       # requirements.txt + pytest (entorno local)
├── .env.example               # Plantilla de variables de entorno (sin secretos)
└── .gitignore
```

## Cómo funciona

El proyecto llama a la **API REST de Gemini con `requests`** (no usa el SDK `google-genai`, aunque esté listado en `requirements.txt` por el entorno del curso). Flujo:

```
consultar_modelo(pregunta, system_instruction)          ← cliente.py
   → armar_peticion → con_reintento(enviar_peticion) → extraer_texto → respuesta
                                │
                                └→ registrar_costo → calcular_costo (usageMetadata) → costo en USD
```

Funciones principales de `src/consumir_gemini.py`:

| Función | Responsabilidad |
|---|---|
| `armar_peticion(pregunta, modelo, system_instruction, response_schema)` | Construye la URL y el body. Lanza `ValueError` si la pregunta está vacía. Agrega `systemInstruction` y `generationConfig` (JSON + esquema) cuando se entregan. |
| `enviar_peticion(url, body)` | Hace el POST. Lanza `TimeoutError` ante timeout, falla de conexión, `429` o error `5xx` (fallas momentáneas, se pueden reintentar); `ValueError` ante llave inválida o sin permiso (`401`, `403` o `400 API_KEY_INVALID`); `RuntimeError` ante otro código distinto de 200 o respuesta que no es JSON. |
| `extraer_texto(datos)` | Obtiene el texto de la respuesta del modelo. Lanza `RuntimeError` si no tiene el formato esperado. |
| `parsear_respuesta_json(texto, claves_requeridas)` | Quita las vallas \`\`\`json, hace `json.loads`, exige que sea un objeto y que tenga las claves esperadas. Lanza `ValueError` si no cumple. La usa `prompts/test_consistencia.py`. |
| `calcular_costo(datos, precio_entrada, precio_salida)` | Estima el costo en USD con `usageMetadata` (tokens de entrada, salida y de razonamiento). |
| `obtener_dato_de_prueba(...)` | Función de demostración: envía, mide latencia, imprime costo. |

Funciones de `src/cliente.py` (Bloques 12 y 13):

| Función | Responsabilidad |
|---|---|
| `con_reintento(funcion, intentos=3, espera_base=2, espera_maxima=30)` | Reintenta solo ante `TimeoutError`, con backoff exponencial (2, 4, 8 s…, con techo de 30 s) y un jitter de hasta 10 %. Los demás errores pasan sin reintentar. |
| `registrar_costo(respuesta)` | Calcula el costo de la operación con los precios de `gemini-3.5-flash-lite` y lo suma a `costo_total_sesion`. |
| `consultar_modelo(pregunta, system_instruction="")` | Punto de entrada del cliente. Si se agotan los reintentos lanza `RuntimeError`; registra el costo solo tras una respuesta exitosa. |

**Criterio de errores:** `ValueError` = el contenido o la credencial están mal (no tiene sentido reintentar); `TimeoutError` = falla momentánea del proveedor (se reintenta); `RuntimeError` = falló la comunicación de forma definitiva. Así cada capa sabe qué hacer en cada caso.

### Pipeline de texto, métricas y sus límites (Bloques 15 a 17)

- `src/pipeline_texto.py`: `limpiar_texto` (minúsculas, sin puntuación, conserva tildes, ñ y números; `TypeError` si no recibe texto), `tokenizar`, `procesar_texto` (los dos pasos juntos), `vectorizar` (bolsa de palabras con `Counter`) y `calcular_coincidencia`.
- `src/metricas.py`: `calcular_precision_cobertura_f1` (cuenta repeticiones con la intersección de `Counter`; devuelve 0.0 si algún texto está vacío), `calcular_metricas`, `resumir_metricas` (promedios) `peores_casos` (ordena por F1 ascendente) y `muestra_para_revisar` (los 5 F1 más bajos y los 5 más altos, sin repetir).

Último ensayo guardado en `src/resultados_metricas.json` (30-10-2026, 20 consultas de astroturismo de `src/casos_evaluacion.py`): precisión 0.56, cobertura 0.57, F1 promedio 0.55. La revisión manual de 10 casos (`src/revision_manual.py`) encontró un falso positivo: una fecha de eclipse equivocada con F1 0.73. Los límites de la métrica y cuándo revisar a mano están en [`docs/limites_metrica.md`](docs/limites_metrica.md).

### Chain de tres pasos con LangChain (Bloque 18)

`src/cadena_tres_pasos.py` encadena con el operador `|` tres llamadas al modelo, cada una con su propio `PromptTemplate`:

1. **Clasificar** la consulta del turista (`lugar`, `evento`, `equipo` o `logistica`). La categoría se reutilizará en el enrutamiento condicional del Bloque 19.
2. **Redactar** una respuesta breve enfocada en esa categoría.
3. **Revisar** el borrador contra la consulta original: quita fechas, cifras o nombres propios que no aparezcan en ella (el problema que mostró el Bloque 17 con la fecha del eclipse).

`construir_cadena(modelo)` recibe el modelo por parámetro y devuelve la chain sin ejecutarla, así las pruebas lo reemplazan por un mock. Cada salida se convierte en texto con `StrOutputParser`, como en las lecciones. Los pasos 2 y 3 necesitan la consulta original además de la salida del paso anterior; `RunnablePassthrough.assign` (Bloque 19) agrega la clave nueva sin perder las anteriores. Unir dos diccionarios con `|` no sirve porque Python los mezcla en uno. `temperature` no se pasa: `gemini-3.5-flash-lite` la ignora y Google la elimina en los modelos nuevos. Esta chain no usa los reintentos de `cliente.py`: ante un 429 del nivel gratuito falla.

### Enrutamiento condicional (Bloque 19)

`src/enrutamiento.py` clasifica la consulta (`construir_paso_clasificacion`) y la deriva con `RunnableBranch` a una de cinco rutas, cada una con su propio prompt: `lugar`, `evento`, `equipo`, `logistica` y una ruta general por defecto para categorías inesperadas. `RunnablePassthrough.assign(categoria=...)` agrega la categoría sin perder la consulta. El modelo y el clasificador llegan por parámetro, así las pruebas fuerzan cada ruta con un clasificador falso. Hace 2 llamadas por consulta.

**Desviaciones del curso:** el modelo es `MODELO` (`gemini-3.5-flash-lite`) y no el del texto; el modelo se crea solo al ejecutar el script (no al importarlo, para que las pruebas no pidan la llave); la normalización quita también el punto final (`strip(".")`), porque `strip().lower()` dejaba `"equipo."` sin coincidir con ninguna ruta.

### Manejo de errores por paso (Bloque 20)

`src/enrutamiento.py` protege el flujo en dos capas:

1. **`construir_ruta_segura(ruta)`:** cada una de las cinco rutas lleva `with_fallbacks`. Si el modelo falla en esa ruta, responde un mensaje de respaldo y el resto del flujo sigue.
2. **`procesar_consulta_segura(cadena, consulta)`:** `try/except` alrededor de `.invoke()`. Cubre lo que ningún fallback de ruta alcanza, por ejemplo un fallo del paso de clasificación, que ocurre antes de elegir la ruta.

Ambas registran el error con `logging` (nivel `WARNING`). Además, `procesar_consulta_segura` pasa el callback `CapturadorError` (`on_chain_error`), que deja en el log el tipo de error de cualquier paso, incluida la clasificación, antes de que un fallback lo tape. Al ejecutar el script, el log se escribe con fecha en `error.log` (fuera de Git por la regla `*.log`); `basicConfig` se activa solo en el `__main__`. `src/test_orquestacion.py` cubre el checklist del Bloque 20: una prueba por fila, con fallos simulados.

**Desviaciones del curso:** (1) `exception_key="error"` en `with_fallbacks`: el respaldo recibe la excepción real y la registra con su traceback; sin eso el mensaje de respaldo ocultaría la causa. (2) `timeout=30` en el modelo del `__main__`: `with_fallbacks` solo reacciona a excepciones, no a esperas largas, y el `timeout` convierte una demora en excepción. (3) `logger.exception` en lugar de `print`, como recomienda la lección. (4) Sin modelo secundario como fallback: usaría la misma llave y la misma cuota, así que no ayuda ante un 429. (5) Nombres adaptados al proyecto: `consulta` en vez de `mensaje`, y las rutas de astroturismo en vez de `cadena_queja`. Un `except Exception` general puede ocultar errores de programación: por eso siempre se registra.

### Agente con herramientas (Bloque 21)

`src/agente_con_herramientas.py` arma un agente con `create_tool_calling_agent` y `AgentExecutor`. El modelo decide en cada vuelta si llama a una herramienta o responde:

- `consultar_fase_lunar(fecha)`: calcula con Skyfield el porcentaje iluminado de la Luna.
- `pronosticar_nubes(lugar, fecha)`: consulta la nubosidad nocturna en Open-Meteo (datos CC BY 4.0, uso no comercial, sin API key).

Las dos devuelven siempre `str` y capturan sus errores, para que el agente reciba una observación y no se caiga. Con `return_intermediate_steps=True` se puede leer qué herramienta eligió y con qué argumentos. Cada vuelta es una llamada al modelo: una consulta con una herramienta gasta al menos 2 y una con dos, al menos 3. Estas llamadas pasan por LangChain, así que no quedan en `registrar_costo`.

**Desviaciones del curso:** (1) `gemini-3.5-flash-lite` (`MODELO`) en vez de `gemini-3.8-flash` o `gemini-2.0-flash`; el curso usa uno distinto en cada lección. (2) `consulta` en vez de `entrada`, para reutilizar `procesar_consulta_segura` y su `CapturadorError`. (3) `max_iterations=5` en vez de 15, para acotar el gasto de cuota. (4) La fecha de hoy va en el prompt, porque sin ella el modelo no puede resolver "esta noche". (5) Sin herramienta `calcular`: el curso usa `eval()`, que con sus caracteres permitidos aún deja pasar `9**9**9`. (6) `extraer_texto_final`, porque `flash-lite` entrega la respuesta como lista de bloques. Los lugares son 5 destinos escritos a mano, tomados de `lugares.csv`.

### Indexación del corpus (Bloque 24)

`src/indexar_corpus.py` parte los 6 documentos de `corpus/` con `RecursiveCharacterTextSplitter` (300 caracteres, 50 de solape: cada párrafo trae una idea), calcula un embedding por chunk con `gemini-embedding-001` y los guarda en Chroma (`vectorstore/`, colección `astroturismo`). Cada chunk lleva la metadata `fuente` (nombre del archivo) para que la respuesta pueda citarla más adelante. Se indexa una sola vez: las consultas se reconectan con `conectar()` y no recalculan nada. `vectorstore/` no se versiona porque se regenera con el script.

**Desviaciones del curso:** (1) Antes de indexar se borra la colección y se usan ids fijos (`archivo-n`): con el ejemplo del curso, correr el script dos veces duplica los chunks y `count()` deja de coincidir. (2) Los documentos tienen de 600 a 750 caracteres, para que el chunking parta de verdad (el ejemplo del curso usa textos más cortos que `chunk_size`, que no se parten). (3) Después de indexar, el script hace una búsqueda de prueba (`similarity_search`, k=2), como en el código de la profesora. (4) `comparar_chunking.py` no se llama `test_*.py` para que pytest no lo ejecute.

### Banco de prompts (Bloque 10)

`prompts/banco.py` define tres prompts para la miniaplicación. Cada uno trae una *system instruction* estable, un ejemplo de usuario, las claves esperadas y un `responseSchema`:

| Prompt | Entrada | Salida JSON |
|---|---|---|
| `clasificar_consulta` | Consulta del turista | `categoria` (observacion / clima / logistica / otro), `confianza` (0–1) |
| `extraer_datos_consulta` | Consulta con lugar y fecha | `lugar`, `fecha`, `interes` |
| `resumir_texto` | Texto informativo | `resumen`, `palabras_clave` |

`prompts/test_consistencia.py` ejecuta cada prompt 3 veces y registra cuántas respuestas son JSON válido con las claves esperadas. Un prompt con menos de 2/3 debe ajustarse y volver a medirse.

**Resultados de la última medición** (22-10-2026, `gemini-3.5-flash-lite`, 3 intentos por prompt, sin errores):

| Prompt | Válidas |
|---|---|
| `clasificar_consulta` | 3/3 |
| `extraer_datos_consulta` | 3/3 |
| `resumir_texto` | 3/3 |

El detalle queda en `prompts/registro_resultados.json`. Con 3 intentos la medida es una primera evidencia, no una garantía: conviene repetirla al cambiar un prompt o el modelo.

La medición se repitió el **24-10-2026** en una instalación limpia (ver [Registro de ensayo de instalación limpia](#registro-de-ensayo-de-instalación-limpia)) y dio el mismo resultado: 3/3 en los tres prompts, 9/9 en total.

## Decisión de modelo

Se eligió **`gemini-3.5-flash-lite`** frente a `gemini-3.1-flash-lite` y `gemini-3.8-flash` (medición del 20-10-2026):

| Modelo | Latencia promedio | Calidad (0–6) | Observación |
|---|---|---|---|
| `gemini-3.1-flash-lite` | 7,01 s | 4/6 | Error 503 en una corrida; retiro anunciado el 07-05-2027 |
| **`gemini-3.5-flash-lite`** | **1,51 s** | 3/6 | Sin errores; el más rápido y estable |
| `gemini-3.8-flash` | 15,65 s | no evaluable | Error 429 en el nivel gratuito |

Prima la latencia (demo en vivo). La limitación conocida es la calidad (inventa datos en algunas preguntas), que se compensará en el Gate 2 con herramientas y RAG. Detalle completo, tarifas y fuentes en [`docs/decision-arquitectura.md`](docs/decision-arquitectura.md).

## Seguridad

- La llave vive solo en `.env` (excluido por `.gitignore`); el código la lee con `python-dotenv`.
- `.env.example` contiene únicamente un valor de ejemplo.
- Nunca se imprime ni se registra la llave. Si se expone por error, hay que revocarla en Google AI Studio y crear otra.
- El cliente maneja `timeout`, errores de conexión y códigos HTTP no exitosos con mensajes que no incluyen la URL (la URL contiene la llave).

## Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `Bind for 127.0.0.1:8000 failed: port is already allocated` o `address already in use` | Otro programa usa el puerto (por ejemplo `uvicorn` o un contenedor anterior) | Detenlo, o cambia el número de la izquierda en `ports` de `compose.yaml` (por ejemplo `"127.0.0.1:8001:8000"`) |
| `failed to connect to the docker API` | Docker Desktop no está abierto | Ábrelo, espera "Engine running" y repite |
| `/salud` dice `"modelo": "sin clave"` | `GEMINI_API_KEY` vacía en `.env`, o cambiaste `.env` con los contenedores en marcha | Completa `.env` y recrea con `docker compose up -d` (las variables se fijan al crear el contenedor) |
| `/salud` dice `"estado": "sin_indice"` y `/consulta` responde 503 | No hay índice en `vectorstore/` | `python src/indexar_corpus.py`, o usa `SERVICIO_SIMULADO=1` |
| `/salud` dice `"modelo": "configurado"` aunque `.env` tiene la clave vacía | La variable está definida en la terminal, y Compose le da prioridad | Ciérrala (`Remove-Item Env:GEMINI_API_KEY` en PowerShell) o abre una terminal nueva |
| En Linux, `/consulta` falla al abrir el índice | `vectorstore/` pertenece a tu usuario y el contenedor corre como el usuario 10001 | `sudo chown -R 10001 vectorstore` (en Docker Desktop para Windows y macOS no hace falta) |
| La interfaz responde 502 `api_no_disponible` | La API no está corriendo | Mira `docker compose logs api` |
| `docker compose up` falla con `requirements.txt: not found` | Falta un archivo en el clon | Revisa `git status --short` y sube lo que falte |
| `Activate.ps1 no se puede cargar porque la ejecución de scripts está deshabilitada` | Política de ejecución de PowerShell | Ejecutar `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` y volver a activar el `.venv` |
| `ModuleNotFoundError: No module named 'dotenv'` | Entorno sin dependencias | Activar `.venv` y ejecutar `pip install -r requirements-dev.txt` |
| Mensaje de llave no encontrada | Falta `.env` o la variable | Copiar `.env.example` a `.env` y poner `GEMINI_API_KEY` |
| `Status Code: 400` | Petición mal formada (p. ej. `system_instruction` en vez de `systemInstruction`) | Revisar los nombres de campo en camelCase |
| `Credencial inválida o sin permiso` | Llave inválida o sin permisos (`401`, `403` o `400 API_KEY_INVALID`) | Generar una nueva llave en AI Studio |
| `HTTP 429: <mensaje de Google>` | `429`: límite del nivel gratuito (el mensaje dice si es cuota por minuto o diaria) | Esperar; `consultar_modelo` (`cliente.py`) reintenta con backoff |
| `El proveedor del servicio no pudo procesar la peticion` | `5xx`: servicio saturado | `consultar_modelo` reintenta solo; si se agotan los intentos, probar más tarde |
| `La respuesta no es un JSON válido` | El servicio devolvió algo que no es JSON | Reintentar en unos segundos |
| `La respuesta del modelo no es JSON válido` | El modelo devolvió texto libre en vez del JSON pedido | Revisar la system instruction y el `responseSchema` |
| `ModuleNotFoundError: No module named 'cliente'` al correr `pytest` | Se ejecutó desde una carpeta que no es la raíz del repositorio ni `src/` | Volver a la raíz y correr `python -m pytest -v` |

## Pruebas de reproducción del entorno

El Gate 1 tiene cuatro condiciones no compensables. Tres de ellas se demuestran reproduciendo el proyecto desde cero: que el código corra contra la API real, que el entorno se pueda reconstruir solo con `requirements.txt`, y que las credenciales nunca hayan salido de `.env`. Esta sección registra esas pruebas. La cuarta condición, el repositorio accesible, se cumple porque el repositorio es público.

### 1. Código ejecutable contra la API real

Ejecutado el 24-10-2026 sobre el clon limpio, con una llave real en `.env` y sin tocar el código:

| Comando | Resultado |
|---|---|
| `python src/consumir_gemini.py` | Sin `Traceback`. Respondió las dos pruebas con latencias de 1,09 s y 0,99 s y costos de 0,000038 y 0,000069 USD. La salida estructurada se parseó como `dict` con las claves esperadas: `{'categoria': 'observacion', 'confianza': 0.95}`. Recorre `armar_peticion` → `enviar_peticion` → `extraer_texto` → `parsear_respuesta_json` de punta a punta. |
| `python prompts/test_consistencia.py` | 9/9 respuestas válidas (3/3 en cada prompt), sin errores. Regeneró `prompts/registro_resultados.json`. |
| `python src/comparar_modelos.py` | Midió `gemini-3.1-flash-lite` (5,90 s) y `gemini-3.5-flash-lite` (1,03 s). `gemini-3.8-flash` devolvió `503`; el reintento con backoff (1, 2, 4 y 8 s) actuó como está documentado y el script terminó sin caerse. |

### 2. Entorno reproducible

- `requirements.txt` se generó con `pip freeze`. Para comprobar que está completo, se instaló en un entorno virtual nuevo y se comparó `pip freeze` de ese entorno con el archivo: son **idénticos** (26 paquetes con versión fijada).
- El ensayo de instalación limpia se hizo en una carpeta nueva, sin el proyecto ni dependencias instaladas de antes, siguiendo solo este README.

### Registro de ensayo de instalación limpia

- **Fecha:** 24-10-2026 (Linux, Python 3.13.17, carpeta nueva clonada desde GitHub, siguiendo exactamente [Instalación (desde cero)](#instalación-desde-cero) y [Cómo ejecutar](#cómo-ejecutar)).
- **Encontrado:** la instalación funcionó tal como está escrita. En un ensayo previo sin llave válida, un error de llave solo mostraba `Status Code: 400`, aunque el README promete un mensaje claro.
- **Corregido:** `src/consumir_gemini.py` ahora indica claramente si la llave falta o no es válida.
- **Resultado tras la corrección:** exitoso. Las 26 dependencias se instalaron sin conflictos y los tres comandos corrieron con llamadas reales a la API (ver la tabla del punto 1).

| Fecha | Entorno | Quién | Resultado |
|---|---|---|---|
| 24-10-2026 | Windows, PowerShell, carpeta nueva | Germán Spuler, clonando desde GitHub | Exitoso, sin incidencias |

### 3. Credenciales protegidas

Verificado el 24-10-2026 sobre el clon del repositorio:

| Comprobación | Comando | Resultado |
|---|---|---|
| `.env` está ignorado | revisar `.gitignore` | Contiene la línea `.env` |
| Existe la plantilla sin secretos | revisar `.env.example` | Solo trae `GEMINI_API_KEY=tu_llave_aqui_como_ejemplo` |
| `.env` no queda para subir | `git status` | Con `.env` creado, no aparece |
| `.env` nunca se subió | `git log --all --oneline -- .env` | Sin resultados |
| No hay llaves en el historial | búsqueda de `AIza` en `git log -p --all` | 0 coincidencias |

### Observaciones

- El `503` de `gemini-3.8-flash` confirma que ese modelo es inestable en el nivel gratuito, igual que en la medición del 20-10-2026 (ahí fue `429`). La tabla de [Decisión de modelo](#decisión-de-modelo) ya lo refleja.
- Las latencias de este ensayo son menores que las del 20-10-2026 (1,03 s frente a 1,51 s para el modelo elegido). Dependen de la red y de la carga del servicio; lo que sostiene la decisión es que el orden entre los modelos se mantiene.

## Hoja de ruta

| Etapa | Contenido | Estado |
|---|---|---|
| Gate 1 | Conexión autenticada, JSON validado, banco de prompts, decisión de modelo, README | Entregado (22-10-2026) |
| Módulo 2 | Cliente modular con reintentos y backoff, costo por operación, pruebas unitarias, pipeline de texto y métricas; agente con herramientas; RAG, logging y gobernanza | Completado |
| Gate 2 | Servicio RAG único con citas, trazas sin texto crudo, supervisión humana de la reserva y del prompt, y matriz de riesgos | Integrado en el código (27-11-2026) |
| Gate 3 | Aplicación completa | Planificado |

## Reglas del programa

- Ningún secreto va en el código ni en archivos versionados.
- Cada proyecto tiene su propio entorno virtual.
- Todo el trabajo se entrega en un repositorio de GitHub.
