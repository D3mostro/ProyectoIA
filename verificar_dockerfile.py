"""Bloque 37: revisa las reglas del Dockerfile y del .dockerignore sin construir la imagen.

    python verificar_dockerfile.py              # Dockerfile de la raíz
    python verificar_dockerfile.py otro.Dockerfile

Diferencias con la página (fallos o vacíos verificados):
- DF-5 revisaba solo el primer nombre de cada ENV: con "ENV A=1 GEMINI_API_KEY=x" no veía la
  clave. Aquí se revisan todos los nombres de la línea, en sus dos formas (A=1 B=2 y A valor).
- DF-6 exige además "vectorstore": el índice de Chroma guarda el texto del corpus turístico, que
  no se publica, y una imagen se comparte como un archivo.
- DF-8 (nueva): ningún "COPY . .", que copia el proyecto entero y es la vía más corta para que un
  .env entre a la imagen. La página lo da como error frecuente, pero no lo revisaba.
- Las rutas se leen junto a este archivo, no donde esté la terminal, y el .dockerignore es el de
  la carpeta del Dockerfile revisado (Bloque 38: la interfaz tiene el suyo en interfaz/).
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SECRETOS = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
IGNORAR_MINIMO = (".env", ".git", ".venv", "vectorstore")
CARPETA = RAIZ  # carpeta de construcción; ejecutar() la cambia a la del Dockerfile revisado


def leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as archivo:
            return archivo.read()
    except FileNotFoundError:
        return None


def instrucciones(texto):
    """Devuelve [(INSTRUCCION, argumentos)] sin comentarios."""
    unido = re.sub(r"\\\r?\n", " ", texto)
    resultado = []
    for linea in unido.splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#"):
            nombre, _, resto = linea.partition(" ")
            resultado.append((nombre.upper(), resto.strip()))
    return resultado


def base_fija(ins):
    desde = [r for n, r in ins if n == "FROM"]
    if not desde:
        return False, "no hay instruccion FROM"
    imagen = desde[0].split()[0]
    etiqueta = imagen.partition(":")[2]
    if not etiqueta or etiqueta == "latest":
        return False, f"{imagen} no fija una version"
    return True, f"imagen base {imagen}"


def dependencias_antes(ins):
    pos = {"req": None, "pip": None, "codigo": None}
    for i, (nombre, resto) in enumerate(ins):
        if nombre == "COPY" and "requirements" in resto:
            clave = "req"
        elif nombre == "RUN" and "pip install" in resto:
            clave = "pip"
        elif nombre == "COPY":
            clave = "codigo"
        else:
            continue
        if pos[clave] is None:
            pos[clave] = i
    if pos["pip"] is None:
        return False, "no hay RUN pip install"
    if pos["codigo"] is not None and pos["codigo"] < pos["pip"]:
        return False, "se copia el codigo antes de instalar librerias"
    if pos["req"] is None or pos["req"] > pos["pip"]:
        return False, "requirements.txt no se copia antes de pip"
    return True, "requirements, pip install y despues el codigo"


def escucha_afuera(ins):
    for nombre, resto in ins:
        if nombre in ("CMD", "ENTRYPOINT") and "0.0.0.0" in resto:
            return True, "el comando escucha en 0.0.0.0"
    return False, "ningun CMD escucha en 0.0.0.0"


def usuario_comun(ins):
    usuarios = [r.split()[0] for n, r in ins if n == "USER"]
    if not usuarios:
        return False, "no hay USER: corre como root"
    if usuarios[-1] in ("root", "0"):
        return False, "el ultimo USER es root"
    return True, f"corre como {usuarios[-1]}"


def nombres_de_variables(nombre, resto):
    """Nombres que define un ENV o un ARG: "A=1 B=2", "A valor" (forma antigua) o "A"."""
    if nombre == "ENV" and "=" not in resto.split()[0]:
        return [resto.split()[0]]
    return re.findall(r"(?:^|\s)([A-Za-z_][A-Za-z0-9_]*)(?==|\s|$)", resto)


def sin_secretos(ins):
    nombres = []
    for nombre, resto in ins:
        if nombre in ("ENV", "ARG") and resto:
            nombres += [n for n in nombres_de_variables(nombre, resto) if SECRETOS.search(n)]
    if nombres:
        return False, f"nombres sospechosos: {nombres}"
    return True, "ningun ENV ni ARG con nombre de secreto"


def ignora_lo_sensible(_):
    # Bloque 38: cada imagen usa el .dockerignore de su carpeta de construcción (la del Dockerfile).
    texto = leer(CARPETA / ".dockerignore")
    if texto is None:
        return False, "no existe .dockerignore"
    lineas = {ln.strip().strip("/") for ln in texto.splitlines()}
    faltan = [e for e in IGNORAR_MINIMO if e not in lineas]
    if faltan:
        return False, f"el .dockerignore no excluye {faltan}"
    return True, f"excluye {', '.join(IGNORAR_MINIMO)}"


def con_salud(ins):
    ok = any(n == "HEALTHCHECK" for n, _ in ins)
    return ok, "HEALTHCHECK declarado" if ok else "falta HEALTHCHECK"


def copia_carpetas_concretas(ins):
    todo = [r for n, r in ins if n == "COPY" and r.split()[:1] == ["."]]
    if todo:
        return False, f"COPY {todo[0]} copia el proyecto entero"
    return True, "cada COPY nombra lo que copia"


COMPROBACIONES = [
    ("DF-1", "imagen base con version fija", base_fija),
    ("DF-2", "dependencias antes del codigo", dependencias_antes),
    ("DF-3", "el servicio escucha hacia afuera", escucha_afuera),
    ("DF-4", "usuario sin privilegios", usuario_comun),
    ("DF-5", "sin secretos en la imagen", sin_secretos),
    ("DF-6", ".dockerignore con lo sensible", ignora_lo_sensible),
    ("DF-7", "comprobacion de salud", con_salud),
    ("DF-8", "sin COPY . .", copia_carpetas_concretas),
]


def ejecutar(ruta):
    global CARPETA
    CARPETA = Path(ruta).resolve().parent
    texto = leer(ruta)
    if texto is None:
        print(f"No se encontro {ruta}.")
        return False
    ins = instrucciones(texto)
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba(ins)
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} reglas cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else RAIZ / "Dockerfile"
    sys.exit(0 if ejecutar(ruta) else 1)
