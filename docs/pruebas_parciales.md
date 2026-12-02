# Plan de pruebas parciales

Bloque 39. Cada componente con lógica propia del servicio de astroturismo se prueba solo, sin red, sin clave y sin Docker. Fecha de los resultados: 2026-12-02.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| seleccionar_chunks (recuperacion.py) | candidatos ordenados, pregunta y k | lista de Document, a lo más k | Document escritos a mano | tests/parciales/test_seleccion.py | las fichas de oferentes dejan de tener tope | sí |
| formatear_contexto (recuperacion.py) | lista de Document | pareja (contexto numerado, mapa número a fuente) | Document escritos a mano | tests/parciales/test_contexto.py | la numeración [1] pasa a (1) | sí |
| extraer_citas y validar_citas (recuperacion.py) | texto de la respuesta y mapa de citas | lista de números; pareja (válidas, inventadas) | ninguno: lógica pura | tests/parciales/test_citas.py | una cita repetida sale dos veces | sí |
| consulta_para_buscar (recuperacion.py) | pregunta (texto o None) | texto con el vocabulario del corpus | ninguno: lógica pura | tests/parciales/test_sinonimos.py | repite un término que la pregunta ya trae | sí |
| ejecutar_servicio (servicio_rag.py) | pregunta y resultado del flujo | dict con texto, fuentes y estado | procesar_consulta reemplazada con monkeypatch | tests/parciales/test_respuesta.py | dice "sin_cita" aunque la respuesta reconozca el límite | sí |
| configuración (servicio/config.py) | variables de entorno | entorno y si hay clave (booleano) | monkeypatch con valores falsos | tests/parciales/test_config.py | un entorno desconocido ya no cae en desarrollo | sí |

## Cómo se obtuvo cada resultado

Desde la raíz del repositorio, en Git Bash (en PowerShell 5.1 se pierden las comillas dobles de los argumentos):

```
python verificar_defectos.py src/recuperacion.py 'if fichas >= tope:' 'if False:' tests/parciales/test_seleccion.py
python verificar_defectos.py src/recuperacion.py 'lineas.append(f"[{i}] {doc.page_content}")' 'lineas.append(f"({i}) {doc.page_content}")' tests/parciales/test_contexto.py
python verificar_defectos.py src/recuperacion.py 'if n not in numeros:' 'if True:' tests/parciales/test_citas.py
python verificar_defectos.py src/recuperacion.py 'and t.lower() not in pregunta.lower()' '' tests/parciales/test_sinonimos.py
python verificar_defectos.py src/servicio_rag.py 'if PATRON_NO_ALCANZA.search(texto):' 'if False:' tests/parciales/test_respuesta.py
python verificar_defectos.py servicio/config.py 'return valor if valor in ENTORNOS else "desarrollo"' 'return valor' tests/parciales/test_config.py
```

Las seis salidas dijeron DETECTADO, cada una por las pruebas de su propio componente (de 1 a 3 pruebas fallaron en cada caso).

## Qué queda fuera y por qué

- La estructura del curso (`servicio/cadena.py`, `servicio/contratos.py`, `diagnostico.py`): este proyecto ya tiene sus componentes repartidos en `src/` y no se reorganizó para esta actividad.
- `recuperar` (consulta a Chroma), `procesar_consulta` (modelo, logging) y `luna`/`nubes` (efemérides y Open-Meteo): dependen de un índice, de la API de Gemini o de la red, así que su prueba es de par o de cadena, no parcial. Las cubren `src/test_*.py` y `tests/test_api.py`.
- La suite existente de `src/` (539 pruebas) sigue igual; `tests/parciales/` es un conjunto aparte que se puede ejecutar solo con `python -m pytest tests/parciales -q`.
