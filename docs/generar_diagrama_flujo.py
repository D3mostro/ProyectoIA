"""Dibuja docs/diagrama_flujo_consulta.png: el recorrido de una consulta POST /consulta.

Uso, desde la raíz del repositorio:  python docs/generar_diagrama_flujo.py [ruta_salida]
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = "DejaVu Sans"
AZUL, VERDE, ROJO, GRIS = "#1f5fa8", "#2e7d32", "#b00020", "#555555"
FONDO = {AZUL: "#e8f0fb", VERDE: "#e8f5e9", ROJO: "#fdecea", GRIS: "#f2f2f2"}


def caja(ax, cx, cy, w, h, titulo, texto, color):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.8",
                                linewidth=2, edgecolor=color, facecolor=FONDO[color]))
    ax.text(cx, cy + h / 2 - 1.5, titulo, ha="center", va="center", fontsize=12.5, fontweight="bold", color=color)
    ax.text(cx, cy + h / 2 - 3.1, texto, ha="center", va="top", fontsize=10, color="#222222", linespacing=1.4)


def flecha(ax, x1, y1, x2, y2, texto="", dx=0.8):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=18, linewidth=1.8, color=GRIS))
    if texto:
        ax.text((x1 + x2) / 2, y1 + 1.2, texto, fontsize=9.5, color=GRIS, va="bottom", ha="center")


def dibujar(salida):
    fig, ax = plt.subplots(figsize=(13, 17), dpi=100)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 130)
    ax.axis("off")
    X, XS, W, H = 30, 83, 46, 11  # columna principal, columna de salidas, ancho, alto
    ys = [120, 104, 88, 72, 56, 40, 24, 8]
    ax.text(50, 128.5, "Recorrido de una consulta (POST /consulta)", ha="center", fontsize=16, fontweight="bold")

    caja(ax, X, ys[0], W, H, "0. Pregunta del turista", "3 a 500 caracteres, validada con Pydantic\nservicio/main.py, servicio/esquemas.py", GRIS)
    caja(ax, X, ys[1], W, H, "1. Filtro de inyección en la pregunta", "Texto normalizado, 3 capas de defensa\nsrc/seguridad_rag.py", AZUL)
    caja(ax, X, ys[2], W, H, "2. Recuperación en Chroma", "k*4 candidatos, se queda con k=3 (chunk_size=300)\nsrc/recuperacion.py, src/indexar_corpus.py", AZUL)
    caja(ax, X, ys[3], W, H, "3. Filtro de inyección en los chunks", "Descarta chunks sospechosos y registra cuáles\nsrc/logging_rag.py", AZUL)
    caja(ax, X, ys[4], W, H, "4. Prompt con roles separados", "Sistema aparte; contexto entre <contexto> y </contexto>\nsrc/registro_prompts.py", AZUL)
    caja(ax, X, ys[5], W, H, "5. Generación con Gemini", "gemini-3.5-flash-lite, con reintentos\nsrc/consumir_gemini.py", VERDE)
    caja(ax, X, ys[6], W, H, "6. Validación de citas", "Descarta citas inventadas, agrega 'Fuentes: [n] archivo'\nsrc/recuperacion.py, src/servicio_rag.py", AZUL)
    caja(ax, X, ys[7], W, H, "7. Registro y respuesta", "Una línea en consultas.jsonl (fecha, pregunta, latencia\npor etapa, tokens, costo) y eventos en logs_rag.jsonl", GRIS)

    for i in range(7):
        flecha(ax, X, ys[i] - H / 2, X, ys[i + 1] + H / 2)

    caja(ax, XS, ys[1], 28, 9, "estado: bloqueada", "No se recupera\nni se llama al modelo", ROJO)
    flecha(ax, X + W / 2, ys[1], XS - 14, ys[1], "inyección", dx=-0.5)
    caja(ax, XS, ys[3], 28, 9, "estado: sin_contexto", "Todos los chunks descartados:\nno se llama al modelo", ROJO)
    flecha(ax, X + W / 2, ys[3], XS - 14, ys[3], "sin chunks", dx=-0.5)
    caja(ax, XS, ys[6], 28, 11, "estado final", "ok, reconoce_limite\no sin_cita (con aviso)", VERDE)
    flecha(ax, X + W / 2, ys[6], XS - 14, ys[6])
    ax.text(X + W / 2 + 2, ys[7], "También se registran\nlas consultas bloqueadas\ny sin_contexto.", fontsize=10, color=GRIS, va="center")

    fig.savefig(salida, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    dibujar(sys.argv[1] if len(sys.argv) > 1 else "docs/diagrama_flujo_consulta.png")
