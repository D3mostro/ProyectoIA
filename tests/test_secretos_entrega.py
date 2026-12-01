"""Bloque 38: buscar_secretos.py, el registro de verificar_entrega.py y la interfaz, sin Docker."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

import buscar_secretos as bs  # noqa: E402
import verificar_entrega as ve  # noqa: E402
from interfaz import main as interfaz  # noqa: E402

CLAVE_FALSA_GOOGLE = "AIza" + "B" * 35

REVISION = """# Verificación cruzada del despliegue
Revisor: German (autorrevisión)
Repositorio revisado: ProyectoIA (rama main)
Fecha: 2026-12-02
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - el clon construye.
- VC-2 (configuración documentada): PASA - .env.example y README.
- VC-3 (arranque con un comando): FALLA - el puerto 8000 estaba ocupado.
- VC-4 (servicios sanos y alcanzables): PASA - healthy.
- VC-5 (comportamiento verificable): PASA - 7 de 7.
- VC-6 (sin secretos y apagado limpio): PASA - 5 de 5.

## Hallazgos
- Hallazgo 1 (VC-3): docker compose up falló con "port is already allocated".
  Decisión: aceptado - se agregó el caso a Problemas frecuentes.
"""


def test_el_repo_no_tiene_secretos_y_el_ejemplo_esta_vacio():
    assert bs.archivos_limpios()[0] and bs.ejemplo_sin_valores()[0]


def test_detecta_claves_y_asignaciones(tmp_path, monkeypatch):
    monkeypatch.setattr(bs, "RAIZ", tmp_path)
    (tmp_path / "config.py").write_text(f'CLAVE = "{CLAVE_FALSA_GOOGLE}"\nAPI_KEY = os.environ["X"]\n', encoding="utf-8")
    (tmp_path / "Dockerfile").write_text("ENV GEMINI_API_KEY=abc123456\n", encoding="utf-8")
    (tmp_path / ".env").write_text("GEMINI_API_KEY=abc123456\n", encoding="utf-8")  # su lugar legítimo
    (tmp_path / ".env.example").write_text("# GEMINI_API_KEY=algo\nGEMINI_API_KEY=xyz\n", encoding="utf-8")
    (tmp_path / "log.jsonl").write_text('{"url": "?key=AQ.' + "C" * 50 + '"}\n', encoding="utf-8")
    hallazgos = bs.buscar_en_archivos()
    # sorted: el orden de las rutas no distingue mayúsculas en Windows y sí en Linux.
    assert sorted(hallazgos) == ["Dockerfile:1 valor abc***", "config.py:1 AIz***", "log.jsonl:1 AQ.***"]
    assert bs.ejemplo_sin_valores() == (False, "secretos con valor: ['GEMINI_API_KEY']")
    assert all("abc123456" not in h and CLAVE_FALSA_GOOGLE not in h for h in hallazgos)


def test_gpg_key_de_la_imagen_base_no_es_secreto(monkeypatch):
    salidas = {"image": (0, "GPG_KEY=7169605F62C751356D054A26A821E680E5FA6305\nPATH=/usr/bin"),
               "history": (0, "ENV GPG_KEY=7169605F62C751356D054A26A821E680E5FA6305")}
    monkeypatch.setattr(bs, "docker_salida", lambda *a: salidas[a[0]])
    monkeypatch.setattr(sys, "argv", ["buscar_secretos.py", "astroturismo/api:0.1"])
    assert bs.imagen_limpia()[0]
    salidas["history"] = (0, "ARG GEMINI_API_KEY=clave-real-que-se-filtro")
    assert bs.imagen_limpia() == (False, "astroturismo/api:0.1 guarda 1 valores")


def test_revision_valida_lee_el_formato(tmp_path, monkeypatch):
    monkeypatch.setattr(ve, "RAIZ", tmp_path)
    monkeypatch.setattr(ve, "RUTA_REVISION", tmp_path / "docs" / "verificacion_cruzada.md")
    (tmp_path / "docs").mkdir()
    ve.RUTA_REVISION.write_text(REVISION, encoding="utf-8")
    assert ve.revision_valida() == (True, "6 criterios y 1 hallazgos")
    sin_hallazgo = REVISION.split("## Hallazgos")[0]
    ve.RUTA_REVISION.write_text(sin_hallazgo.replace("- VC-1 (clon limpio): PASA", "- VC-1 (clon limpio): pendiente"),
                                encoding="utf-8")
    ok, evidencia = ve.revision_valida()
    assert not ok and "VC-1 sin resultado" in evidencia and "VC-3 falla y no tiene hallazgo" in evidencia


def test_interfaz_pasa_los_errores_de_la_api_tal_cual(monkeypatch):
    cliente = TestClient(interfaz.app)
    assert cliente.get("/").status_code == 200 and cliente.get("/salud").json()["estado"] == "ok"
    monkeypatch.setattr(interfaz, "llamar", lambda ruta, cuerpo=None: (422, {"codigo": "entrada_invalida"}))
    r = cliente.get("/preguntar", params={"texto": "a"})
    assert r.status_code == 422 and r.json() == {"codigo": "entrada_invalida"}


def test_interfaz_sin_api_responde_502():
    viejo = interfaz.API_URL
    interfaz.API_URL = "http://127.0.0.1:9"  # puerto sin servicio
    try:
        assert interfaz.llamar("/salud") == (502, {"codigo": "api_no_disponible",
                                                   "mensaje": "No se pudo contactar a la API."})
    finally:
        interfaz.API_URL = viejo
