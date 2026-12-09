"""La ficha real pasa los verificadores y los arreglos al código del ejemplo de referencia funcionan."""
import re

import pytest

import ficha_datos
import verificar_ficha as vf
import verificar_ficha_completa as vfc

FICHA_MINIMA = """# Ficha
## 1. Problema de negocio
Una familia pierde 20 minutos (estimacion) revisando fuentes.
## 2. Requerimientos y alcance (MVP)
- RF-01: Envia una pregunta y recibe JSON.
- RF-02: Cita una fuente.
- RF-03: Entrega la fase de la Luna.
- RNF-01: Responde en menos de 12 s en 9 de 10 consultas.
- RNF-02: Ningun registro guarda la pregunta en 10 consultas.
Imprescindible: RF-01, RF-02
Deseable: RF-03
Fuera de alcance:
## 3. Arquitectura de la solucion
Diagrama: docs/diagrama.png
## 4. Criterios de aceptacion
- CA-01 (RF-01): Al enviar "hola" la respuesta tiene codigo 200.
- CA-02 (RF-02, RNF-01): Cita "a.txt" en menos de 12 s.
- CA-03 (RNF-02): Ninguna de las 10 lineas contiene "hola".
## 5. Plan de construccion por hitos
Horas disponibles: 20 h
Margen de imprevistos: 4 h
- H1 (3 h): Endpoint. Cubre: RF-01. Se comprueba con: CA-01.
- H2 (2,5 h): Citas. Cubre: RF-02, RNF-01. Se comprueba con: CA-02.
- H3 (10 h): Pruebas. Cubre: RNF-02. Se comprueba con: CA-03.
"""


def test_la_ficha_real_pasa_las_secciones_1_a_5():
    with open(vf.RUTA, encoding="utf-8") as archivo:
        errores, avisos = vf.verificar(archivo.read())
    assert errores == [] and avisos == []
    ficha = ficha_datos.cargar()
    errores_ca, avisos_ca = vfc.verificar_criterios(ficha)
    assert vfc.verificar_pendientes(ficha) == [] and errores_ca == [] and avisos_ca == []
    assert vfc.verificar_plan(ficha) == []
    assert ficha["cajones"]["Imprescindible"] == ["RF-01", "RF-02", "RF-03", "RF-04", "RF-05"]
    assert sum(h["horas"] for h in ficha["hitos"]) <= ficha["disponibles"] - ficha["margen"]


def test_los_nombres_de_la_arquitectura_son_los_del_diagrama():
    """El ejemplo de referencia pide que el texto de la sección 3 use los mismos rótulos que las cajas."""
    with open(vf.RUTA, encoding="utf-8") as archivo:
        arquitectura = vf.leer_secciones(archivo.read())[3][1]
    for rotulo in ("Gemini (gemini-3.5-flash-lite)", "Chroma (astroturismo_real)", "servicio_rag",
                   "Skyfield", "Open-Meteo", "LangGraph", "FastAPI", "Docker Compose"):
        assert rotulo in arquitectura


def test_patrones_restaurados_leen_criterios_e_hitos(tmp_path):
    """En el ejemplo publicado los patrones quedaron como "([)]*)" y "NUMEROh": no leían nada."""
    ruta = tmp_path / "ficha.md"
    ruta.write_text(FICHA_MINIMA, encoding="utf-8")
    ficha = ficha_datos.cargar(str(ruta))
    assert [c["cubre"] for c in ficha["criterios"]] == [["RF-01"], ["RF-02", "RNF-01"], ["RNF-02"]]
    assert [(h["id"], h["horas"]) for h in ficha["hitos"]] == [("H1", 3.0), ("H2", 2.5), ("H3", 10.0)]
    assert (ficha["disponibles"], ficha["margen"]) == (20.0, 4.0)
    assert vfc.verificar_plan(ficha) == []


def test_diagrama_vacio_o_falso_y_rf_duplicado_son_errores(tmp_path, monkeypatch):
    monkeypatch.setattr(vf, "RAIZ", tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "diagrama.png").write_bytes(b"")
    errores, _ = vf.verificar(FICHA_MINIMA)
    assert any("vacio o no es PNG" in e for e in errores)
    (tmp_path / "docs" / "diagrama.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 10)
    assert vf.verificar(FICHA_MINIMA)[0] == []
    duplicada = FICHA_MINIMA.replace("- RF-03:", "- RF-02: otra cosa.\n- RF-03:")
    assert "RF-02 esta escrito mas de una vez" in vf.verificar(duplicada)[0]


@pytest.mark.parametrize("sangria, valida", [("  ", True), (" ", False), ("    ", False), ("\t", False)])
def test_revision_exige_dos_hallazgos_con_decision(tmp_path, sangria, valida):
    ruta = tmp_path / "revision.md"
    ruta.write_text(
        "# Revisión del alcance\nRevisor: X (autorrevisión)\nFecha: 2026-12-01\n"
        f"- Hallazgo 1 (criterio 4): CA-03 es vago.\n{sangria}Decisión: aceptado. Cambio: más preciso.\n"
        f"- Hallazgo 2: H5 es grande.\n{sangria}Decisión: rechazado. Motivo: se mide con CA-12.\n",
        encoding="utf-8")
    assert (vfc.verificar_revision(str(ruta)) == []) is valida
    assert re.search("falta", vfc.verificar_revision(str(tmp_path / "no.md"))[0])
