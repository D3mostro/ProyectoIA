"""Bloque 39: las reglas de aislamiento de verificar_parciales.py detectan las formas de leer el entorno real."""
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from verificar_parciales import PROHIBIDO  # noqa: E402


def motivos(linea):
    return [motivo for patron, motivo in PROHIBIDO.items() if re.search(patron, linea)]


@pytest.mark.parametrize("linea", [
    "clave = os.environ['GEMINI_API_KEY']",
    "clave = os.getenv('GEMINI_API_KEY')",
    "from os import environ",
    "from os import path, getenv",
    "from dotenv import load_dotenv",
])
def test_detecta_las_formas_de_leer_el_entorno_real(linea):
    assert "lee el entorno real (usa monkeypatch)" in motivos(linea)


@pytest.mark.parametrize("linea", [
    "monkeypatch.setenv('GEMINI_API_KEY', 'clave-de-prueba')",
    "from os import path",
    "import pytest",
])
def test_no_marca_lo_que_no_lee_el_entorno(linea):
    assert motivos(linea) == []
