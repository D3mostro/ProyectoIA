"""Un solo formato para todos los errores del servicio.

Todos los errores responden {"codigo", "mensaje"} y, en los 422 de validación, "campos" con el
campo y su problema. Nunca se devuelve el valor recibido (podría traer datos personales) ni el
texto de una excepción imprevista (podría traer rutas o claves).

Diferencias con el ejemplo de referencia (vacíos verificados):
- Los mensajes van en español, también los de Pydantic y Starlette, porque los lee una familia o
  un turista. Si aparece un tipo de error de Pydantic que no está traducido, se usa su texto en
  inglés: es mejor un mensaje en inglés que ocultar el problema.
- Además de 404, 405, 422 y 500, el servicio tiene errores propios: `EntradaInvalida` (422, un dato
  bien formado que no sirve, como 2026-13-40), `RecursoNoEncontrado` (404, un lugar sin
  coordenadas) y `ServicioNoDisponible` (503: falta la clave, se agotó la cuota o Open-Meteo no
  responde). El 503 dice qué hacer; el 500 no dice nada hacia fuera.
- El registro del 500 lleva solo método, ruta y tipo de excepción, como en el ejemplo de referencia. Recuerda que
  Uvicorn igual imprime la traza completa en su consola (Paso 6 del ejemplo de referencia).
"""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.logica import EntradaInvalida, RecursoNoEncontrado, ServicioNoDisponible

logger = logging.getLogger("servicio")

CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}
# Starlette responde 404 y 405 con su texto en inglés; aquí se reemplaza por uno en español.
MENSAJES_HTTP = {"Not Found": "La ruta no existe. Revisa las rutas disponibles en /docs.",
                 "Method Not Allowed": "Esta ruta no admite ese método. Revisa /docs."}
PROBLEMAS = {
    "missing": lambda ctx: "Es obligatorio.",
    "string_too_short": lambda ctx: f"Debe tener al menos {ctx.get('min_length')} caracteres.",
    "string_too_long": lambda ctx: f"Debe tener como máximo {ctx.get('max_length')} caracteres.",
    "string_type": lambda ctx: "Debe ser texto.",
    "string_pattern_mismatch": lambda ctx: "No tiene el formato esperado.",  # se precisa con FORMATOS
    "json_invalid": lambda ctx: "El cuerpo no es JSON válido.",
    "model_attributes_type": lambda ctx: "El cuerpo debe ser un objeto JSON (falta Content-Type: application/json?).",
}

# Formato legible de los campos con patrón, para no mostrarle una expresión regular a un turista.
FORMATOS = {"fecha": "AAAA-MM-DD"}


def error(estado, codigo, mensaje, **extra):
    """Molde común de todas las respuestas de error."""
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra})


def describir_problema(detalle):
    """Texto en español de un error de Pydantic, sin el valor recibido."""
    campo = detalle["loc"][-1]
    if detalle["type"] == "string_pattern_mismatch" and campo in FORMATOS:
        return f"Usa el formato {FORMATOS[campo]}."
    traducir = PROBLEMAS.get(detalle["type"])
    return traducir(detalle.get("ctx") or {}) if traducir else detalle["msg"]


async def entrada_invalida(request, exc):
    campos = []
    for detalle in exc.errors():
        # loc = ("body" | "query" | "path", campo...). Las posiciones numéricas (JSON roto) se descartan.
        partes = [p for p in detalle["loc"][1:] if isinstance(p, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": describir_problema(detalle)})
    return error(422, "entrada_invalida", "La petición no cumple el formato esperado.", campos=campos)


async def dato_invalido(request, exc):
    return error(422, "entrada_invalida", str(exc))


async def no_encontrado(request, exc):
    return error(404, "no_encontrado", str(exc))


async def servicio_no_disponible(request, exc):
    return error(503, "servicio_no_disponible", str(exc))


async def error_http(request, exc):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, MENSAJES_HTTP.get(exc.detail, str(exc.detail)))


async def error_interno(request, exc):
    logger.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(500, "error_interno", "Ocurrió un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(EntradaInvalida, dato_invalido)
    app.add_exception_handler(RecursoNoEncontrado, no_encontrado)
    app.add_exception_handler(ServicioNoDisponible, servicio_no_disponible)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)
