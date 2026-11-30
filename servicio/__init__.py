"""Bloque 35: servicio HTTP del planificador de astroturismo (FastAPI).

Tres capas, como pide la página: `esquemas.py` (contrato), `logica.py` (funcionalidad, sin HTTP)
y `main.py` (endpoints). Se arranca desde la raíz del repo:

    uvicorn servicio.main:app --reload

El resto del proyecto vive en src/ con imports planos ("from logging_rag import ..."), así que
el paquete agrega src/ al path una sola vez, aquí.
"""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
