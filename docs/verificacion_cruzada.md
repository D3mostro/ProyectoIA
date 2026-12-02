# Verificación cruzada del despliegue
Revisor: Germán Spuler
Repositorio revisado: ProyectoIA (rama main, commit a62006f)
Fecha: 2026-12-02
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - `git clone https://github.com/D3mostro/ProyectoIA.git` en una carpeta nueva; `python -m venv .venv` y `pip install -r requirements-dev.txt` terminaron sin errores (Python 3.14.8); `copy .env.example .env` creó el archivo.
- VC-2 (configuración documentada): PASA - la tabla de Configuración explica GEMINI_API_KEY, ENTORNO y SERVICIO_SIMULADO. Con el `.env` copiado sin cambios (modo real, sin clave) `/salud` dijo `"estado":"sin_indice"`, `"modelo":"sin clave"` y `/preguntar` respondió 503 con "Falta GEMINI_API_KEY"; con `SERVICIO_SIMULADO=1`, como indica el párrafo "El índice", respondió bien. Ver Hallazgo 2.
- VC-3 (arranque con un comando): PASA - `docker compose up -d --build` creó la red y los dos contenedores en 73 s (la construcción aprovechó capas en caché de otras construcciones del mismo equipo, no fue una construcción desde cero). Docker Desktop estaba cerrado: `docker ps` dio "failed to connect to the docker API", como anticipa Requisitos, y hubo que abrirlo a mano.
- VC-4 (servicios sanos y alcanzables): PASA - `docker compose ps` mostró `api` e `interfaz` con `(healthy)` y los puertos 127.0.0.1:8000 y 127.0.0.1:8080; `/salud` respondió `{"estado":"ok","modo":"simulado","coleccion":"simulada",...,"modelo":"sin clave"}`.
- VC-5 (comportamiento verificable): PASA - en http://127.0.0.1:8080 la pregunta "¿Qué observatorio de Vicuña acepta mascotas?" devolvió `"estado": "ok"` y `"fuentes": ["reserva_observatorio.md"]` (respuesta simulada); "Ver Luna y nubes" (Vicuña, 2026-12-02) devolvió fase "menguante", 30,6 % y nubosidad 99,3 %. Verificadores: `verificar_dockerfile.py` 8 de 8 (api e interfaz), `buscar_secretos.py astroturismo/api:0.1` 5 de 5, `verificar_stack.py` 7 de 7 y `verificar_entrega.py` 5 de 7 (ENT-4 y ENT-6, por falta de este archivo). Ver Hallazgo 1.
- VC-6 (sin secretos y apagado limpio): PASA - `docker compose down` eliminó contenedores y red; `docker ps -a` quedó vacío y los puertos 8000 y 8080 libres; `git status` del clon sin cambios y `git ls-files .env` vacío. No se usó ninguna clave de Gemini.

## Hallazgos
- Hallazgo 1 (VC-5): el README dice que `python verificar_entrega.py` da "7 de 7", pero en un clon limpio da 5 de 7 (ENT-4: el README cita `docs/verificacion_cruzada.md`, que no existe; ENT-6: falta el registro). Solo pasa cuando el revisor escribe este archivo.
  Decisión: aceptado - esperable en un clon sin revisión; se agregó una aclaración en el paso 4 de "Cómo comprobar".
- Hallazgo 2 (VC-2): `.env.example` trae `SERVICIO_SIMULADO=0`. Quien copia el archivo sin leer el párrafo "El índice" (más abajo) obtiene `"sin_indice"` y 503 en `/preguntar`; el mensaje solo dice que falta `GEMINI_API_KEY`.
  Decisión: aceptado - se agregó en Instalación la indicación de poner `SERVICIO_SIMULADO=1` si no hay clave; el valor por omisión y el mensaje de error no se cambian.

## Nota sobre la revisión
Se siguió solo el README de un clon nuevo desde GitHub y se ejecutó cada comando; los resultados son los observados. No se probó el modo real con clave ni el corpus turístico. Se ejecutó sin `docker compose down --rmi all` previo, por eso la construcción usó caché.
