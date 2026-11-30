"""Bloques 35 y 36: la capa HTTP. Cada endpoint valida con su modelo y llama a una sola función de logica.

    uvicorn servicio.main:app --reload        # desde la raíz del repo; documentación en /docs

Diferencias con la página (fallos o vacíos verificados):
- Los errores no se resuelven dentro de cada endpoint: `servicio/errores.py` los convierte todos al
  mismo formato (Bloque 36). La página del Bloque 35 devolvía "sin informacion" con código 200 para
  un pedido inexistente, y el ejemplo de la profesora devuelve "fuentes": ["manual.pdf"] cuando NO
  encontró la respuesta.
- Cada endpoint declara solo los errores que puede dar: /consulta no tiene 404 (no consulta un
  recurso) y /nubes sí (un lugar sin coordenadas). Todos los que llaman a un servicio externo
  declaran el 503.
- La fecha se valida en dos pasos, como distingue la página: el formato (patrón AAAA-MM-DD, lo
  rechaza FastAPI) y que sea una fecha real (2026-13-40 tiene el formato pero no existe, lo
  rechaza logica con el mismo 422).
"""
from typing import Annotated

from fastapi import FastAPI, Query

from servicio import logica
from servicio.errores import registrar
from servicio.esquemas import Consulta, ErrorRespuesta, Luna, Nubes, Respuesta, Salud

ERROR_422 = {422: {"model": ErrorRespuesta, "description": "Dato de entrada no válido"}}
ERROR_404 = {404: {"model": ErrorRespuesta, "description": "Lugar sin coordenadas en el servicio"}}
ERROR_503 = {503: {"model": ErrorRespuesta, "description": "Clave, cuota, índice o servicio externo no disponible"}}

Fecha = Annotated[str, Query(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Noche a consultar, en formato AAAA-MM-DD.",
                             examples=["2026-12-13"])]
Lugar = Annotated[str, Query(min_length=2, max_length=60, description="Localidad: Vicuña, Pisco Elqui, "
                             "Combarbalá, Ovalle o San Pedro de Atacama (sin importar tildes ni mayúsculas).",
                             examples=["Vicuña"])]

app = FastAPI(
    title="Planificador de astroturismo",
    version="0.2.0",
    description="Responde preguntas de familias y turistas sobre observatorios del norte de Chile "
                "citando sus fuentes, y entrega la Luna y la nubosidad de una noche.",
)
registrar(app)


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio y su índice")
def salud():
    """Colección que usará /consulta, cuántos fragmentos tiene y si el modo es real o simulado.
    No gasta cuota de Gemini."""
    return logica.salud()


@app.post("/consulta", response_model=Respuesta, responses={**ERROR_422, **ERROR_503}, tags=["consultas"],
          summary="Preguntar sobre observatorios y astroturismo")
def consultar(consulta: Consulta):
    """Responde con citas del corpus. Gasta 1 embedding y 1 llamada al generador
    (ninguna si la pregunta se bloquea por traer instrucciones)."""
    return logica.consultar(consulta.pregunta)


@app.get("/luna", response_model=Luna, responses={**ERROR_422, **ERROR_503}, tags=["cielo"],
         summary="Fase e iluminación de la Luna en una noche")
def consultar_luna(fecha: Fecha):
    """Calculado con efemérides públicas, sin conexión a internet si data/de421.bsp ya existe."""
    return logica.luna(fecha)


@app.get("/nubes", response_model=Nubes, responses={**ERROR_404, **ERROR_422, **ERROR_503}, tags=["cielo"],
         summary="Nubosidad pronosticada para una noche")
def consultar_nubes(lugar: Lugar, fecha: Fecha):
    """Promedio entre las 21:00 y las 23:59, desde Open-Meteo. Solo los próximos 16 días."""
    return logica.nubes(lugar, fecha)
