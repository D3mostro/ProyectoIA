"""Verifica las secciones 1 a 3 de docs/ficha_diseno_funcional.md.

Código del ejemplo de referencia con estos cambios (fallos comprobados el 25-11 y el 30-11):
- Rutas desde la raíz del repo (como preflight.py): funciona desde cualquier carpeta y en pytest.
- El diagrama debe ser un PNG o JPG real y no vacío: el ejemplo de referencia aceptaba un archivo de 0 bytes.
- Un RF escrito dos veces es un error: el ejemplo de referencia lo contaba una vez (dict) sin avisar.

    python src/verificar_ficha.py
"""
import os
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA = str(RAIZ / "docs" / "ficha_diseno_funcional.md")
FIRMAS_IMAGEN = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
SECCIONES = {
    1: "problema",
    2: "requerimientos",
    3: "arquitectura",
    4: "criterios",
    5: "plan",
}
MAX_IMPRESCINDIBLES = 5
PALABRAS_SOLUCION = [
    "chatbot",
    "rag",
    "modelo",
    "inteligencia artificial",
    "llm",
]


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(
        c for c in sin_tildes if unicodedata.category(c) != "Mn"
    ).lower()


def leer_secciones(texto):
    secciones = {}
    for bloque in re.split(r"(?m)^## ", texto)[1:]:
        encabezado, _, cuerpo = bloque.partition("\n")
        m = re.match(r"(\d)\.", encabezado.strip())
        if m:
            secciones[int(m.group(1))] = (
                normalizar(encabezado),
                cuerpo.strip(),
            )
    return secciones


def verificar(texto):
    errores, avisos = [], []
    secciones = leer_secciones(texto)
    for numero, clave in SECCIONES.items():
        if numero not in secciones or clave not in secciones[numero][0]:
            errores.append(f"falta la seccion {numero} ({clave})")
    for numero in (1, 2, 3):
        if numero in secciones and "[COMPLETAR" in secciones[numero][1]:
            errores.append(
                f"la seccion {numero} todavia tiene marcas [COMPLETAR]"
            )
    if errores:
        return errores, avisos

    problema = normalizar(secciones[1][1])
    for palabra in PALABRAS_SOLUCION:
        if re.search(rf"\b{palabra}\b", problema):
            avisos.append(
                f"el problema menciona la solucion ('{palabra}')"
            )

    req = secciones[2][1]
    lineas_rf = re.findall(r"(?m)^- (RF-\d{2}): (.+)$", req)
    rf = dict(lineas_rf)
    for rid in sorted({r for r, _ in lineas_rf if [x for x, _ in lineas_rf].count(r) > 1}):
        errores.append(f"{rid} esta escrito mas de una vez")
    rnf = dict(re.findall(r"(?m)^- (RNF-\d{2}): (.+)$", req))
    if len(rf) < 3:
        errores.append(f"hay {len(rf)} RF y se piden al menos 3")
    if len(rnf) < 2:
        errores.append(f"hay {len(rnf)} RNF y se piden al menos 2")
    for rid, texto_rnf in rnf.items():
        if not re.search(r"\d", texto_rnf):
            errores.append(
                f"{rid} no tiene ningun numero: no se puede comprobar"
            )

    cajones = {}
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{nombre}:\s*(.*)$", req)
        cajones[nombre] = (
            re.findall(r"RF-\d{2}", m.group(1)) if m else []
        )
        if not m:
            errores.append(f"falta la linea '{nombre}:' en el alcance")
    if not cajones["Imprescindible"]:
        errores.append("el MVP no tiene ningun RF imprescindible")
    n_imp = len(cajones["Imprescindible"])
    if n_imp > MAX_IMPRESCINDIBLES:
        errores.append(
            f"el MVP tiene {n_imp} imprescindibles "
            f"(maximo orientativo: {MAX_IMPRESCINDIBLES})"
        )
    clasificados = [r for lista in cajones.values() for r in lista]
    for rid in clasificados:
        if rid not in rf:
            errores.append(
                f"{rid} aparece en el alcance pero no esta definido"
            )
    for rid in rf:
        veces = clasificados.count(rid)
        if veces != 1:
            errores.append(
                f"{rid} debe estar en exactamente un cajon "
                f"(esta en {veces})"
            )

    arquitectura = secciones[3][1]
    imagenes = re.findall(
        r"docs/[\w\-./]+\.(?:png|jpg|jpeg)", arquitectura
    )
    if not imagenes:
        errores.append(
            "la seccion 3 no referencia ningun diagrama en docs/"
        )
    for ruta in imagenes:
        completa = RAIZ / ruta
        if not completa.exists():
            errores.append(
                f"el diagrama {ruta} no existe en el repositorio"
            )
        elif not completa.read_bytes()[:8].startswith(FIRMAS_IMAGEN):
            errores.append(f"el diagrama {ruta} esta vacio o no es PNG/JPG")
    return errores, avisos


if __name__ == "__main__":
    if not os.path.exists(RUTA):
        sys.exit(
            f"No existe {RUTA}. "
            "Ejecuta el script desde la raiz del repositorio."
        )
    with open(RUTA, encoding="utf-8") as archivo:
        errores, avisos = verificar(archivo.read())
    for aviso in avisos:
        print("AVISO:", aviso)
    for error in errores:
        print("ERROR:", error)
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    print("Ficha verificada: secciones 1 a 3 completas")
