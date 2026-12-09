"""Las reglas de verificar_dockerfile.py, sin Docker (lee texto, no construye)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import verificar_dockerfile as vd  # noqa: E402

INGENUO = """FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["uvicorn", "servicio.main:app", "--port", "8000"]
"""


def resultados(texto):
    ins = vd.instrucciones(texto)
    return {id_: prueba(ins)[0] for id_, _, prueba in vd.COMPROBACIONES if id_ != "DF-6"}


def test_los_dockerfiles_del_repo_cumplen_todo(capsys):
    assert vd.ejecutar(RAIZ / "Dockerfile") and vd.ejecutar(RAIZ / "interfaz" / "Dockerfile")
    assert capsys.readouterr().out.count("8 de 8 reglas cumplidas") == 2


def test_el_ingenuo_de_la_pagina_falla_donde_debe():
    assert resultados(INGENUO) == {"DF-1": True, "DF-2": False, "DF-3": False, "DF-4": False,
                                   "DF-5": True, "DF-7": False, "DF-8": False}


def test_detecta_la_clave_aunque_no_sea_la_primera_variable():
    """El ejemplo de referencia solo miraba el primer nombre de cada ENV."""
    for linea in ("ENV PYTHONUNBUFFERED=1 GEMINI_API_KEY=falsa", "ENV A=1 \\\n    GEMINI_API_KEY=falsa",
                  "ENV GEMINI_API_KEY falsa", "ARG GEMINI_API_KEY"):
        ok, evidencia = vd.sin_secretos(vd.instrucciones(f"FROM python:3.13-slim\n{linea}\n"))
        assert not ok and "GEMINI_API_KEY" in evidencia, linea
    assert vd.sin_secretos(vd.instrucciones("ENV ANONYMIZED_TELEMETRY=False SERVICIO_LOGS=/app/x\n"))[0]


def test_latest_y_root_fallan():
    ins = vd.instrucciones("FROM python:latest\nUSER app\nUSER root\n")
    assert not vd.base_fija(ins)[0] and not vd.usuario_comun(ins)[0]


def test_dockerignore_exige_env_git_venv_y_vectorstore(tmp_path, monkeypatch):
    monkeypatch.setattr(vd, "CARPETA", tmp_path)
    assert vd.ignora_lo_sensible(None) == (False, "no existe .dockerignore")
    (tmp_path / ".dockerignore").write_text(".git\n.env\n.venv\n", encoding="utf-8")
    assert vd.ignora_lo_sensible(None) == (False, "el .dockerignore no excluye ['vectorstore']")
    (tmp_path / ".dockerignore").write_text(".git\n.env\n.venv\nvectorstore/\n", encoding="utf-8")
    assert vd.ignora_lo_sensible(None)[0]
