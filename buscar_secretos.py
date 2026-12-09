"""Busca secretos donde suelen filtrarse: archivos del repo, git, .env.example e imagen.

    python buscar_secretos.py                          # sin revisar imagen
    python buscar_secretos.py astroturismo/api:0.1     # también la imagen

Los hallazgos se muestran con el valor oculto (las 3 primeras letras y ***), para que el propio
script no escriba la clave en la terminal.

Diferencias con el ejemplo de referencia (fallos verificados):
- En el ejemplo publicado el bloque de constantes quedó cortado en 'NOMBRE = (r"(?' (el resto se perdió al
  publicar), y con él `archivos`, `ocultar`, `ASIGNACION`, `ASIGNACION_PY` y `NOMBRE_SECRETO`.
  Se reconstruyen según lo que el ejemplo de referencia describe: nombre en mayúsculas con KEY, TOKEN, SECRET o
  PASSWORD, y un valor que parece valor (no vacío, no una referencia ${...} ni os.environ).
- Solo se leen archivos de texto del repositorio y se saltan .venv, vectorstore, data y los
  archivos que git ignora: el corpus y el índice no son código y no se publican.
- Las rutas son relativas a este archivo, no a la terminal.
- SEC-5 ignora GPG_KEY, que la imagen oficial de Python declara (es una huella pública). La
  página no lo hacía y fallaba con cualquier imagen python:*-slim real; su salida de ejemplo se
  obtuvo con una imagen local "equivalente", según la propia página.
"""
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
# Dos formatos de clave de Google: el antiguo "AIza..." y el nuevo de AI Studio "AQ....".
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}|(?<![A-Za-z0-9])AQ\.[0-9A-Za-z_\-]{30,}")
NOMBRE = r"(?<![A-Za-z0-9_])[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*"
NOMBRE_SECRETO = re.compile(NOMBRE)
# Valor: al menos 6 caracteres que no empiezan con $ ni < (referencias y plantillas).
ASIGNACION = re.compile(NOMBRE + r"""\s*[=:]\s*["']?([^\s"'$<{][^\s"']{5,})""")
# En Python solo cuenta un valor literal entre comillas: GEMINI_API_KEY = os.environ[...] no es un secreto.
ASIGNACION_PY = re.compile(NOMBRE + r"""\s*[=:]\s*["']([^\s"'$<{][^\s"']{5,})["']""")
EXTENSIONES = {".py", ".md", ".txt", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".example", ""}
CARPETAS_FUERA = {".git", ".venv", ".venv-viejo", "__pycache__", "vectorstore", "data", "node_modules",
                  ".pytest_cache", "registros"}
VALORES_DE_PRUEBA = ("clave-falsa", "tu_llave", "proxy-injected")
# GPG_KEY lo declara la imagen oficial de Python: es la huella pública de la firma de Python, no
# un secreto. Sin esta excepción, SEC-5 falla con cualquier imagen basada en python:*-slim.
NOMBRES_PUBLICOS = ("GPG_KEY=",)


def ocultar(valor):
    return valor[:3] + "***"


def archivos():
    """Archivos de texto del repositorio, sin .env (su lugar legítimo) ni lo que git ignora."""
    codigo, ignorados = git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory")
    fuera = {RAIZ / linea.rstrip("/") for linea in ignorados.splitlines()} if codigo == 0 else set()
    for ruta in sorted(RAIZ.rglob("*")):
        relativa = ruta.relative_to(RAIZ)
        if (not ruta.is_file() or ruta.name == ".env" or CARPETAS_FUERA & set(relativa.parts)
                or any(p == ruta or p in ruta.parents for p in fuera)):
            continue
        if ruta.suffix in EXTENSIONES or ruta.name in ("Dockerfile", ".dockerignore", ".gitignore"):
            yield relativa


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = (RAIZ / ruta).read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            for m in regla.finditer(linea):
                if not m.group(1).startswith(VALORES_DE_PRUEBA):
                    hallazgos.append(f"{ruta}:{n} valor {ocultar(m.group(1))}")
    return hallazgos


def git(*args):
    r = subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def docker_salida(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore" if codigo == 0 else ".env NO esta en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env" if not listado else "git SIGUE el archivo .env"


def ejemplo_sin_valores():
    ruta = RAIZ / ".env.example"
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, _, valor = linea.partition("=")
        if not linea.lstrip().startswith("#") and NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre.strip())
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    codigo, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    if codigo != 0:
        return False, f"no existe la imagen {imagen}"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        sospechosos += [ocultar(m.group(1)) for m in ASIGNACION.finditer(linea)
                        if not m.group(0).startswith(NOMBRES_PUBLICOS)]
        sospechosos += [ocultar(m.group()) for m in CLAVE_GOOGLE.finditer(linea)]
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
