"""Gate 2 (27-11): supervisión humana con interrupt() sobre la acción de mayor riesgo, la reserva.

La matriz de riesgos (R4) dice que la acción de mayor riesgo del sistema es reservar cupos en un
observatorio, y el 4.º criterio no compensable del Gate 2 pide la supervisión "sobre la acción de
mayor riesgo". Hasta hoy el grafo con interrupt (grafo_supervision.py) cubría solo la activación de
un prompt, y la reserva se aprobaba con un input() dentro de la herramienta del agente.

Grafo de LangGraph: supervisar (interrupt con los datos de la reserva) -> aplicar.
- Nada se ejecuta sin Command(resume=True). Solo el booleano True aprueba (como en el B32:
  un "no" es un texto no vacío y sería verdadero).
- `resolver_reserva` exige que haya una reserva pendiente en ese thread_id (no se aprueba dos
  veces) y que los datos que la persona revisó sean los pendientes (no se aprueba otra reserva).
- Los datos llegan ya validados por ArgumentosReserva (observatorio conocido, fecha AAAA-MM-DD,
  1 a 20 personas): el supervisor no ve reservas imposibles.

La herramienta `agente_con_herramientas.reservar_cupo_observatorio` usa este grafo: pide la
reserva, muestra la solicitud pendiente, toma la decisión de la persona y reanuda el grafo.

Límite: InMemorySaver. Una reserva pendiente se pierde si se cierra el programa (queda no
aprobada, que es el lado seguro).

    python src/grafo_reserva.py      # demo: rechazo, aprobación y doble aprobación, sin API
"""
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

MOTIVO = "aprobar reserva de cupos en un observatorio"
CAMPOS = ("observatorio", "fecha", "personas")


class EstadoReserva(TypedDict, total=False):
    observatorio: str
    fecha: str
    personas: int
    aprobado: bool
    decision_recibida: str
    resultado: str


def construir_grafo_reserva(ejecutar, checkpointer=None):
    """`ejecutar(observatorio, fecha, personas)` hace la reserva y devuelve un texto.

    Solo se llama si la persona aprobó con True.
    """

    def supervisar(estado: EstadoReserva):
        decision = interrupt({"motivo": MOTIVO, **{c: estado[c] for c in CAMPOS}})
        return {"aprobado": decision is True, "decision_recibida": repr(decision)}

    def aplicar(estado: EstadoReserva):
        if not estado["aprobado"]:
            return {"resultado": None}
        return {"resultado": ejecutar(*(estado[c] for c in CAMPOS))}

    grafo = StateGraph(EstadoReserva)
    grafo.add_node("supervisar", supervisar)
    grafo.add_node("aplicar", aplicar)
    grafo.add_edge(START, "supervisar")
    grafo.add_edge("supervisar", "aplicar")
    grafo.add_edge("aplicar", END)
    return grafo.compile(checkpointer=checkpointer or InMemorySaver())


def solicitar_reserva(app, observatorio, fecha, personas):
    """Corre el grafo hasta el interrupt. Devuelve (config, solicitud pendiente)."""
    config = {"configurable": {"thread_id": f"reserva-{uuid.uuid4().hex[:8]}"}}
    app.invoke({"observatorio": observatorio, "fecha": fecha, "personas": personas}, config=config)
    return config, pendiente(app, config)


def pendiente(app, config):
    """La solicitud que espera aprobación en ese thread, o None si no espera nada."""
    snapshot = app.get_state(config)
    return snapshot.interrupts[0].value if snapshot.next and snapshot.interrupts else None


def resolver_reserva(app, config, aprobar, revisada):
    """Reanuda con la decisión. `revisada` es la solicitud que la persona vio (dict)."""
    if not isinstance(aprobar, bool):
        raise TypeError("aprobar debe ser True o False.")
    valor = pendiente(app, config)
    if valor is None:
        raise ValueError("Este thread_id no tiene ninguna reserva pendiente.")
    if {c: valor[c] for c in CAMPOS} != {c: (revisada or {}).get(c) for c in CAMPOS}:
        raise ValueError("Los datos revisados no son los de la reserva pendiente.")
    return app.invoke(Command(resume=aprobar), config=config)


def demo():
    hechas = []

    def ejecutar(observatorio, fecha, personas):
        hechas.append((observatorio, fecha, personas))
        return f"RESERVA SIMULADA: {personas} cupos en {observatorio} para el {fecha}."

    app = construir_grafo_reserva(ejecutar)
    print("1) rechazo")
    config, valor = solicitar_reserva(app, "Observatorio Mamalluca", "2026-12-14", 2)
    print("   pendiente:", valor)
    print("   resultado:", resolver_reserva(app, config, False, valor)["resultado"], "| ejecutadas:", len(hechas))
    print("2) aprobación (otro thread_id)")
    config2, valor2 = solicitar_reserva(app, "Observatorio Mamalluca", "2026-12-14", 2)
    print("   resultado:", resolver_reserva(app, config2, True, valor2)["resultado"])
    print("3) aprobar otra vez el mismo thread_id")
    try:
        resolver_reserva(app, config2, True, valor2)
    except ValueError as error:
        print("   ValueError:", error, "| ejecutadas:", len(hechas))
    return 0


if __name__ == "__main__":
    raise SystemExit(demo())
