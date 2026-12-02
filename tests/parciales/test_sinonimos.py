"""Bloque 39, componente "consulta_para_buscar": agrega el vocabulario del corpus a la consulta."""
import servicio  # noqa: F401  (agrega src/ al path)

from recuperacion import consulta_para_buscar

MOVILIDAD = "infraestructura para personas con movilidad reducida"


def test_silla_de_ruedas_agrega_movilidad_reducida():
    pregunta = "¿Puedo ir en silla de ruedas?"
    assert consulta_para_buscar(pregunta) == f"{pregunta} ({MOVILIDAD})"


def test_sin_coincidencia_devuelve_la_pregunta_intacta():
    assert consulta_para_buscar("¿Qué es una nebulosa?") == "¿Qué es una nebulosa?"


def test_no_repite_un_termino_que_la_pregunta_ya_trae():
    pregunta = f"silla de ruedas e {MOVILIDAD}"
    assert consulta_para_buscar(pregunta) == pregunta


def test_varios_terminos_van_separados_por_punto_y_coma():
    pregunta = "perro y silla de ruedas"
    assert consulta_para_buscar(pregunta) == f"{pregunta} ({MOVILIDAD}; permiten mascotas)"


def test_pregunta_vacia_o_none_devuelve_texto_vacio():
    assert consulta_para_buscar("") == ""
    assert consulta_para_buscar(None) == ""


def test_contrato_siempre_un_texto_que_empieza_con_la_pregunta():
    for pregunta in ("", "hola", "mi perro", "silla de ruedas y mi hija"):
        resultado = consulta_para_buscar(pregunta)
        assert isinstance(resultado, str)
        assert resultado.startswith(pregunta)
