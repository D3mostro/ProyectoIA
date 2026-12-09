"""La tabla de casos.py, ejecutada desde dentro con el TestClient de FastAPI.

Sin cuota ni red: /consulta usa el modo simulado (SERVICIO_SIMULADO=1) y la llamada a Open-Meteo
se reemplaza por una respuesta fija. Lo que sí se ejecuta es el código propio de cada endpoint,
incluidas las reglas de /nubes (lugar conocido y rango de 16 días) antes de llamar a la red.
La misma tabla contra el servicio real se corre con cliente_externo.py o registrar_pruebas.py.
"""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

from casos import CASOS, ejecutar_caso  # noqa: E402
from servicio import logica  # noqa: E402  (importar servicio agrega src/ al path)
from servicio.main import app  # noqa: E402

import agente_con_herramientas as agente  # noqa: E402

HAY_EFEMERIDES = (agente.CARPETA_EFEMERIDES / "de421.bsp").exists()


class RespuestaOpenMeteo:
    """Lo mínimo que nubosidad_promedio lee de requests.get: 24 horas de nubosidad."""

    def raise_for_status(self):
        pass

    def json(self):
        return {"hourly": {"cloud_cover": [10] * 21 + [20, 30, 40]}}


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    parche = pytest.MonkeyPatch()
    parche.setenv("SERVICIO_SIMULADO", "1")
    parche.setattr(logica, "LOG_SIMULADO", str(tmp_path_factory.mktemp("logs") / "logs.jsonl"))
    parche.setattr(agente.requests, "get", lambda *a, **k: RespuestaOpenMeteo())
    logica.reiniciar()
    yield TestClient(app, raise_server_exceptions=False)
    logica.reiniciar()
    parche.undo()


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(cliente, caso):
    if "/luna?fecha=2026" in caso["ruta"] and caso["estado"] == 200 and not HAY_EFEMERIDES:
        pytest.skip("falta data/de421.bsp")
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:160]}"
    )


def test_error_interno_no_muestra_el_mensaje(cliente, monkeypatch, caplog):
    """Paso 6 del ejemplo de referencia: un 500 responde genérico y registra solo método, ruta y tipo."""
    def falla(fecha):
        raise RuntimeError("clave secreta abc123")

    monkeypatch.setattr(logica, "luna", falla)
    r = cliente.get("/luna", params={"fecha": "2026-12-13"})
    assert r.status_code == 500
    assert r.json() == {"codigo": "error_interno", "mensaje": "Ocurrió un error inesperado."}
    assert "abc123" not in r.text and "abc123" not in caplog.text
    assert "error interno en GET /luna: RuntimeError" in caplog.text


def test_los_errores_no_repiten_el_valor_recibido(cliente):
    r = cliente.post("/consulta", json={"pregunta": "x" * 600 + "rut 12.345.678-9"})
    assert r.status_code == 422 and "12.345.678-9" not in r.text


def test_sin_content_type_se_explica(cliente):
    r = cliente.post("/consulta", content='{"pregunta": "hola que tal"}')
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "cuerpo"


def test_docs_declara_solo_los_errores_de_cada_endpoint(cliente):
    rutas = cliente.get("/openapi.json").json()["paths"]
    declarados = {ruta: sorted(next(iter(metodos.values()))["responses"]) for ruta, metodos in rutas.items()}
    assert declarados == {"/salud": ["200"], "/consulta": ["200", "422", "503"],
                          "/luna": ["200", "422", "503"], "/nubes": ["200", "404", "422", "503"]}


def test_cobertura_de_la_tabla():
    """Paso 5 del ejemplo de referencia, más ids únicos y un caso válido por endpoint."""
    from registrar_pruebas import verificar_cobertura

    endpoints = ["/consulta", "/luna", "/nubes", "/salud"]
    assert verificar_cobertura(CASOS, endpoints) == []
    incompleta = [c for c in CASOS if c["id"] not in ("I-11", "I-12", "I-13")] + [CASOS[0]]
    incompleta = [c for c in incompleta if c["id"] != "V-04"]
    assert verificar_cobertura(incompleta, endpoints) == [
        "ningun caso invalido espera el estado 404", "ningun caso invalido espera el estado 405",
        "el caso V-01 esta repetido", "ningun caso valido llama a /nubes"]
