"""Bloque 41: el generador conserva lo manual y el verificador detecta un registro incoherente."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import registrar_ejecucion as rg  # noqa: E402
import verificar_registro as vr  # noqa: E402
from escenarios import ESCENARIOS  # noqa: E402

SECCIONES_OK = ("## Qué se observó\n" + "Las respuestas llegaron en el primer intento y sin errores. " * 2 +
                "\n\n## Qué no se probó\n" + "El modelo real: todas las respuestas son simuladas, sin red. " * 2 +
                "\n\n## Siguiente paso\n" + "Agregar un escenario con otra orden de inyección. " * 2 + "\n")


def registro(cumplidos=None, fallan=0, filas=None, componentes="| Modelo | simulado | falso |"):
    total = len(ESCENARIOS)
    cumplidos = total if cumplidos is None else cumplidos
    filas = filas if filas is not None else [f"| {e['id']} | x | pasa |" for e in ESCENARIOS]
    zona = (f"| Commit del código | abc1234 (sin cambios) |\n{componentes}\n"
            f"- Escenarios: {cumplidos} de {total} cumplidos (por la interfaz).\n"
            f"- Pruebas automáticas: 10 pasan, {fallan} fallan.\n" + "\n".join(filas))
    return f"# Registro\n\n{vr.INICIO}\n{zona}\n{vr.FIN}\n\n{SECCIONES_OK}"


def test_armar_reemplaza_la_zona_y_conserva_lo_manual():
    previo = f"# R\n{rg.INICIO}\nzona vieja\n{rg.FIN}\n\n## Qué se observó\nmi nota a mano\n"
    nuevo = rg.armar("zona nueva", previo)
    assert "zona nueva" in nuevo and "zona vieja" not in nuevo
    assert nuevo.endswith("## Qué se observó\nmi nota a mano\n")


def test_armar_sin_registro_previo_deja_las_secciones_por_completar():
    assert rg.armar("zona", "").count("[COMPLETAR]") == 3


def test_un_registro_bien_formado_pasa_la_estructura_y_las_cifras():
    texto = registro()
    assert vr.estructura(texto)[0] and vr.manual_completo(texto)[0] and vr.cifras_coherentes(texto)[0]


def test_detecta_una_seccion_sin_completar():
    texto = registro().replace("Agregar un escenario con otra orden de inyección. " * 2, "[COMPLETAR] x")
    assert not vr.manual_completo(texto)[0]


def test_detecta_una_tabla_editada_a_mano():
    filas = [f"| {e['id']} | x | pasa |" for e in ESCENARIOS]
    filas[0] = f"| {ESCENARIOS[0]['id']} | x | falta algo |"
    assert not vr.cifras_coherentes(registro(filas=filas))[0]


def test_detecta_pruebas_que_fallan():
    assert not vr.cifras_coherentes(registro(fallan=2))[0]


def test_un_respaldo_debe_nombrarse_en_lo_que_no_se_probo():
    texto = registro(componentes="| Modelo | respaldo | falso |")
    assert not vr.respaldos_declarados(texto)[0]


def test_detecta_un_valor_con_forma_de_secreto():
    texto = registro() + "\nMI_API_KEY=valorinventado123\n"
    assert not vr.sin_secretos(texto)[0]
    assert rg.con_forma_de_secreto(texto)
