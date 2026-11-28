"""Gate 2 (27-11): la reserva solo se ejecuta si el grafo se reanuda con True. Sin API."""
from unittest.mock import patch

import pytest

import agente_con_herramientas as agente_mod
from grafo_reserva import construir_grafo_reserva, pendiente, resolver_reserva, solicitar_reserva

RESERVA = ("Observatorio Mamalluca", "2026-12-14", 2)


@pytest.fixture
def app_y_hechas():
    hechas = []
    app = construir_grafo_reserva(lambda *datos: hechas.append(datos) or "hecha")
    return app, hechas


def test_el_grafo_se_detiene_antes_de_reservar(app_y_hechas):
    app, hechas = app_y_hechas
    config, solicitud = solicitar_reserva(app, *RESERVA)
    assert solicitud == {"motivo": "aprobar reserva de cupos en un observatorio", "observatorio": RESERVA[0],
                         "fecha": RESERVA[1], "personas": RESERVA[2]}
    assert app.get_state(config).next == ("supervisar",)
    assert hechas == []  # nada se ejecuta mientras espera


@pytest.mark.parametrize("decision, esperado", [(True, [RESERVA]), (False, [])])
def test_solo_true_ejecuta(app_y_hechas, decision, esperado):
    app, hechas = app_y_hechas
    config, solicitud = solicitar_reserva(app, *RESERVA)
    resultado = resolver_reserva(app, config, decision, solicitud)
    assert resultado["aprobado"] is decision and hechas == esperado


def test_un_texto_no_aprueba(app_y_hechas):
    app, hechas = app_y_hechas
    config, solicitud = solicitar_reserva(app, *RESERVA)
    with pytest.raises(TypeError):
        resolver_reserva(app, config, "no", solicitud)  # "no" es verdadero en Python
    assert hechas == [] and pendiente(app, config) is not None  # sigue esperando


def test_no_se_aprueba_dos_veces_ni_otra_reserva(app_y_hechas):
    app, hechas = app_y_hechas
    config, solicitud = solicitar_reserva(app, *RESERVA)
    with pytest.raises(ValueError):
        resolver_reserva(app, config, True, {**solicitud, "personas": 20})  # no es la revisada
    resolver_reserva(app, config, True, solicitud)
    with pytest.raises(ValueError):
        resolver_reserva(app, config, True, solicitud)  # ya no hay nada pendiente
    assert hechas == [RESERVA]


def test_cada_solicitud_tiene_su_thread(app_y_hechas):
    app, _ = app_y_hechas
    c1, _ = solicitar_reserva(app, *RESERVA)
    c2, _ = solicitar_reserva(app, *RESERVA)
    assert c1["configurable"]["thread_id"] != c2["configurable"]["thread_id"]


@pytest.mark.parametrize("aprobado", [True, False])
def test_la_herramienta_del_agente_pasa_por_el_grafo(aprobado):
    agente_mod.registro_aprobaciones.clear()
    with patch.object(agente_mod, "esperar_aprobacion", return_value=aprobado):
        observacion = agente_mod.reservar_cupo_observatorio.invoke(
            {"observatorio": "Mamalluca", "fecha": "2026-12-14", "personas": 2})
    registro = agente_mod.registro_aprobaciones[0]
    assert registro["thread_id"].startswith("reserva-") and registro["aprobado"] is aprobado
    config = {"configurable": {"thread_id": registro["thread_id"]}}
    estado = agente_mod.GRAFO_RESERVAS.get_state(config)
    assert estado.next == () and estado.values["aprobado"] is aprobado  # la decisión quedó en el grafo
    assert ("aprobada, 2 cupos" in observacion) is aprobado
