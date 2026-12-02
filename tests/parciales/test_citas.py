"""Bloque 39, componentes "extraer_citas" y "validar_citas": separan citas reales de inventadas."""
import servicio  # noqa: F401  (agrega src/ al path)

from recuperacion import extraer_citas, validar_citas


def test_extrae_citas_en_orden_de_aparicion():
    assert extraer_citas("Según [2] y luego [1].") == [2, 1]


def test_reconoce_las_formas_pegadas_y_con_coma():
    assert extraer_citas("[1][2]") == [1, 2]
    assert extraer_citas("[1, 3]") == [1, 3]


def test_no_repite_una_cita():
    assert extraer_citas("[1] dice A y [1] dice B.") == [1]


def test_sin_citas_y_rangos_devuelven_lista_vacia():
    assert extraer_citas("Sin fuentes.") == []
    assert extraer_citas("Ver [1-3].") == []


def test_separa_validas_de_inventadas():
    validas, invalidas = validar_citas("Según [1] y [3].", {1: "a.txt", 2: "b.txt"})
    assert validas == {1: "a.txt"}
    assert invalidas == [3]


def test_contrato_validas_es_un_mapa_e_invalidas_una_lista_de_numeros():
    for respuesta in ("", "[1]", "[1][9]", "[9]"):
        validas, invalidas = validar_citas(respuesta, {1: "a.txt"})
        assert isinstance(validas, dict)
        assert all(isinstance(n, int) and isinstance(f, str) for n, f in validas.items())
        assert isinstance(invalidas, list)
        assert all(isinstance(n, int) for n in invalidas)
        assert not set(validas) & set(invalidas)
