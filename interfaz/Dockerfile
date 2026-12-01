# Bloque 38: imagen de la interfaz mínima. Se construye solo con lo que hay en interfaz/.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py interfaz/main.py
RUN touch interfaz/__init__.py

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

# Sin log de accesos: la pregunta viaja en la URL de /preguntar y el proyecto no la guarda.
CMD ["uvicorn", "interfaz.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
