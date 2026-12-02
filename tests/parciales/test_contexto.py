"""Bloque 39, componente "formatear_contexto": arma el contexto numerado y el mapa numero -> fuente."""
import servicio  # noqa: F401  (agrega src/ al path)
from langchain_core.documents import Document

from recuperacion import formatear_contexto


def doc(texto, fuente="a.txt"):
    return Document(page_content=texto, metadata={"fuente": fuente})


def test_numera_cada_chunk_desde_uno():
    contexto, citas = formatear_contexto([doc("Uno.", "a.txt"), doc("Dos.", "b.txt")])
    assert contexto == "[1] Uno.\n\n[2] Dos."
    assert citas == {1: "a.txt", 2: "b.txt"}


def test_chunk_sin_fuente_queda_como_desconocida():
    _, citas = formatear_contexto([Document(page_content="Uno.", metadata={})])
    assert citas == {1: "desconocida"}


def test_sin_chunks_el_contexto_y_las_citas_quedan_vacios():
    assert formatear_contexto([]) == ("", {})


def test_el_numero_sigue_el_orden_de_entrada():
    _, citas = formatear_contexto([doc("x", "z.txt"), doc("y", "a.txt")])
    assert list(citas.items()) == [(1, "z.txt"), (2, "a.txt")]


def test_contrato_texto_y_mapa_de_numero_a_fuente():
    for chunks in ([], [doc("Uno.")], [doc("Uno."), doc("Dos.", "b.txt")]):
        contexto, citas = formatear_contexto(chunks)
        assert isinstance(contexto, str)
        assert set(citas) == set(range(1, len(chunks) + 1))
        assert all(isinstance(n, int) and isinstance(f, str) for n, f in citas.items())
