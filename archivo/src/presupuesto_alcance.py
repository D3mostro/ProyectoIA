"""Presupuesto de alcance del proyecto de astroturismo (método del ejemplo de referencia).

Mismo código que el ejemplo de referencia; cambian las horas y la lista de funcionalidades. Las horas por RF
son estimaciones del 30-11-2026: RF-02, RF-03 y RF-04 ya existen como herramientas o servicio,
así que solo hay que exponerlas.

    python archivo/src/presupuesto_alcance.py
"""
# Tareas con tecnologia que nunca usaste cuestan mas de lo que parece
FACTOR_NOVEDAD = 1.5
# Horas de laboratorio y evidencia que quedan en el modulo
HORAS_DISPONIBLES = 45  # 9 dias habiles x 5 h, del 30-11 al 11-12 (08-12 feriado)
# Parte reservada para pruebas, documentacion y ensayo de la defensa
RESERVA_PRUEBAS_DOCS = 0.30
# Parte reservada para imprevistos
MARGEN_IMPREVISTOS = 0.20
CAPAS_OBLIGATORIAS = {"api", "rag", "contenedor"}

funcionalidades = [
    {"id": "RF-01", "horas": 3, "capa": "api",
     "nombre": "Endpoint /consulta con respuesta, fuentes y estado",
     "tipo": "imprescindible", "novedad": True, "sistema_real": False},
    {"id": "RF-02", "horas": 1, "capa": "rag",
     "nombre": "Citas y nombre del lugar (servicio_rag y prompt v3 ya existen)",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-03", "horas": 1, "capa": "otra",
     "nombre": "Endpoint /luna (reutiliza el calculo con Skyfield)",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-04", "horas": 1.5, "capa": "otra",
     "nombre": "Endpoint /nubes (reutiliza Open-Meteo)",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-05", "horas": 4, "capa": "contenedor",
     "nombre": "Imagen Docker y Compose con un comando",
     "tipo": "imprescindible", "novedad": True, "sistema_real": False},
    {"id": "RF-06", "horas": 3, "capa": "otra",
     "nombre": "Reserva simulada con aprobacion humana (grafo_reserva ya existe)",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
    {"id": "RF-07", "horas": 12, "capa": "otra",
     "nombre": "Interfaz web con mapa de observatorios",
     "tipo": "deseable", "novedad": True, "sistema_real": False},
    {"id": "RF-08", "horas": 10, "capa": "otra",
     "nombre": "Reserva y pago en un observatorio real",
     "tipo": "deseable", "novedad": True, "sistema_real": True},
    {"id": "RF-09", "horas": 8, "capa": "otra",
     "nombre": "Avisos por WhatsApp",
     "tipo": "deseable", "novedad": True, "sistema_real": True},
    {"id": "RF-10", "horas": 4, "capa": "otra",
     "nombre": "Que ver esta noche (planetas y lluvias de meteoros)",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
]


def horas_reales(f):
    return f["horas"] * (FACTOR_NOVEDAD if f["novedad"] else 1)


def presupuesto():
    neto = 1 - RESERVA_PRUEBAS_DOCS - MARGEN_IMPREVISTOS
    return round(HORAS_DISPONIBLES * neto, 2)


def recortar(lista):
    limite = presupuesto()
    usado = 0.0
    dentro, fuera = [], []
    orden = sorted(
        lista,
        key=lambda f: (f["tipo"] != "imprescindible", horas_reales(f)),
    )
    for f in orden:
        h = horas_reales(f)
        if f["sistema_real"]:
            fuera.append((f, "requiere datos o sistemas reales"))
        elif usado + h <= limite:
            dentro.append(f)
            usado += h
        else:
            fuera.append((f, "no cabe en el presupuesto"))
    return dentro, fuera, usado


def informe(lista):
    pedido = sum(horas_reales(f) for f in lista)
    dentro, fuera, usado = recortar(lista)
    print(
        f"Pedido: {pedido:.1f} h | Presupuesto: {presupuesto():.1f} h "
        f"({pedido / presupuesto():.1f} veces lo disponible)"
    )
    print(f"\nDENTRO DEL MVP ({usado:.1f} h):")
    for f in dentro:
        print(
            f"  {f['id']} {f['nombre']} [{f['capa']}, {horas_reales(f):.1f} h]"
        )
    print("\nFUERA DE ALCANCE:")
    for f, motivo in fuera:
        print(f"  {f['id']} {f['nombre']} -> {motivo}")
    faltantes = CAPAS_OBLIGATORIAS - {f["capa"] for f in dentro}
    if faltantes:
        print(
            "\nATENCION: capas obligatorias sin cubrir:",
            ", ".join(sorted(faltantes)),
        )
    else:
        print("\nLas tres capas obligatorias estan cubiertas.")


if __name__ == "__main__":
    informe(funcionalidades)
