# Bloque 37: imagen del servicio de astroturismo (FastAPI + RAG + Luna + nubes).
# Construir:  docker build -t astroturismo:0.1 .
# Probar:     python verificar_dockerfile.py   y   python verificar_imagen.py astroturismo:0.1
#
# La clave de Gemini NO entra en la imagen (ni con ENV ni con ARG): se entrega al arrancar el
# contenedor (Bloque 38). Sin clave, el servicio arranca igual y /consulta responde 503, o funciona
# en modo simulado con -e SERVICIO_SIMULADO=1.
# El índice de Chroma (vectorstore/) tampoco entra: contiene el texto del corpus turístico, que no
# se publica. Se monta como volumen al arrancar (Bloque 38).

# Misma versión de Python que el entorno local (README: desarrollado con 3.13).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANONYMIZED_TELEMETRY=False \
    SERVICIO_LOGS=/app/registros/logs_rag.jsonl

WORKDIR /app

# Lo que cambia menos va primero: librerías, luego datos, al final el código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Efemérides de la Luna (17 MB). Si data/de421.bsp ya está en tu equipo se copia; si no (clon
# limpio, solo con data/.gitkeep), Skyfield la descarga aquí, al construir. Así /luna no necesita
# internet ni permisos de escritura cuando el contenedor ya está corriendo.
COPY data/ data/
RUN python -c "from skyfield.api import Loader; Loader('/app/data', verbose=False)('de421.bsp')"

# Datos pequeños del repo: el corpus de la app (modo simulado y clon limpio) y el registro de prompts.
COPY corpus/ corpus/
COPY registro_prompts.json revision_observatorios.json ./

COPY src/ src/
COPY servicio/ servicio/

# Usuario sin privilegios. Solo puede escribir en registros/ (logs) y vectorstore/ (volumen).
RUN useradd --create-home --uid 10001 app \
 && mkdir -p /app/registros /app/vectorstore \
 && chown app:app /app/registros /app/vectorstore
USER app

EXPOSE 8000

# --start-period: importar LangChain y Chroma tarda unos segundos; las fallas de ese tramo no cuentan.
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
