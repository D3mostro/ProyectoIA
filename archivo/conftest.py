"""Rutas para las pruebas de archivo/: sus módulos importan código de src/ (consumir_gemini, cliente...)."""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for carpeta in (AQUI.parent / "src", AQUI / "src", AQUI / "prompts"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))
