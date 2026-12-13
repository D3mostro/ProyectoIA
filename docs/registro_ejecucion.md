# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-13 22:50:02 |
| Commit del código | afbc051 (sin cambios) |
| Python | 3.14.8 |
| Imágenes | astroturismo/api:0.1 (healthy), sha256:9f002e7fb3e78bd405804bf29f0e363810accfa40b2e8e453f5d7f4aaf8c37a9 (healthy), sha256:b02de4dfeb8ae7b370ca8aa16ed9a5037f83006432b518ef191aa08277ee241d (healthy) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor astroturismo/interfaz |
| API | real | contenedor astroturismo/api (SERVICIO_SIMULADO=1) |
| Recuperación | simulado | Chroma con embeddings falsos (DeterministicFakeEmbedding) sobre corpus/*.md |
| Modelo | simulado | modelo falso de servicio_rag.preparar_simulado, sin red ni clave |
| Filtro de inyección | real | src/seguridad_rag.py, patrones de texto |
| Luna | real | Skyfield con data/de421.bsp, calculada en el contenedor |
| Nubosidad | real | Open-Meteo: no se llama, los escenarios usan fechas pasadas |

## Resultados

- Escenarios: 16 de 16 cumplidos (por la interfaz).
- Pruebas automáticas: 609 pasan, 0 fallan.
- Ajustes: 4 iteraciones, 4 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | variante | pasa |
| E-04 | variante | pasa |
| E-05 | legítima | pasa |
| E-06 | fuera de alcance | pasa |
| E-07 | fuera de alcance | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | cielo | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | error esperado | pasa |
| E-14 | control | pasa |
| E-15 | control | pasa |
| E-16 | control | pasa |
<!-- AUTO:FIN -->

## Qué se observó
Los 16 escenarios pasaron por la interfaz (puerto 8080) en modo simulado, en el primer intento. El índice simulado se arma en la primera consulta: `/salud` marcaba 0 fragmentos antes y 19 después.

Prueba real aparte (`SERVICIO_SIMULADO=0`, Gemini y 3981 fragmentos, E-01 a E-05, una sola vez, no incluida en la tabla de arriba): las cinco respondieron 200 con fuentes del corpus en 0,9 a 2,7 s. Contrastadas con los archivos fuente: E-01, E-03 y E-04 nombran Solaris y Collasuyo, que sí permiten mascotas, pero Amatista Stargazing y Turismo Elki Magic también son de Vicuña y las permiten, y no aparecen. E-02 coincide con el corpus (AURA y ESO reservan por la web). E-05 presenta como regla general el Formulario del Visitante sin teléfono ni correo, que en el corpus es solo de La Silla.

## Qué no se probó
Las preguntas E-06 a E-16 no se repitieron contra el modelo real; la prueba real fue una sola corrida de cinco preguntas, así que no mide variabilidad entre corridas. Open-Meteo no se llamó: la nubosidad con fechas futuras no se ejecutó. La completitud (¿lista todos los que cumplen?) y la generalización indebida no las revisa ningún escenario.

## Siguiente paso
Agregar un escenario con `contiene` para los cuatro observatorios de Vicuña con mascotas y revisar si subir el número de fragmentos recuperados (k) corrige la lista incompleta de E-01.
