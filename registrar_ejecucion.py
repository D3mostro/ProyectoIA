"""Genera docs/registro_ejecucion.md con la evidencia de una corrida.

    python registrar_ejecucion.py

Necesita la composición en marcha (modo simulado, ver ejecutar_escenarios.py) y el código confirmado
en git. Escribe solo la zona automática (entre AUTO:INICIO y AUTO:FIN): lo que escribas fuera se conserva.

Diferencias con el ejemplo de referencia:
- Los componentes son los de este proyecto, y cada modo (real, simulado) lo declara COMPONENTES.
- Lee la salida de git, Docker y pytest como UTF-8 (en Windows `text=True` usa cp1252).
- Ninguna pieza usó respaldo: el modelo real ya existe (se probó con la API real) y el modo simulado es
  una decisión de diseño visible en /salud ("modo": "simulado"), así que no hay docs/respaldos.md.
"""
import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import ASIGNACION, CLAVE_GOOGLE

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

# Lo declara una persona. Cada pieza es "real", "simulado" o "respaldo".
COMPONENTES = [
    ("Interfaz web", "real", "contenedor astroturismo/interfaz"),
    ("API", "real", "contenedor astroturismo/api (SERVICIO_SIMULADO=1)"),
    ("Recuperación", "simulado", "Chroma con embeddings falsos (DeterministicFakeEmbedding) sobre corpus/*.md"),
    ("Modelo", "simulado", "modelo falso de servicio_rag.preparar_simulado, sin red ni clave"),
    ("Filtro de inyección", "real", "src/seguridad_rag.py, patrones de texto"),
    ("Luna", "real", "Skyfield con data/de421.bsp, calculada en el contenedor"),
    ("Nubosidad", "real", "Open-Meteo: no se llama, los escenarios usan fechas pasadas"),
]

PARTE_MANUAL = """## Qué se observó
[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó
[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso
[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    _, cambios = comando("git", "status", "--porcelain", "--", ".", f":!{REGISTRO}")
    return f"{hash_corto} ({'con cambios sin confirmar' if cambios else 'sin cambios'})"


def imagenes():
    _, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln.startswith("{")]
    return ", ".join(f"{f['Image']} ({f['Health'] or f['State']})" for f in filas)


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    return int(pasan.group(1)) if pasan else 0, int(fallan.group(1)) if fallan else 0


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [ln for ln in BITACORA.read_text(encoding="utf-8").splitlines() if ln.startswith("| ") and ln[2].isdigit()]
    return len(filas), sum(1 for ln in filas if "| conservar |" in ln)


def zona_automatica():
    resultados = ee.correr()
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución", "",
        "| Campo | Valor |", "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Imágenes | {imagenes()} |",
        "",
        "## Componentes", "",
        "| Componente | Modo | Detalle |", "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in COMPONENTES]
    lineas += [
        "",
        "## Resultados", "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |", "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"]).replace("|", "/")
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))


def armar(zona, previo):
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: ejecuta docker compose up -d")
        return 1
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona_automatica(), previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribio.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8", newline="\n")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
