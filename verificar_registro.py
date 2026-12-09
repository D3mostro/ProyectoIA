"""Verifica el registro de la ejecución completa (docs/registro_ejecucion.md).

    python verificar_registro.py

No necesita la solución levantada: comprueba el documento, no la composición. Seis comprobaciones:
REG-1 estructura, REG-2 secciones manuales escritas, REG-3 commit vigente, REG-4 cifras coherentes,
REG-5 respaldos declarados y REG-6 sin secretos.

Diferencia con el ejemplo de referencia: git se lee como UTF-8 (en Windows `text=True` usa cp1252).
"""
import re
import subprocess
import sys
from pathlib import Path

from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from escenarios import ESCENARIOS

REGISTRO = Path("docs/registro_ejecucion.md")
INICIO, FIN = "<!-- AUTO:INICIO -->", "<!-- AUTO:FIN -->"
SECCIONES = ["Qué se observó", "Qué no se probó", "Siguiente paso"]
MINIMO_CARACTERES = 40
COMMIT = re.compile(r"\| Commit del código \| ([0-9a-f]{7,40}) \(([^)]*)\) \|")
CIFRA = re.compile(r"Escenarios: (\d+) de (\d+) cumplidos")
FILA = re.compile(r"^\| (E-\d+) \| [^|]+ \| ([^|]+) \|$", re.M)
PRUEBAS = re.compile(r"Pruebas automáticas: (\d+) pasan, (\d+) fallan")


def leer():
    return REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else None


def seccion(texto, titulo):
    m = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m.group(1).strip() if m else None


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def estructura(texto):
    if INICIO not in texto or FIN not in texto:
        return False, "faltan las marcas AUTO:INICIO / AUTO:FIN"
    faltan = [s for s in SECCIONES if seccion(texto, s) is None]
    if faltan:
        return False, f"faltan las secciones {faltan}"
    return True, "zona automática y tres secciones manuales"


def manual_completo(texto):
    problemas = []
    for titulo in SECCIONES:
        cuerpo = seccion(texto, titulo) or ""
        if "[COMPLETAR]" in cuerpo:
            problemas.append(f"'{titulo}' sigue sin completar")
        elif len(cuerpo) < MINIMO_CARACTERES:
            problemas.append(f"'{titulo}' es demasiado breve")
    if problemas:
        return False, "; ".join(problemas)
    return True, "las tres secciones están escritas"


def commit_vigente(texto):
    m = COMMIT.search(texto)
    if not m:
        return False, "el registro no trae un commit del código"
    hash_, estado = m.groups()
    if estado != "sin cambios":
        return False, f"se ejecutó {estado}"
    codigo, _ = git("cat-file", "-e", f"{hash_}^{{commit}}")
    if codigo != 0:
        return False, f"el commit {hash_} no existe en este repositorio"
    _, cambios = git("diff", "--name-only", hash_, "HEAD")
    de_codigo = [f for f in cambios.splitlines() if not f.startswith("docs/")]
    if de_codigo:
        return False, f"el código cambió después de {hash_}: {de_codigo[:3]}"
    return True, f"{hash_} sigue siendo el código actual"


def cifras_coherentes(texto):
    m, p = CIFRA.search(texto), PRUEBAS.search(texto)
    if not (m and p):
        return False, "faltan las cifras de escenarios o de pruebas"
    cumplidos, total = int(m.group(1)), int(m.group(2))
    filas = FILA.findall(texto)
    pasan = sum(1 for _, r in filas if r.strip() == "pasa")
    problemas = []
    if total != len(ESCENARIOS):
        problemas.append(f"dice {total} escenarios y escenarios.py tiene {len(ESCENARIOS)}")
    if (len(filas), pasan) != (total, cumplidos):
        problemas.append(f"la tabla suma {pasan} de {len(filas)}, la cifra dice {cumplidos} de {total}")
    if int(p.group(2)) != 0:
        problemas.append(f"hay {p.group(2)} pruebas que fallan")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{cumplidos} de {total}; {p.group(1)} pruebas pasan"


def respaldos_declarados(texto):
    m = re.search(r"\| ([^|]+) \| respaldo \|", texto)
    if not m:
        return True, "no se usó ningún respaldo"
    componente = m.group(1).strip()
    limites = seccion(texto, "Qué no se probó") or ""
    falta = [p for p in (componente.lower(), "respaldo") if p not in limites.lower()]
    if falta:
        return False, f"'{componente}' corrió con respaldo y 'Qué no se probó' no nombra {falta}"
    return True, f"'{componente}' con respaldo, declarado en el registro"


def sin_secretos(texto):
    if CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto):
        return False, "el registro tiene forma de secreto"
    _, versionados = git("ls-files", ".env")
    if versionados:
        return False, ".env está en el repositorio"
    return True, "ningún valor con forma de secreto"


COMPROBACIONES = [
    ("REG-1", "estructura del registro", estructura),
    ("REG-2", "secciones manuales escritas", manual_completo),
    ("REG-3", "commit vigente", commit_vigente),
    ("REG-4", "cifras coherentes con la tabla", cifras_coherentes),
    ("REG-5", "respaldos declarados", respaldos_declarados),
    ("REG-6", "sin secretos", sin_secretos),
]


def ejecutar():
    texto = leer()
    if texto is None:
        print(f"FALLA REG-1 no existe {REGISTRO}")
        return False
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba(texto)
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
