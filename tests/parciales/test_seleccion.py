"""Bloque 39, componente "seleccionar_chunks": elige los k chunks y limita las fichas de oferentes."""
import servicio  # noqa: F401  (agrega src/ al path)
from langchain_core.documents import Document

from recuperacion import seleccionar_chunks


def doc(fuente):
    return Document(page_content="texto", metadata={"fuente": fuente})


FICHA = "oferentes_cielos_chile/a.txt"
OTRA_FICHA = "oferentes_cielos_chile/b.txt"
GENERAL = "originales/vialactea.txt"
OTRO = "originales/eclipse.txt"


def fuentes(docs):
    return [d.metadata["fuente"] for d in docs]


def test_toma_los_k_primeros_en_orden():
    candidatos = [doc(f"originales/{n}.txt") for n in "abcde"]
    assert fuentes(seleccionar_chunks(candidatos, "¿Qué es una nebulosa?", 3)) == [
        "originales/a.txt", "originales/b.txt", "originales/c.txt"]


def test_sin_intencion_de_oferente_deja_una_sola_ficha():
    candidatos = [doc(FICHA), doc(OTRA_FICHA), doc(GENERAL), doc(OTRO)]
    elegidos = seleccionar_chunks(candidatos, "¿Qué es una nebulosa?", 3)
    assert fuentes(elegidos) == [FICHA, GENERAL, OTRO]


def test_pregunta_de_donde_no_limita_las_fichas():
    candidatos = [doc(FICHA), doc(OTRA_FICHA), doc(GENERAL)]
    elegidos = seleccionar_chunks(candidatos, "¿Dónde reservo un tour?", 3)
    assert fuentes(elegidos) == [FICHA, OTRA_FICHA, GENERAL]


def test_sin_candidatos_devuelve_lista_vacia():
    assert seleccionar_chunks([], "¿Qué es una nebulosa?", 3) == []


def test_contrato_lista_de_documentos_sin_pasar_de_k():
    candidatos = [doc(FICHA), doc(OTRA_FICHA), doc(GENERAL), doc(OTRO)]
    for pregunta in ("¿Qué es una nebulosa?", "¿Dónde reservo un tour?", "", None):
        for k in (1, 3, 10):
            elegidos = seleccionar_chunks(candidatos, pregunta, k)
            assert isinstance(elegidos, list)
            assert all(isinstance(d, Document) for d in elegidos)
            assert len(elegidos) <= k
