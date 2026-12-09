"""Arranca la imagen, comprueba su comportamiento y la elimina, pase lo que pase.

    docker build -t astroturismo:0.1 .
    python verificar_imagen.py                  # astroturismo:0.1 por omisión
    python verificar_imagen.py astroturismo:0.2

El contenedor arranca en modo simulado (SERVICIO_SIMULADO=1): no lleva clave ni índice, así
que no gasta cuota. La clave y el índice se entregan desde fuera en compose.yaml.
V-04 de la tabla llama a Open-Meteo: el contenedor necesita salida a internet.

Diferencias con el ejemplo de referencia (vacíos verificados):
- Si "docker run" falla (puerto 8099 ocupado, nombre en uso), se informa el error de Docker en
  vez de seguir y fallar después con un mensaje que no dice la causa.
- Las esperas son de 60 s y no de 20: importar LangChain y Chroma tarda, más en Windows.
- IMG-4 busca .env en todo /app y además que vectorstore/ venga vacío: el índice guarda el texto
  del corpus turístico, que no se publica.
"""
import subprocess
import sys
import time

import httpx2

from casos import CASOS, ejecutar_caso

IMAGEN = sys.argv[1] if len(sys.argv) > 1 else "astroturismo:0.1"
NOMBRE = "verificacion-imagen"
PUERTO = 8099
BASE = f"http://127.0.0.1:{PUERTO}"
ESPERA = 60


def docker(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def arrancar():
    codigo, salida = docker("run", "-d", "--name", NOMBRE, "-p", f"{PUERTO}:8000",
                            "-e", "SERVICIO_SIMULADO=1", IMAGEN)
    if codigo != 0:
        raise RuntimeError(f"docker run falló: {salida.splitlines()[-1] if salida else codigo}")


def esperar(url, segundos=ESPERA):
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            if httpx2.get(url, timeout=2).status_code == 200:
                return True
        except httpx2.HTTPError:
            pass
        time.sleep(0.5)
    return False


def existe_imagen():
    codigo, _ = docker("image", "inspect", IMAGEN)
    if codigo != 0:
        return False, f"no existe la imagen {IMAGEN}"
    return True, f"imagen {IMAGEN}"


def responde_salud():
    arrancar()
    esperado = esperar(BASE + "/salud")
    return esperado, f"GET /salud en el puerto {PUERTO}"


def usuario_comun():
    _, uid = docker("exec", NOMBRE, "id", "-u")
    return uid != "0", f"uid del proceso: {uid}"


def sin_claves():
    _, listado = docker("exec", NOMBRE, "ls", "-a", "/app")
    archivos = listado.split()
    _, envs = docker("exec", NOMBRE, "find", "/app", "-name", ".env*")
    _, indice = docker("exec", NOMBRE, "ls", "-A", "/app/vectorstore")
    ok = not envs and ".git" not in archivos and not indice
    detalle = f"contenido de /app: {archivos}"
    if envs or indice:
        detalle += f"; .env: {envs.split() or 'no'}; vectorstore: {indice.split() or 'vacío'}"
    return ok, detalle


def casos_pasan():
    with httpx2.Client(base_url=BASE, timeout=ESPERA) as cliente:
        resultados = [(c["id"], *ejecutar_caso(cliente, c)) for c in CASOS]
    fallan = [f"{id_} ({estado})" for id_, ok, estado, _ in resultados if not ok]
    bien = len(CASOS) - len(fallan)
    return not fallan, f"{bien} de {len(CASOS)} casos" + (f"; fallan {fallan}" if fallan else "")


def con_salud():
    plantilla = "{{if .State.Health}}{{.State.Health.Status}}{{else}}sin healthcheck{{end}}"
    estado = ""
    for _ in range(ESPERA):
        _, estado = docker("inspect", "-f", plantilla, NOMBRE)
        if estado in ("healthy", "unhealthy", "sin healthcheck"):
            break
        time.sleep(1)
    return estado == "healthy", f"estado de salud: {estado}"


COMPROBACIONES = [
    ("IMG-1", "la imagen existe", existe_imagen),
    ("IMG-2", "el contenedor responde en /salud", responde_salud),
    ("IMG-3", "no corre como administrador", usuario_comun),
    ("IMG-4", "sin claves, git ni indice dentro", sin_claves),
    ("IMG-5", "la tabla de casos pasa", casos_pasan),
    ("IMG-6", "el contenedor se declara sano", con_salud),
]


def ejecutar():
    cumplidas = 0
    try:
        docker("rm", "-f", NOMBRE)
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:  # sin imagen o sin contenedor no hay nada más que revisar
                break
    finally:
        docker("rm", "-f", NOMBRE)
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
