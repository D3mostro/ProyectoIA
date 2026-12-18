"""La funcionalidad del servicio, sin nada de HTTP.

Reutiliza lo que ya existe en src/ y no lo duplica:
- /consulta: `servicio_rag.ejecutar_servicio` (filtro de inyección, recuperación k=3, prompt
  activo del registro, citas validadas y logging con trace_id sin texto).
- /luna y /nubes: los cálculos de las herramientas del agente (`agente_con_herramientas`).

Nada se conecta al importar: el índice, el logger y el cliente se arman la
primera vez que se usan. Así /docs y /salud funcionan sin clave de Gemini. Con la variable de
entorno SERVICIO_SIMULADO=1 se usa el modo sin API de servicio_rag (embeddings y modelo falsos), y
el log va a un archivo temporal en vez de logs_rag.jsonl.

Errores: `EntradaInvalida` (dato del usuario que no sirve, la API responde 422),
`RecursoNoEncontrado` (un lugar bien escrito sin coordenadas, 404) y
`ServicioNoDisponible` (falta la clave, no hay índice, cuota agotada o servicio externo caído,
la API responde 503). Cualquier otro error es un fallo del programa y queda como 500, con un
mensaje genérico (ver servicio/errores.py).
"""
import os
import tempfile
import threading
import time
from datetime import date

from indexar_corpus import CARPETA_VECTORSTORE, CuotaAgotada, describir_error_api
from preflight import coleccion_del_servicio, contar_chunks
from servicio import config

FUENTE_LUNA = "Skyfield (efemérides JPL de421)"
FUENTE_NUBES = "Open-Meteo"
# El modo simulado escribe aquí, para no mezclar pruebas con el logs_rag.jsonl real.
LOG_SIMULADO = os.path.join(tempfile.gettempdir(), "logs_rag_simulado.jsonl")


class EntradaInvalida(ValueError):
    """Dato del usuario que no se puede procesar (422)."""


class RecursoNoEncontrado(LookupError):
    """Dato bien escrito que no corresponde a nada que el servicio conozca (404)."""


class ServicioNoDisponible(RuntimeError):
    """El servicio no puede responder ahora por algo ajeno al usuario (503)."""


_motor = {}
_candado = threading.Lock()


def simulado():
    return os.environ.get("SERVICIO_SIMULADO") == "1"


def reiniciar():
    """Olvida el índice y el cliente armados (para pruebas o tras reindexar)."""
    _motor.clear()


def _obtener_motor(archivo_logs=None):
    """(vectorstore, nombre de colección, función para enviar al generador), armados una vez."""
    with _candado:  # FastAPI atiende en varios hilos: sin candado, dos primeras consultas lo arman dos veces
        if not _motor:
            from logging_rag import ARCHIVO_LOGS, configurar_logger
            from servicio_rag import crear_modelo_chat, preparar_real, preparar_simulado

            # SERVICIO_LOGS: en el contenedor el código es de solo lectura para el usuario
            # "app", así que el log va a una carpeta propia (/app/registros) que sí puede escribir.
            real = os.environ.get("SERVICIO_LOGS") or ARCHIVO_LOGS
            configurar_logger(archivo_logs or (LOG_SIMULADO if simulado() else real), consola=False)
            try:
                vectorstore, nombre, enviar = preparar_simulado() if simulado() else preparar_real()
            except SystemExit as error:  # preparar_real avisa así si falta la clave o el índice
                raise ServicioNoDisponible(str(error)) from None
            # Modo real: genera con la cadena ChatPromptTemplate | ChatGoogleGenerativeAI.
            _motor.update(vectorstore=vectorstore, nombre=nombre, enviar=enviar,
                          modelo_chat=None if simulado() else crear_modelo_chat())
    return _motor["vectorstore"], _motor["nombre"], _motor["enviar"]


def salud():
    """Colección que usará /consulta y su tamaño, leyendo Chroma directo: no gasta embeddings."""
    # Entorno y si hay clave (nunca cuál), para comprobar la configuración desde fuera.
    configuracion = {"entorno": config.entorno(),
                     "modelo": "configurado" if config.modelo_configurado() else "sin clave"}
    if simulado() and not _motor:  # el índice simulado se arma en la primera consulta, no aquí
        return {"estado": "ok", "modo": "simulado", "coleccion": "simulada", "chunks": 0, **configuracion}
    if _motor:
        nombre = _motor["nombre"]
        chunks = _motor["vectorstore"]._collection.count()
    else:
        nombre = coleccion_del_servicio(CARPETA_VECTORSTORE)
        chunks = contar_chunks(CARPETA_VECTORSTORE, nombre) if nombre else 0
    return {"estado": "ok" if chunks else "sin_indice", "modo": "simulado" if simulado() else "real",
            "coleccion": nombre, "chunks": chunks or 0, **configuracion}


def consultar(pregunta):
    """Respuesta, fuentes, estado, trace_id, huella del prompt y segundos de una pregunta."""
    from servicio_rag import ejecutar_servicio

    vectorstore, _, enviar = _obtener_motor()
    inicio = time.perf_counter()
    try:
        r = ejecutar_servicio(pregunta, vectorstore, enviar=enviar, modelo_chat=_motor.get("modelo_chat"))
    except Exception as error:
        # "HTTP 429" es el texto de enviar_peticion; un "429" suelto podría ser cualquier número.
        if isinstance(error, CuotaAgotada) or "HTTP 429" in str(error) or "RESOURCE_EXHAUSTED" in str(error):
            raise ServicioNoDisponible(describir_error_api(error)) from error
        raise
    # Con estado "ok" las fuentes van en su campo; el texto de consola las repetía al final.
    texto = r["respuesta"] if r["estado"] == "ok" else r["texto"]
    return {"respuesta": texto, "fuentes": r["fuentes"], "estado": r["estado"],
            "trace_id": r["trace_id"], "prompt_huella": r.get("prompt_huella"),
            "segundos": round(time.perf_counter() - inicio, 2)}


def _fecha(texto):
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise EntradaInvalida(f"Fecha no válida: {texto}. Usa el formato AAAA-MM-DD.") from None


def luna(fecha):
    """Fase y porcentaje iluminado de la Luna la noche de `fecha` (03:00 UTC del día siguiente)."""
    dia = _fecha(fecha)
    import agente_con_herramientas as agente

    try:
        angulo = agente.angulo_de_fase(dia)
    except OSError as error:  # sin data/de421.bsp y sin red para descargarlo
        raise ServicioNoDisponible(f"No se pudieron cargar las efemérides: {error}") from error
    return {"fecha": dia.isoformat(), "fase": "creciente" if angulo < 180 else "menguante",
            "porcentaje_iluminado": round(agente.porcentaje_iluminado(angulo), 1), "fuente": FUENTE_LUNA}


def nubes(lugar, fecha):
    """Nubosidad promedio pronosticada para la noche de `fecha` en `lugar`."""
    import agente_con_herramientas as agente

    try:
        promedio = agente.nubosidad_promedio(lugar, fecha)
    except agente.LugarDesconocido as error:
        raise RecursoNoEncontrado(str(error)) from None
    except agente.PronosticoInvalido as error:
        raise EntradaInvalida(str(error)) from None
    except agente.PronosticoNoDisponible as error:
        raise ServicioNoDisponible(str(error)) from error
    return {"lugar": lugar, "fecha": fecha, "nubosidad": round(promedio, 1), "fuente": FUENTE_NUBES}
