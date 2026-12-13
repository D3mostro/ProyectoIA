# Revisión del alcance

Autorrevisión declarada (no hubo par revisor), hecha el 13-12-2026 comparando `docs/ficha_diseno_funcional.md` con el código del repositorio a esa fecha. Se verifica con `python src/verificar_ficha_completa.py`.

- Hallazgo 1 (sección 2): La ficha dice que RF-07 queda fuera porque "el programa no incluye frontend", pero el repositorio tiene un front web en React (`frontend/`, puerto 3000) y una interfaz mínima (`interfaz/`, puerto 8080). Ninguno muestra un mapa, así que RF-07 sigue sin cumplirse, pero la justificación ya no es cierta y el front no está declarado en el alcance ni en la arquitectura.
  Decisión: aceptado. Se corrige la justificación de RF-07 y se agrega el front a la sección 3 como complemento no obligatorio de la demo.
- Hallazgo 2 (sección 4): CA-01, CA-02 y CA-09 solo pasan con el índice del corpus turístico (3981 fragmentos), que no se publica. En un clon limpio el índice sale de `corpus/` (6 documentos, 19 fragmentos), así que CA-12 ("siguiendo solo el README") no puede cumplir CA-01 tal como está escrito.
  Decisión: aceptado. CA-09 y CA-12 se reescriben para el clon limpio (índice de `corpus/` o modo simulado) y CA-01/CA-02 quedan como pruebas con el índice completo, declarado como requisito previo.
- Hallazgo 3 (sección 2): El Gate 3 pide que el repositorio y el corpus no tengan datos reales. El corpus `astroturismo_real` sale de 174 páginas públicas (Wikipedia y sitios de observatorios turísticos), sin datos personales, y no está en git. La ficha no lo declara.
  Decisión: aceptado. Se agrega una línea en la sección 3 que dice qué es el corpus, que es público, que no tiene datos personales y que no viaja en el repositorio ni en la imagen.
- Hallazgo 4 (sección 4): CA-10, CA-11 y CA-12 no tienen evidencia registrada con el servicio actual: el último registro de ejecución (02-12) corrió en modo simulado y las latencias reales guardadas son del 18-11, sobre otra colección.
  Decisión: aplazado. Se miden al rehacer el registro de ejecución con Docker antes de la entrega del 18-12.
- Hallazgo 5 (sección 2): RF-06 (reserva con aprobación) está construido con `interrupt()` de LangGraph (`src/grafo_reserva.py`), pero solo se usa desde el agente en consola, no desde la API, y no tiene criterio de aceptación. RF-10 no está construido.
  Decisión: aceptado. RF-06 se marca como cumplido fuera de la API con su prueba (`test_4c_la_reserva_pasa_por_interrupt_y_solo_true_reserva`) y RF-10 se declara no construido.
