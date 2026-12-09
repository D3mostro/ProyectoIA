"""Levanta la composición, la comprueba de punta a punta y la apaga, pase lo que pase.

    python verificar_stack.py

Usa el .env de la raíz. Con SERVICIO_SIMULADO=1 no gasta cuota; con 0 y tu clave, la tabla de
casos gasta 1 embedding y 1 llamada a Gemini (V-01) y la interfaz otro tanto (STK-5).
Los puertos 8000 y 8080 deben estar libres (detén uvicorn si lo dejaste corriendo).

Diferencias con el ejemplo de referencia: esperas de 60 s (una consulta real puede tardar más de 5 s), la
pregunta es del proyecto, STK-4 muestra el modo y si hay clave, y STK-6 nombra los casos que fallan.
"""
import json
import subprocess
import sys
from pathlib import Path

import httpx2

from casos import CASOS, ejecutar_caso

RAIZ = Path(__file__).resolve().parent
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
PREGUNTA = "¿Qué observatorio de Vicuña acepta mascotas?"
ESPERA = 60


def compose(*args):
    r = subprocess.run(["docker", "compose", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=RAIZ)
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def configuracion_valida():
    codigo, texto = compose("config", "--quiet")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "compose.yaml es valido"


def arranca():
    codigo, texto = compose("up", "-d", "--build", "--wait", "--wait-timeout", "300")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


def servicios_sanos():
    _, texto = compose("ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln.strip()]
    estados = {f["Service"]: f.get("Health") or f["State"] for f in filas}
    ok = bool(estados) and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


def api_responde():
    r = httpx2.get(API + "/salud", timeout=10)
    datos = r.json()
    resumen = {k: datos.get(k) for k in ("estado", "modo", "modelo", "coleccion", "chunks")}
    return r.status_code == 200, f"GET {API}/salud -> {resumen}"


def interfaz_llega_a_api():
    r = httpx2.get(INTERFAZ + "/preguntar", params={"texto": PREGUNTA}, timeout=ESPERA)
    ok = r.status_code == 200 and "fuentes" in r.json()
    return ok, f"estado {r.status_code}: {r.text[:80]}"


def casos_pasan():
    with httpx2.Client(base_url=API, timeout=ESPERA) as cliente:
        resultados = [(c["id"], *ejecutar_caso(cliente, c)) for c in CASOS]
    fallan = [f"{id_} ({estado})" for id_, ok, estado, _ in resultados if not ok]
    bien = len(CASOS) - len(fallan)
    return not fallan, f"{bien} de {len(CASOS)} casos en la API" + (f"; fallan {fallan}" if fallan else "")


def baja_limpia():
    compose("down")
    _, restantes = compose("ps", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


COMPROBACIONES = [
    ("STK-1", "compose.yaml valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "la interfaz llega a la API", interfaz_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:
                break
    finally:
        compose("down")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
