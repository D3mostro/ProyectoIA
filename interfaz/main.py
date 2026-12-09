"""Interfaz mínima del planificador de astroturismo (segundo servicio de la composición).

No es RF-07 (la interfaz con mapa, fuera de alcance): es una página de prueba para que una
familia o un revisor use la API sin curl. Recibe la pregunta o la noche, llama a la API por la
dirección de API_URL y devuelve lo que la API contestó, incluidos sus errores.

Diferencias con el ejemplo de referencia (fallos verificados):
- La espera es de 60 s y no de 5: una consulta real puede tardar más de 5 s (RNF-01 permite
  hasta 12 s y hay reintentos por cuota), y la interfaz respondía 502 con la API sana.
- Si la API responde un error que no es JSON, se devuelve igual con su código, en vez de fallar
  al leerlo.
- Además de la pregunta, la interfaz consulta la Luna y la nubosidad de una noche (/noche).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

API_URL = os.environ.get("API_URL", "http://api:8000")
ESPERA = 60
app = FastAPI(title="Interfaz del planificador de astroturismo", version="0.1.0")

PAGINA = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Planificador de astroturismo</title>
<style>body{font-family:sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}
input,select,button{font-size:1rem;margin:.2rem 0}pre{background:#f4f4f4;padding:1rem;white-space:pre-wrap}</style>
<h1>Planificador de astroturismo</h1>
<h2>Pregunta</h2>
<input id="q" size="50" placeholder="¿Qué observatorio de Vicuña acepta mascotas?">
<button onclick="preguntar()">Preguntar</button>
<h2>La noche</h2>
<select id="lugar"><option>Vicuña</option><option>Pisco Elqui</option><option>Combarbalá</option>
<option>Ovalle</option><option>San Pedro de Atacama</option></select>
<input id="fecha" type="date"> <button onclick="noche()">Ver Luna y nubes</button>
<pre id="r"></pre>
<script>
document.getElementById("fecha").valueAsDate = new Date();
async function mostrar(url) {
  document.getElementById("r").textContent = "Consultando...";
  const r = await fetch(url);
  document.getElementById("r").textContent = JSON.stringify(await r.json(), null, 2);
}
function preguntar() {
  mostrar("/preguntar?texto=" + encodeURIComponent(document.getElementById("q").value));
}
function noche() {
  const lugar = encodeURIComponent(document.getElementById("lugar").value);
  mostrar("/noche?lugar=" + lugar + "&fecha=" + document.getElementById("fecha").value);
}
</script>"""


def llamar(ruta, cuerpo=None):
    """Llama a la API y devuelve (código, JSON). Los errores de la API pasan tal cual."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(API_URL + ruta, data=datos, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=ESPERA) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        texto = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(texto)
        except ValueError:
            return e.code, {"codigo": f"http_{e.code}", "mensaje": texto[:200]}
    except OSError:
        return 502, {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."}


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str = ""):
    codigo, datos = llamar("/consulta", {"pregunta": texto})
    return JSONResponse(datos, status_code=codigo)


@app.get("/noche")
def noche(lugar: str, fecha: str):
    parametros = urllib.parse.urlencode({"fecha": fecha})
    codigo_luna, luna = llamar(f"/luna?{parametros}")
    codigo_nubes, nubes = llamar("/nubes?" + urllib.parse.urlencode({"lugar": lugar, "fecha": fecha}))
    codigo = max(codigo_luna, codigo_nubes)
    return JSONResponse({"luna": luna, "nubes": nubes}, status_code=codigo)
