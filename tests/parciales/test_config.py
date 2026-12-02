"""Bloque 39, componente "configuración": entorno y si hay clave, sin revelarla.

Cada prueba fija las variables que necesita con monkeypatch: ninguna depende de tu terminal.
"""
from servicio import config


def test_entorno_por_omision_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_entorno_ignora_mayusculas_y_espacios(monkeypatch):
    monkeypatch.setenv("ENTORNO", "  PRODUCCION ")
    assert config.entorno() == "produccion"


def test_entorno_desconocido_cae_en_desarrollo(monkeypatch):
    monkeypatch.setenv("ENTORNO", "staging")
    assert config.entorno() == "desarrollo"


def test_sin_clave_el_modelo_no_esta_configurado(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True


def test_clave_vacia_o_en_blanco_cuenta_como_ausente(monkeypatch):
    for valor in ("", "   "):
        monkeypatch.setenv("GEMINI_API_KEY", valor)
        assert config.modelo_configurado() is False


def test_contrato_entorno_es_uno_de_los_conocidos_y_la_clave_es_un_booleano(monkeypatch):
    for valor in (None, "", "produccion", "raro"):
        if valor is None:
            monkeypatch.delenv("ENTORNO", raising=False)
        else:
            monkeypatch.setenv("ENTORNO", valor)
        assert config.entorno() in config.ENTORNOS
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    resultado = config.modelo_configurado()
    assert isinstance(resultado, bool)
    assert "clave-de-prueba" not in str(resultado)
