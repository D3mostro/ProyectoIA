"""Ejecuta la tabla de casos.py contra el servicio en marcha, con un cliente HTTP real.

    uvicorn servicio.main:app --reload           # en otra terminal
    python cliente_externo.py                    # http://127.0.0.1:8000 por omisión
    python cliente_externo.py http://127.0.0.1:8001

Con el servicio real, V-01 gasta 1 embedding y 1 llamada a Gemini; V-04 y I-11 llaman a
Open-Meteo. Para probar sin cuota, arranca el servicio con SERVICIO_SIMULADO=1.

Diferencias con el ejemplo de referencia: la comprobación previa de /salud dice en qué modo está el servicio
(real o simulado) y con qué colección, para no confundir una corrida simulada con una real.
"""
import sys

import httpx2

from casos import CASOS, ejecutar_caso


def main(base_url):
    # Comprobación de salud antes de ejecutar todos los casos
    with httpx2.Client(base_url=base_url, timeout=5) as chk:
        res = chk.get("/salud")
        if res.status_code != 200:
            print(f"El servicio respondió con estado {res.status_code} en /salud.")
            return False
        salud = res.json()
        print(f"Servicio en {base_url}: modo {salud.get('modo')}, colección {salud.get('coleccion')}, "
              f"{salud.get('chunks')} chunks\n")
    cumplidos = 0
    # timeout de 60 s: una consulta real puede esperar reintentos por cuota antes de responder
    with httpx2.Client(base_url=base_url, timeout=60) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            veredicto = "PASA " if ok else "FALLA"
            print(
                f"{veredicto} {caso['id']} {caso['metodo']} "
                f"{caso['ruta']} -> esperado {caso['estado']}, "
                f"obtenido {estado}"
            )
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    sys.exit(0 if resultado else 1)
