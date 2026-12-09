"""Ejecuta los escenarios de extremo a extremo por la interfaz, como una persona.

    python ejecutar_escenarios.py [--dos-veces]

Necesita la composición en marcha. Para no gastar cuota de Gemini se levanta en modo simulado:

    $env:SERVICIO_SIMULADO="1"; docker compose up -d --build --wait

(Compose usa la variable de la terminal antes que la del .env. Vaciar GEMINI_API_KEY en la terminal
no basta: Compose la toma igual del .env, así que el contenedor puede tener tu clave. En modo
simulado no se usa: embeddings y modelo son falsos y no se llama a Gemini.)

Diferencias con el ejemplo de referencia:
- No tiene la opción --destino api: la API de este proyecto no tiene una ruta equivalente a /noche
  (la interfaz une /luna y /nubes). Para mirar la API sola, usa verificar_servicio.py o /docs.
- Cada escenario es de tipo "pregunta" o "noche" (ver escenarios.py).
"""
import sys
import time

import httpx2

from escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}


def enviar(base, escenario):
    """Hace la petición por el camino de la interfaz que corresponda al tipo de escenario."""
    if escenario["tipo"] == "pregunta":
        return httpx2.get(base + "/preguntar", params={"texto": escenario["pregunta"]}, timeout=10)
    return httpx2.get(base + "/noche", params={"lugar": escenario["lugar"], "fecha": escenario["fecha"]}, timeout=10)


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (vacía: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {escenario['estado']}")
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {escenario['fuentes']}")
    return motivos


def correr():
    """Ejecuta todos los escenarios por la interfaz; devuelve un resultado por cada uno."""
    base = DESTINOS["interfaz"]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append({"id": e["id"], "categoria": e["categoria"], "estado": estado, "ms": ms,
                           "motivos": motivos, "cuerpo": cuerpo, "descripcion": e["descripcion"]})
    return resultados


def imprimir(resultados):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} {r['ms']:>4} ms  {r['descripcion']}")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual en dos corridas: estado y motivos (los milisegundos no)."""
    return [(r["id"], r["estado"], tuple(r["motivos"])) for r in resultados]


if __name__ == "__main__":
    primera = correr()
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr())
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
