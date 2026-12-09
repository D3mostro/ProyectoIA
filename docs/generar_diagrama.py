"""Dibuja docs/diagrama_arquitectura.png: la arquitectura actual del planificador de astroturismo.

Uso, desde la raíz del repositorio:  python docs/generar_diagrama.py [ruta_salida]
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = "DejaVu Sans"  # viene con matplotlib: se ve igual en cualquier equipo
AZUL, VERDE, NARANJO, GRIS = "#1f5fa8", "#2e7d32", "#b85c00", "#555555"
FONDO = {AZUL: "#e8f0fb", VERDE: "#e8f5e9", GRIS: "#f2f2f2", NARANJO: "white"}


def caja(ax, x, y, w, h, titulo, texto, color, punteada=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8",
                                linewidth=2.2, edgecolor=color, facecolor=FONDO[color],
                                linestyle="--" if punteada else "-"))
    ax.text(x + w / 2, y + h - 2.2, titulo, ha="center", va="center", fontsize=15,
            fontweight="bold", color=color)
    ax.text(x + w / 2, y + h - 3.9, texto, ha="center", va="top", fontsize=11.5,
            color="#222222", linespacing=1.45)


def flecha(ax, x1, y1, x2, y2, texto="", tx=None, ty=None, ha="left"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=22,
                                 linewidth=2, color=GRIS))
    if texto:
        ax.text(tx if tx is not None else (x1 + x2) / 2 + 0.6,
                ty if ty is not None else (y1 + y2) / 2, texto, fontsize=11, color=GRIS,
                ha=ha, va="center")


def dibujar(salida):
    fig, ax = plt.subplots(figsize=(19, 12.4), dpi=100)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")

    ax.text(50, 64, "Planificador de astroturismo: arquitectura de la solución", ha="center",
            va="center", fontsize=22, fontweight="bold")

    # Contenedores
    ax.add_patch(FancyBboxPatch((15, 2), 54, 58.5, boxstyle="round,pad=0,rounding_size=1",
                                linewidth=2, edgecolor=AZUL, facecolor="none"))
    ax.text(16.2, 59, "Docker Compose", fontsize=15, fontweight="bold", color=AZUL, va="center")
    ax.text(16.2, 57.2, "un comando: docker compose up  ·  clave como variable de entorno (.env)",
            fontsize=11, color=GRIS, va="center")

    caja(ax, 18, 45, 14.5, 9, "web (React)", "front web con nginx\npuerto 3000", AZUL)
    caja(ax, 36, 45, 14.5, 9, "interfaz", "página mínima\npuerto 8080", AZUL)
    caja(ax, 18, 31, 48, 10, "API FastAPI (puerto 8000)",
         "POST /consulta  ·  GET /luna  ·  GET /nubes  ·  GET /salud\n"
         "validación de entrada (422)  ·  errores con un solo formato", AZUL)
    caja(ax, 18, 14.5, 26, 12.5, "servicio_rag",
         "filtro de inyección\nrecuperación de 3 fragmentos\nprompt versionado que cita\n"
         "y nombra el lugar  ·  trazas sin texto", AZUL)
    caja(ax, 48, 19.6, 18, 7.4, "Skyfield", "fase e iluminación de la Luna", AZUL)
    caja(ax, 18, 3.5, 26, 7.5, "Chroma (astroturismo_real)",
         "174 documentos  ·  volumen vectorstore/", VERDE)
    caja(ax, 48, 3.5, 18, 9, "LangGraph", "reserva simulada con\naprobación humana (deseable)",
         NARANJO, punteada=True)

    # Usuario y servicios externos
    caja(ax, 1, 44.5, 12, 10, "Turista", "navegador o\ncliente HTTP", GRIS)
    ax.text(84, 48.5, "Servicios externos (internet)", fontsize=15, fontweight="bold", color=VERDE,
            ha="center", va="center")
    caja(ax, 73, 35, 22, 10, "Open-Meteo", "pronóstico de nubosidad\npor lugar y noche", VERDE)
    caja(ax, 73, 11, 22, 10, "Gemini (Google AI Studio)",
         "gemini-3.5-flash-lite\nembeddings y respuesta", VERDE)

    # Flechas
    flecha(ax, 13, 50.5, 18, 50.5, "pregunta, lugar, fecha", tx=1, ty=56.5)
    flecha(ax, 18, 48, 13, 48)
    flecha(ax, 32.5, 49.5, 36, 49.5)
    flecha(ax, 43.25, 45, 43.25, 41, "/preguntar, /noche", tx=44, ty=43)
    ax.text(1, 42, "JSON: respuesta, fuentes,\nestado, trace_id", fontsize=11, color=GRIS, va="top")
    flecha(ax, 66, 37, 73, 39.5, "/nubes", tx=67.5, ty=40)
    flecha(ax, 31, 31, 31, 27, "/consulta", tx=31.8, ty=29)
    flecha(ax, 57, 31, 57, 27, "/luna", tx=57.8, ty=29)
    flecha(ax, 44, 17.8, 73, 17.8, "prompt con contexto citado", tx=50, ty=18.7)
    flecha(ax, 73, 15.3, 44, 15.3, "texto de respuesta", tx=50, ty=14.2)
    flecha(ax, 31, 14.5, 31, 11, "búsqueda k=3", tx=31.8, ty=12.8)

    ax.text(70, 7.5, "Fuera de Git: .env, vectorstore/, logs_rag.jsonl\n(las trazas guardan solo "
            "largos y huellas)\nLíneas continuas: imprescindible  ·  punteadas: deseable",
            fontsize=11, color=GRIS, va="center")

    fig.savefig(salida, bbox_inches="tight", facecolor="white")
    print(f"escrito {salida}")


if __name__ == "__main__":
    dibujar(sys.argv[1] if len(sys.argv) > 1 else "docs/diagrama_arquitectura.png")
