"""Configuración y secretos leídos del entorno, nunca al importar.

Si la clave se leyera al importar, el servicio no arrancaría sin ella: no se vería /docs ni
/salud, y quien revise el proyecto sin clave solo vería un error. Por eso todo se lee dentro de
funciones, cuando se necesita.

- ENTORNO (configuración): desarrollo o produccion. Tiene valor por omisión.
- GEMINI_API_KEY (secreto): sin valor por omisión. /salud dice si está, nunca cuál es.

Diferencia con el ejemplo de referencia: `clave_modelo` no existe aquí porque la clave ya la lee, cuando hace
falta, `servicio_rag.preparar_real` (y responde 503 con un mensaje claro si falta). Duplicarla
dejaría dos lugares que pueden contradecirse.
"""
import os

ENTORNOS = ("desarrollo", "produccion")


def entorno():
    """Dato de configuración: no es secreto y tiene valor por omisión."""
    valor = os.environ.get("ENTORNO", "").strip().lower()
    return valor if valor in ENTORNOS else "desarrollo"


def modelo_configurado():
    """Si hay clave de Gemini en el entorno, sin revelarla."""
    return bool(os.environ.get("GEMINI_API_KEY", "").strip())
