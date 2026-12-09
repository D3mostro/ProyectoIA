"""Comprueba la cobertura de casos.py, ejecuta la tabla contra el servicio en marcha y
escribe docs/registro_pruebas.md (la evidencia de las pruebas de la API).

    uvicorn servicio.main:app --reload           # en otra terminal
    python registrar_pruebas.py                  # http://127.0.0.1:8000 por omisión

Con el servicio real gasta 1 embedding y 1 llamada a Gemini (V-01) y llama dos veces a Open-Meteo.
El registro que se entrega debe ser el de la última corrida, en modo real y con todo en PASA.

Diferencias con el ejemplo de referencia (vacíos verificados):
- La cobertura también exige identificadores únicos y al menos un caso válido por cada endpoint
  que publica el servicio (el ejemplo de referencia lo pide en el texto, pero su script no lo revisa). Los
  endpoints se leen de /openapi.json del servicio en marcha, no de una lista escrita a mano.
- El encabezado del registro dice el modo (real o simulado) y la colección, leídos de /salud.
- El registro se escribe junto a este archivo, no donde esté la terminal.
- Las barras "|" se reemplazan también en la descripción, no solo en la petición.
"""
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import httpx2

from casos import CASOS, ejecutar_caso

RUTA = Path(__file__).resolve().parent / "docs" / "registro_pruebas.md"
ESTADOS_OBLIGATORIOS = (404, 405, 422)
COLUMNAS = (
    "Caso", "Descripción", "Petición",
    "Esperado", "Obtenido", "Resultado",
)


def verificar_cobertura(casos, endpoints=()):
    errores = []
    validos = [c for c in casos if c["id"].startswith("V-")]
    invalidos = [c for c in casos if c["id"].startswith("I-")]
    if len(validos) < 3:
        errores.append(f"hay {len(validos)} casos validos y se piden 3")
    if len(invalidos) < 5:
        errores.append(f"hay {len(invalidos)} casos invalidos y se piden 5")
    esperados = {c["estado"] for c in invalidos}
    for estado in ESTADOS_OBLIGATORIOS:
        if estado not in esperados:
            errores.append(f"ningun caso invalido espera el estado {estado}")
    ids = [c["id"] for c in casos]
    for repetido in sorted({i for i in ids if ids.count(i) > 1}):
        errores.append(f"el caso {repetido} esta repetido")
    con_valido = {urlsplit(c["ruta"]).path for c in validos}
    for endpoint in sorted(set(endpoints) - con_valido):
        errores.append(f"ningun caso valido llama a {endpoint}")
    return errores


def describir(caso):
    cuerpo = caso.get("contenido")
    if cuerpo is None and "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    texto = f"{caso['metodo']} {caso['ruta']}"
    if cuerpo:
        corto = cuerpo if len(cuerpo) <= 40 else cuerpo[:40] + "..."
        texto += f" {corto}"
    return texto.replace("|", "/")


def registrar(base_url):
    """Ejecuta la tabla y escribe el registro. Devuelve (errores de cobertura, cumplidos, total)."""
    with httpx2.Client(base_url=base_url, timeout=60) as cliente:
        salud = cliente.get("/salud").json()
        endpoints = cliente.get("/openapi.json").json()["paths"]
        errores = verificar_cobertura(CASOS, endpoints)
        if errores:
            return errores, 0, len(CASOS)
        filas = []
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            filas.append((caso, ok, estado))
    cumplidos = sum(1 for _, ok, _ in filas if ok)
    lineas = [
        "# Registro de pruebas de la API",
        f"Fecha: {date.today()}",
        f"Servicio probado: {base_url} (cliente: httpx2; modo {salud.get('modo')}, "
        f"colección {salud.get('coleccion')}, {salud.get('chunks')} chunks)",
        f"Resultado: {cumplidos} de {len(filas)} casos cumplidos",
        "",
        "| " + " | ".join(COLUMNAS) + " |",
        "|" + "---|" * len(COLUMNAS),
    ]
    for caso, ok, estado in filas:
        veredicto = "PASA" if ok else "FALLA"
        lineas.append(
            f"| {caso['id']} | {caso['descripcion'].replace('|', '/')} "
            f"| {describir(caso)} | {caso['estado']} "
            f"| {estado} | {veredicto} |"
        )
    RUTA.parent.mkdir(exist_ok=True)
    RUTA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return [], cumplidos, len(filas)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    errores = verificar_cobertura(CASOS)
    try:
        if not errores:
            errores, cumplidos, total = registrar(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    for error in errores:
        print("ERROR:", error)
    if errores:
        sys.exit(1)
    print(f"Registro escrito en {RUTA.relative_to(RUTA.parent.parent)}: {cumplidos} de {total} casos")
    sys.exit(0 if cumplidos == total else 1)
