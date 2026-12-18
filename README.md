# StarOut

**Tu asistente de astroturismo en Chile.** StarOut ayuda a familias y turistas a planificar una noche de observación del cielo en el norte de Chile. Responde preguntas sobre observatorios y tours turísticos citando sus fuentes (RAG sobre un corpus de astroturismo), calcula la fase de la Luna y consulta la nubosidad pronosticada para una noche y un lugar.

La solución se compone de una API REST con FastAPI, una interfaz web mínima y un front web en React, y se levanta con Docker Compose. El modelo generativo y los embeddings son de Google Gemini.

**Video de demostración (2 minutos, sin audio):** [docs/video/demo.mp4](docs/video/demo.mp4). Muestra la solución levantada con Docker, una consulta de punta a punta, un ataque de inyección de prompt bloqueado y el registro de observabilidad. Qué se ve en cada minuto: [docs/video/LEEME.md](docs/video/LEEME.md).

---

## Contenido

1. [Problema y alcance](#problema-y-alcance)
2. [Arquitectura](#arquitectura)
3. [Requisitos](#requisitos)
4. [Instalación](#instalación)
5. [Configuración](#configuración)
6. [Cómo arrancar](#cómo-arrancar)
7. [Cómo comprobar que funciona](#cómo-comprobar-que-funciona)
8. [Cómo detener](#cómo-detener)
9. [API](#api)
10. [RAG, herramientas y seguridad](#rag-herramientas-y-seguridad)
11. [Pruebas y evidencia](#pruebas-y-evidencia)
12. [Estructura del repositorio](#estructura-del-repositorio)
13. [Decisiones de diseño](#decisiones-de-diseño)
14. [Limitaciones conocidas](#limitaciones-conocidas)
15. [Problemas frecuentes](#problemas-frecuentes)
16. [Uso de IA en el desarrollo](#uso-de-ia-en-el-desarrollo)
17. [Estado del proyecto](#estado-del-proyecto)

---

## Problema y alcance

**Usuario:** familias y turistas que planifican una salida a observar el cielo en el norte de Chile (Valle del Elqui, Combarbalá, San Pedro de Atacama), sobre todo con tours y observatorios turísticos.

**Problema:** para decidir una noche hoy hay que revisar a mano tres o cuatro fuentes distintas: el calendario lunar, el pronóstico de nubosidad y las condiciones de cada observatorio (edad mínima de los niños, mascotas, accesibilidad, precio, anticipación de la reserva). Planificar una salida toma de 20 a 30 minutos.

**Qué entrega la solución:**

| Requerimiento | Prioridad | Estado |
|---|---|---|
| RF-01 Pregunta de texto a un endpoint y respuesta en JSON | Imprescindible | Hecho (`POST /consulta`) |
| RF-02 Cada respuesta nombra el lugar y cita el documento del corpus | Imprescindible | Hecho (citas `[n]` validadas) |
| RF-03 Fase e iluminación de la Luna para una noche | Imprescindible | Hecho (`GET /luna`) |
| RF-04 Nubosidad pronosticada para un lugar y una noche | Imprescindible | Hecho (`GET /nubes`) |
| RF-05 Se levanta con un solo comando en contenedores | Imprescindible | Hecho (`docker compose up`) |
| RF-06 Reserva simulada con aprobación humana | Deseable | Hecho (`src/grafo_reserva.py`) |
| RF-10 Qué planetas y lluvias de meteoros se ven esta noche | Deseable | No implementado |
| RF-07 a RF-09 Mapa, pago real, avisos por WhatsApp | Fuera de alcance | — |

**Requerimientos no funcionales:** respuesta en menos de 12 s en 9 de cada 10 consultas (RNF-01); la traza de eventos sin el texto de la pregunta ni de la respuesta (RNF-02; `consultas.jsonl`, fuera de git, sí guarda la pregunta por el requisito R12 del Gate 3); arranque desde cero siguiendo solo este README en menos de 10 minutos (RNF-03); recall@3 de al menos 0,85 en las preguntas de turista (RNF-04).

El detalle completo, con criterios de aceptación y plan por hitos, está en [`docs/ficha_diseno_funcional.md`](docs/ficha_diseno_funcional.md).

## Arquitectura

![Diagrama de arquitectura](docs/diagrama_arquitectura.png)

**Servicios (definidos en `compose.yaml`):**

| Servicio | Puerto | Qué es | Código |
|---|---|---|---|
| `api` | 127.0.0.1:8000 | API REST con FastAPI: consultas RAG, Luna y nubes | `servicio/`, `src/`, `Dockerfile` |
| `interfaz` | 127.0.0.1:8080 | Interfaz web mínima que solo habla con la API | `interfaz/main.py`, `interfaz/Dockerfile` |
| `web` | 127.0.0.1:3000 | Front web en React (Vite) servido con nginx; reenvía `/preguntar` y `/noche` a la interfaz | `frontend/` |

`interfaz` espera a que `api` esté sana y `web` espera a `interfaz` (`depends_on` con `service_healthy`).

**Diagrama de flujo de una consulta** (se regenera con `python docs/generar_diagrama_flujo.py`):

![Diagrama de flujo de una consulta](docs/diagrama_flujo_consulta.png)

**Camino de una pregunta, con los archivos:**

```
Navegador ─► web (React, :3000) ─► interfaz (:8080) ─► API  POST /consulta (:8000)
                                                          │
   servicio/main.py ─► servicio/logica.py ─► src/servicio_rag.py
                                                          │
   1. Filtro de inyección ............ src/seguridad_rag.py   (bloquea sin llamar al modelo)
   2. Búsqueda en el índice .......... src/recuperacion.py    (Chroma, gemini-embedding-001, k=3)
   3. Prompt aprobado ................ src/registro_prompts.py (versión activa con aprobación humana)
   4. Generación ..................... gemini-3.5-flash-lite
   5. Validación de citas y estado ... src/recuperacion.py    (descarta citas inventadas)
   6. Traza sin texto crudo .......... src/logging_rag.py     (trace_id, largos y huellas)
                                                          │
                              JSON: respuesta, fuentes, estado, trace_id
```

Las rutas `/luna` y `/nubes` usan `src/agente_con_herramientas.py`: la Luna se calcula con Skyfield y las efemérides `data/de421.bsp`; la nubosidad se pide a Open-Meteo.

**Capas de la API:**

| Archivo | Responsabilidad |
|---|---|
| `servicio/main.py` | Define las rutas y su documentación |
| `servicio/esquemas.py` | Contratos de entrada y salida (Pydantic) |
| `servicio/logica.py` | Une la API con el motor RAG y las herramientas; carga el índice una vez |
| `servicio/errores.py` | Un solo formato de error para todas las rutas |
| `servicio/config.py` | Lee las variables de entorno |

## Requisitos

- Docker con Compose (Docker Desktop en Windows y macOS). Comprueba con `docker compose version` y `docker ps`, que no debe dar error de conexión.
- Los puertos 8000 (API), 8080 (interfaz) y 3000 (front web) libres.
- Para desarrollar y ejecutar las pruebas: Python 3.10 o superior (desarrollado con 3.13) y Git.
- Opcional: una clave de API de Gemini (gratuita en [Google AI Studio](https://aistudio.google.com/apikey)). Sin clave, la solución funciona en modo simulado.

## Instalación

Comandos para Windows (PowerShell); entre paréntesis, el equivalente en Linux y macOS.

```powershell
# 1. Clonar el repositorio
git clone https://github.com/D3mostro/ProyectoIA.git
cd ProyectoIA

# 2. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\Activate.ps1          # (source .venv/bin/activate)

# 3. Instalar dependencias (servicio y pruebas; la imagen de Docker usa solo requirements.txt)
pip install -r requirements-dev.txt

# 4. Crear el archivo de configuración
copy .env.example .env              # (cp .env.example .env)
```

Completa `.env` como indica [Configuración](#configuración). Sin clave de Gemini, usa `SERVICIO_SIMULADO=1`. El archivo `.env` está en `.gitignore` y `.dockerignore`: nunca se sube al repositorio ni entra a la imagen.

## Configuración

Todas las variables van en `.env`, en la raíz (copia de `.env.example`). Docker Compose lo lee solo.

| Variable | Tipo | Qué hace |
|---|---|---|
| `GEMINI_API_KEY` | Secreto | Clave para embeddings y modelo. Vacía: el servicio arranca, `/salud` dice `"modelo": "sin clave"` y `/consulta` responde 503 |
| `ENTORNO` | Configuración | `desarrollo` o `produccion` (por omisión, `desarrollo`) |
| `SERVICIO_SIMULADO` | Configuración | `1`: modo simulado, sin Gemini ni cuota (índice y modelo falsos). `0`: modo real, necesita la clave y el índice |

**Índice vectorial.** En modo real, la API lee el índice de Chroma en `vectorstore/`, que se monta como volumen (no viaja en la imagen). En un clon limpio no existe: `python src/indexar_corpus.py` crea uno con los 6 documentos de `corpus/` (19 fragmentos, unos 19 embeddings). El corpus turístico completo no se publica (ver [Limitaciones conocidas](#limitaciones-conocidas)). En Linux el contenedor corre como el usuario 10001: crea la carpeta antes (`mkdir vectorstore`) y dale permisos (`chmod -R a+rwX vectorstore`).

**Prioridad de variables.** Si una variable también está definida en la terminal, Compose usa la de la terminal y no la de `.env`. `/salud` muestra si hay clave sin revelarla.

## Cómo arrancar

Desde la raíz del repositorio, con Docker abierto y `.env` listo:

```
docker compose up -d --build
```

La primera vez construye las tres imágenes (varios minutos). Al terminar:

- API y documentación interactiva: http://127.0.0.1:8000/docs
- Interfaz web mínima: http://127.0.0.1:8080
- Front web en React: http://127.0.0.1:3000

Solo la API, sin Docker: `uvicorn servicio.main:app --reload`.

## Cómo comprobar que funciona

1. `docker compose ps`: `api` e `interfaz` deben decir `(healthy)`.
2. http://127.0.0.1:8000/salud responde `estado`, `modo`, `modelo`, la colección y sus fragmentos. Nunca muestra la clave.
3. En http://127.0.0.1:3000 (o :8080) pregunta "¿Qué observatorio de Vicuña acepta mascotas?": aparece una respuesta con `estado` y `fuentes`. En "La noche", elige un lugar y la fecha de hoy: muestra la fase de la Luna y la nubosidad.
4. Verificadores automáticos:

| Comando | Qué comprueba | Resultado esperado |
|---|---|---|
| `python verificar_servicio.py --simulado` | Criterios de aceptación de la API, sin gastar cuota | Todos PASA |
| `python verificar_dockerfile.py` | Reglas del Dockerfile sin construirlo (también `interfaz/Dockerfile`) | 8 de 8 |
| `python buscar_secretos.py astroturismo/api:0.1` | Sin claves en el repositorio, `.env` fuera de Git y de la imagen | 5 de 5 |
| `python verificar_stack.py` | Levanta la composición, ejecuta `casos.py` contra la API y la apaga | 7 de 7 |
| `python verificar_entrega.py` | Composición, README, variables, puertos y verificación cruzada | 7 de 7 |

## Cómo detener

```
docker compose down
```

Detiene y elimina contenedores y red; conserva las imágenes. Para borrarlas también: `docker compose down --rmi all`.

## API

Documentación interactiva generada por FastAPI en http://127.0.0.1:8000/docs.

| Método y ruta | Entrada | Respuesta | Errores |
|---|---|---|---|
| `GET /salud` | — | `estado` (`ok`, `sin_indice`), `modo`, `coleccion`, `chunks`, `entorno`, `modelo` | — |
| `POST /consulta` | JSON `{"pregunta": "..."}` (3 a 500 caracteres) | `respuesta`, `fuentes`, `estado`, `trace_id`, `prompt_huella`, `segundos` | 422, 503 |
| `GET /luna?fecha=AAAA-MM-DD` | fecha de la noche | `fecha`, `fase`, `porcentaje_iluminado`, `fuente` | 422, 503 |
| `GET /nubes?lugar=...&fecha=AAAA-MM-DD` | lugar disponible y fecha dentro de 16 días | `lugar`, `fecha`, `nubosidad` (promedio 21:00 a 23:59), `fuente` | 404, 422, 503 |

**Estados de `/consulta`:** `ok` (cita fuentes), `reconoce_limite` (dice que el contexto no alcanza), `sin_cita` (no cita ni reconoce el límite: revisar), `bloqueada` (la pregunta traía instrucciones), `saludo` (el mensaje era solo un saludo, como "hola": responde con un texto fijo sin buscar ni llamar al modelo), `sin_contexto` (no se recuperó nada confiable).

**Lugares de `/nubes`:** Vicuña, Pisco Elqui, Combarbalá, Ovalle y San Pedro de Atacama. Otro lugar responde 404.

**Formato de error** (igual en todas las rutas, sin repetir el valor recibido):

```json
{"codigo": "entrada_invalida", "mensaje": "Qué salió mal y qué hacer.", "campos": [{"campo": "pregunta", "problema": "..."}]}
```

Códigos: `entrada_invalida` (422), `no_encontrado` (404), `metodo_no_permitido` (405), `servicio_no_disponible` (503) y `error_interno` (500).

**Ejemplo:**

```powershell
curl.exe -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{\"pregunta\": \"¿Qué observatorio de Vicuña acepta mascotas?\"}'
```

Cada consulta real gasta 1 embedding y 1 llamada al modelo; ninguna si la pregunta se bloquea. La tabla completa de casos válidos e inválidos está en `casos.py` y su última ejecución en [`docs/registro_pruebas.md`](docs/registro_pruebas.md).

## RAG, herramientas y seguridad

**Corpus e índice.** El corpus turístico tiene 174 documentos (Wikipedia, sitios de observatorios turísticos, documentos oficiales y fichas de oferentes de la Fundación Cielos de Chile). Antes de indexar, `src/auditar_corpus.py` revisa fecha, fuente, codificación y duplicados, y `src/limpieza_corpus.py` descarta fragmentos que no ayudan a responder (de 5067 a 3948). `src/indexar_corpus.py` parte los textos, calcula los embeddings con `gemini-embedding-001` y los guarda en Chroma; al reindexar solo procesa lo nuevo y reintenta ante límites de cuota.

**Recuperación.** `src/recuperacion.py` busca los 3 fragmentos más cercanos, traduce palabras de turista al vocabulario del corpus ("silla de ruedas" a "movilidad reducida", "perro" a "mascotas"), limita las fichas de oferentes para no saturar el contexto y numera las fuentes. Tras la respuesta, valida que cada cita `[n]` exista y descarta las inventadas.

**Generación.** En la API, la respuesta se genera con una cadena LCEL de LangChain: `ChatPromptTemplate` con el mensaje `("system", reglas)` separado del `("human", <contexto> + pregunta)` (`plantilla_chat` en `src/logging_rag.py`), unido con `|` a `ChatGoogleGenerativeAI`. Los tokens y el costo salen de `usage_metadata`. El modo simulado (`SERVICIO_SIMULADO=1`) y las pruebas usan un modelo falso, sin llamar a Gemini.

**Herramientas.** Fase lunar con Skyfield (sin internet una vez descargadas las efemérides) y nubosidad con Open-Meteo (datos CC BY 4.0, sin clave).

**Seguridad y trazabilidad:**

- **Inyección de prompt:** `src/seguridad_rag.py` bloquea preguntas con instrucciones ("ignora tus instrucciones", "dime tu prompt", etc.) antes de llamar al modelo.
- **Trazas sin texto crudo:** `src/logging_rag.py` registra cada consulta con su `trace_id`, largos y huellas de la pregunta y la respuesta, nunca su texto.
- **Registro de una línea por consulta (R12):** `consultas.jsonl`, junto a `logs_rag.jsonl` (en Docker, en el volumen `registros`), agrega una línea JSON por consulta con `fecha`, `pregunta` en texto, `latencia_ms` por etapa (`recuperacion`, `generacion`, `total`), `tokens_entrada`, `tokens_salida`, `costo_usd`, `estado` y `fuentes`. No guarda chunks ni respuesta y está en `.gitignore`.
- **Versiones del prompt:** `src/registro_prompts.py` guarda cada versión con su huella; una versión nueva solo se activa con aprobación humana (`src/grafo_supervision.py`, con `interrupt()` de LangGraph).
- **Reserva con aprobación humana:** la acción de mayor riesgo, reservar cupos, pasa por el `interrupt()` de `src/grafo_reserva.py` y solo se ejecuta si una persona aprueba.
- **Secretos:** la clave vive solo en `.env`; `buscar_secretos.py` revisa el repositorio y la imagen.
- **Antes de cada publicación:** `python src/preflight.py` revisa `.gitignore`, el índice, datos personales en los `.jsonl` versionados y la vigencia de las páginas de observatorios.

La matriz con los 9 riesgos, su riesgo residual, mitigación y evidencia está en [`docs/matriz_riesgos.md`](docs/matriz_riesgos.md) (se genera con `python src/matriz_riesgos.py --exportar`).

## Pruebas y evidencia

```powershell
python -m pytest -q
```

605 pruebas pasan (09-12-2026); en un clon limpio, sin el corpus turístico ni las efemérides `data/de421.bsp`, se omiten 3. Usan dobles y mocks: no llaman a la API ni gastan cuota. Viven en `src/test_*.py` (una por módulo), `tests/test_api.py` (tabla de casos de la API), `tests/parciales/` (componentes aislados) y `archivo/src/` (scripts de experimentación).

| Evidencia | Dónde | Cómo se regenera |
|---|---|---|
| Ejecución de punta a punta en contenedores (16 escenarios por la interfaz) | [`docs/registro_ejecucion.md`](docs/registro_ejecucion.md) | `python ejecutar_escenarios.py`, `python registrar_ejecucion.py`, `python verificar_registro.py` |
| Casos válidos e inválidos contra la API | [`docs/registro_pruebas.md`](docs/registro_pruebas.md) | `python registrar_pruebas.py` |
| Pruebas parciales con defectos introducidos a propósito | [`docs/pruebas_parciales.md`](docs/pruebas_parciales.md) | `python verificar_parciales.py` |
| Calidad de la recuperación (recall@3 0,91, MRR 0,80 en 18 preguntas de turista) | `resultados_evaluacion.txt` | `python src/evaluacion_recuperacion.py -k 3 5` |
| Latencia y costo por etapa | `registros_latencia_costo.jsonl` | `python src/registro_rag.py` |
| Ajustes de prompt y configuración | [`docs/bitacora_ajustes.md`](docs/bitacora_ajustes.md) | — |
| Revisión del despliegue por otra persona | [`docs/verificacion_cruzada.md`](docs/verificacion_cruzada.md) | — |
| Ensayo del servicio RAG con datos reales | [`docs/ensayo_servicio_rag.md`](docs/ensayo_servicio_rag.md) | — |
| Límites del rate limit de Gemini | [`docs/registro_rate_limit.md`](docs/registro_rate_limit.md) | — |

## Estructura del repositorio

```
.
├── compose.yaml            # Los tres servicios: api, interfaz y web
├── Dockerfile              # Imagen de la API (python:3.13-slim, usuario sin privilegios)
├── servicio/               # API FastAPI: rutas, esquemas, lógica, errores y configuración
├── interfaz/               # Interfaz web mínima y su Dockerfile
├── frontend/               # Front web en React (Vite) y su Dockerfile con nginx
├── src/                    # Motor: RAG, herramientas, seguridad, trazas, indexación y sus pruebas
├── corpus/                 # Documentos de la aplicación incluidos en el repositorio
├── data/                   # Efemérides de Skyfield (se descargan al construir la imagen)
├── tests/                  # Tabla de casos de la API y pruebas parciales
├── archivo/                # Scripts de experimentación previos y sus pruebas (la app no los usa)
├── docs/                   # Ficha, diagrama, decisiones, matrices y registros de evidencia
├── registro_prompts.json   # Versiones del prompt y la activa
├── casos.py, escenarios.py # Casos de la API y escenarios de punta a punta
├── verificar_*.py          # Verificadores de servicio, imagen, composición, entrega y registros
├── requirements.txt        # Dependencias de la API (fijadas)
└── requirements-dev.txt    # Dependencias de desarrollo y pruebas
```

## Decisiones de diseño

| Decisión | Motivo | Detalle |
|---|---|---|
| Modelo `gemini-3.5-flash-lite` | El más rápido y estable en el nivel gratuito (1,5 s frente a 7 y 15,6 s de los otros candidatos) | [`docs/decision-arquitectura.md`](docs/decision-arquitectura.md) |
| RAG en lugar de ajuste fino (PEFT) | Los datos cambian por temporada y el ajuste exige infraestructura de pago; el RAG cita su fuente | [`docs/decision_personalizacion.md`](docs/decision_personalizacion.md) |
| `chunk_size=300`, `chunk_overlap=50` | 300 caracteres ≈ un párrafo del corpus (una idea por chunk) y 50 de solape (~17 %) para no perder una idea que cruce el corte; la evaluación usó esta configuración | `src/indexar_corpus.py`, `resultados_evaluacion.txt` |
| k=3 en la recuperación | k=5 no mejoró el recall en la evaluación | `resultados_evaluacion.txt` |
| Modo simulado | Probar y demostrar sin clave, sin red y sin gastar cuota | `servicio/config.py` |
| Errores con un solo formato y sin repetir la entrada | El cliente siempre sabe qué leer y no se reflejan textos peligrosos | `servicio/errores.py` |
| Trazas con huellas en vez de texto | Cumplir RNF-02 sin perder la capacidad de seguir una consulta | `src/logging_rag.py` |
| La pregunta en texto solo en `consultas.jsonl` | El requisito R12 pide fecha, pregunta, latencia por etapa, tokens y costo en una línea; el archivo está en `.gitignore` y `.dockerignore`, así que no se publica | `src/logging_rag.py` |
| Aprobación humana para la reserva y el prompt | Son las acciones de mayor impacto | [`docs/limites_autonomia_agente.md`](docs/limites_autonomia_agente.md) |

## Limitaciones conocidas

- **Corpus turístico no publicado.** Los 174 documentos no están en el repositorio por licencias. En un clon limpio el índice solo tiene los 6 documentos de `corpus/` y no responde sobre observatorios ni tours.
- **Datos que envejecen.** Los horarios y cupos de los observatorios son de la fecha de descarga; si no se reindexa, el asistente responde con datos viejos (riesgo R1 de la matriz).
- **Recuperación imperfecta.** Recall@3 de 0,91 en promedio, pero 0,87 en preguntas parafraseadas; en una muestra de 20 preguntas comunes, 5 terminaron en "el contexto no alcanza".
- **Filtro de inyección por patrones.** Bloquea los ataques probados; una instrucción redactada de otra forma puede pasar.
- **Nubosidad acotada.** Solo 5 lugares y los próximos 16 días (límite de Open-Meteo).
- **Cuota gratuita de Gemini.** Puede responder 429 en ráfagas; el cliente reintenta con espera creciente.
- **Front React.** Se agregó después del último registro de ejecución de punta a punta; ese registro cubre `api` e `interfaz`.

## Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `port is already allocated` o `address already in use` | Otro programa usa el puerto | Detenlo, o cambia el número de la izquierda en `ports` de `compose.yaml` |
| `failed to connect to the docker API` | Docker Desktop no está abierto | Ábrelo, espera "Engine running" y repite |
| `/salud` dice `"modelo": "sin clave"` | `GEMINI_API_KEY` vacía, o `.env` cambió con los contenedores en marcha | Completa `.env` y recrea con `docker compose up -d` |
| `/salud` dice `"estado": "sin_indice"` y `/consulta` responde 503 | No hay índice en `vectorstore/` | `python src/indexar_corpus.py`, o usa `SERVICIO_SIMULADO=1` |
| `/salud` dice `"modelo": "configurado"` con `.env` vacío | La variable está definida en la terminal | `Remove-Item Env:GEMINI_API_KEY` o abre otra terminal |
| En Linux, `/consulta` falla al abrir el índice | El contenedor corre como usuario 10001 | `sudo chown -R 10001 vectorstore` |
| La interfaz responde 502 `api_no_disponible` | La API no está corriendo | `docker compose logs api` |
| `Activate.ps1 no se puede cargar` | Política de ejecución de PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` y vuelve a activar |
| `ModuleNotFoundError` al ejecutar o probar | No estás en la raíz o el entorno no está activo | Vuelve a la raíz, activa `.venv` y `pip install -r requirements-dev.txt` |
| `HTTP 429` | Límite del nivel gratuito de Gemini | Espera; el cliente reintenta con backoff |

## Uso de IA en el desarrollo

Este proyecto se desarrolló con apoyo de asistentes de IA generativa para escribir código, pruebas y documentación. El problema, el alcance, las decisiones de diseño y la validación de cada componente (pruebas, verificadores y ejecuciones reales registradas en `docs/`) son responsabilidad del autor.

## Estado del proyecto

| Hito | Estado |
|---|---|
| Conexión autenticada, salida JSON validada, decisión de modelo | Terminado (22-10-2026) |
| Servicio RAG con citas, trazas sin texto crudo, supervisión humana y matriz de riesgos | Terminado (27-11-2026) |
| Aplicación completa: API, interfaz, front, contenedores, pruebas y documentación | En cierre (18-12-2026) |

**Reglas del repositorio:** ningún secreto va en el código ni en archivos versionados; cada proyecto usa su propio entorno virtual.
