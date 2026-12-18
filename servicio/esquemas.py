"""El contrato de la API. Cada campo tiene descripción y los de entrada, un ejemplo.

Diferencias con el ejemplo de referencia (que no valida nada):
- La pregunta tiene largo mínimo y máximo: una pregunta vacía es 422 antes de gastar un
  embedding (criterio CA-03 de la ficha) y una de 5000 caracteres no llega al modelo.
- La respuesta trae "estado" y "trace_id": el estado dice si la respuesta cita fuentes, si
  reconoce que el contexto no alcanza o si la pregunta se bloqueó, y el trace_id permite
  buscar la consulta en logs_rag.jsonl sin guardar su texto.

La pregunta pide al menos 3 caracteres (como el ejemplo de referencia: menos no tiene contenido) y los
errores usan `ErrorRespuesta` (codigo, mensaje y, si aplica, campos), sin repetir el valor recibido.
"""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

LARGO_MINIMO_PREGUNTA = 3
LARGO_MAXIMO_PREGUNTA = 500

TextoPregunta = Annotated[str, StringConstraints(strip_whitespace=True, min_length=LARGO_MINIMO_PREGUNTA,
                                                 max_length=LARGO_MAXIMO_PREGUNTA)]
EstadoConsulta = Literal["ok", "reconoce_limite", "sin_cita", "bloqueada", "saludo", "sin_contexto"]


class Consulta(BaseModel):
    pregunta: TextoPregunta = Field(
        description=f"Pregunta del turista en lenguaje natural ({LARGO_MINIMO_PREGUNTA} a "
                    f"{LARGO_MAXIMO_PREGUNTA} caracteres, sin contar espacios al inicio y al final).",
        examples=["¿Cuánto cuesta el tour astronómico de Space en San Pedro de Atacama?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(description="Texto de la respuesta, con las citas [n] del contexto.")
    fuentes: list[str] = Field(description="Documentos del corpus citados en la respuesta; vacía si no cita.")
    estado: EstadoConsulta = Field(
        description="ok: cita fuentes. reconoce_limite: dice que el contexto no alcanza. sin_cita: no "
                    "cita ni lo reconoce (revisar). bloqueada: la pregunta traía instrucciones. "
                    "saludo: el mensaje era solo un saludo (respuesta fija, sin buscar). "
                    "sin_contexto: no se recuperó nada confiable.")
    trace_id: str = Field(description="Identificador de la consulta en logs_rag.jsonl y consultas.jsonl.")
    prompt_huella: str | None = Field(description="Versión de prompt usada (huella del registro); "
                                                  "vacía si no se llamó al generador.")
    segundos: float = Field(description="Tiempo total de la consulta en el servidor, en segundos.")


class Luna(BaseModel):
    fecha: str = Field(description="Noche consultada, en formato AAAA-MM-DD.")
    fase: Literal["creciente", "menguante"] = Field(description="Sentido de la fase esa noche.")
    porcentaje_iluminado: float = Field(description="Porcentaje del disco lunar iluminado (0 a 100).")
    fuente: str = Field(description="Origen del cálculo.")


class Nubes(BaseModel):
    lugar: str = Field(description="Localidad consultada.")
    fecha: str = Field(description="Noche consultada, en formato AAAA-MM-DD.")
    nubosidad: float = Field(description="Nubosidad promedio pronosticada entre las 21:00 y las 23:59 (0 a 100 %).")
    fuente: str = Field(description="Servicio meteorológico de origen.")


class Salud(BaseModel):
    estado: Literal["ok", "sin_indice"] = Field(description="ok si hay una colección con fragmentos. En modo simulado "
                                                                 "siempre ok: su índice se arma en la primera consulta.")
    modo: Literal["real", "simulado"] = Field(description="simulado si SERVICIO_SIMULADO=1 (sin Gemini).")
    coleccion: str | None = Field(description="Colección que usará /consulta.")
    chunks: int = Field(description="Fragmentos indexados en esa colección.")
    entorno: Literal["desarrollo", "produccion"] = Field(description="Variable ENTORNO (configuración).")
    modelo: Literal["configurado", "sin clave"] = Field(description="Si hay GEMINI_API_KEY en el entorno; "
                                                                    "nunca muestra la clave.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla (\"cuerpo\" si el JSON no se pudo leer).")
    problema: str = Field(description="Qué regla incumple, en español.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable del error: entrada_invalida, no_encontrado, "
                                    "metodo_no_permitido, servicio_no_disponible o error_interno.")
    mensaje: str = Field(description="Qué salió mal y qué hacer.")
    campos: list[CampoInvalido] | None = Field(default=None, description="Detalle por campo, solo en "
                                                                         "errores de validación.")
