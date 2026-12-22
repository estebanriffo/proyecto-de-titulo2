# Bloque 6 — Revisión técnica y preparación de validación pedagógica

Fecha: 17 de diciembre de 2026. El bloque corresponde a validación pedagógica con el equipo PIE. El usuario indicó que todavía no dispone de observaciones del docente o PIE y solicitó preparar la revisión técnica y su pauta.

**Resultado: preparación técnica comprobada; aprobación pedagógica pendiente.** No se contactó a la institución ni se realizaron sesiones con menores.

## Revisión realizada

Se prepararon [cuatro muestras matemáticas ficticias](validacion-pie/actividades-ficticias.json), una por formato, para someterlas a revisión profesional. No proceden de una nueva generación de IA ni de una adaptación del Word del usuario y no se importaron o publicaron en la base habitual.

| Muestra | Oráculo independiente de la clave configurada | Comprobación |
| --- | --- | --- |
| Relacionar cantidades | Comparar la cantidad de fichas con el valor numérico de cada destino. | Las cuatro combinaciones: dos correctas y dos incorrectas. |
| Clasificar figuras | Comparar la forma declarada del dibujo con el nombre de la categoría. | Las cuatro combinaciones: dos correctas y dos incorrectas. |
| Continuar 2–4–6 | Verificar filas × columnas, columna constante de dos fichas y aumento de dos; siguiente cantidad 8. | Las tres alternativas: una correcta y dos incorrectas. |
| Ordenar 1–2–3 | Ordenar numéricamente los valores de las tarjetas, sin usar la clave como oráculo. | Las seis permutaciones: solo una correcta; presentación inicial desordenada. |

Se verificaron así **17 respuestas posibles**, además de los cuatro contratos visuales y la proyección pública sin claves de solución, pistas privadas ni retroalimentación reservada. Los ejemplos resueltos usan otros casos. Las descripciones de figuras de las muestras distinguen cantidad y forma; esto proporciona información equivalente a la representación visual y no debe eliminarse indiscriminadamente como si fuera una filtración.

La revisión de regresiones comprobó edición de textos, soluciones y pistas; invalidación de rúbrica al cambiar el borrador; bloqueo de publicación con revisión incompleta u obsoleta; seis comprobaciones de revisión para propuestas visuales; y permisos de publicación. Para las pistas se comprobaron umbral tras tres errores, separación entre partes/actividades/alumnos, recuperación de una práctica abierta, reinicio de una nueva práctica, idempotencia, cierre, revocación y CSRF.

**No se reprodujo un defecto nuevo de la aplicación en estas comprobaciones.** No se cambiaron reglas educativas ni se añadieron filtros automáticos que pretendan decidir si cualquier pista revela una solución. La coherencia semántica y la adecuación para un grupo concreto siguen requiriendo revisión humana. Los ajustes de redacción y descripciones se aplicaron a las muestras nuevas antes de entregarlas, sin modificar materiales del usuario.

## Evidencia de pruebas

- **91 pruebas Django correctas** en PostgreSQL aislado: nuevas muestras, esquemas, contrato visual, publicación, editor, pistas y concurrencia de pistas. Duración: 34,113 segundos.
- **Seis regresiones nuevas** en `adaptations/tests/test_pie_examples.py`. Tras cerrar la redacción de los ejemplos, se repitieron las seis: correctas.
- **Tres archivos JavaScript correctos:** dibujo de fichas/cero/cuadrículas/secuencias/centro vacío; apoyos, voz disponible/ausente y repetición; y control de pistas HTML/Godot con recarga, pérdida de respuesta, cierre y revocación.
- Django y `git diff --check` correctos. No se modificó código de producción, esquema de base de datos, variables de entorno ni credenciales. La última suite completa anterior fue de 691 pruebas; no se repitió íntegra por este incremento de documentación, muestras y pruebas.

La base de pruebas fue `test_qa_block6_20261217`, con Gemini deshabilitado y correo local. Los casos existentes crean y publican fixtures solo dentro de esa base de pruebas, que el ejecutor destruye. No se creó una base de trabajo con actividades del corpus ni se arrancó un servidor para estas muestras.

Al cerrar se verificó la ausencia de ambas bases del bloque y de su directorio de fixture. La base habitual se conservó. No hubo llamadas reales al proveedor, correos externos, commit ni push.

## Material entregado al docente

La [pauta docente/PIE](validacion-pie/pauta-docente.md) contiene ficha de revisión, cuatro tareas y respuestas de referencia, criterios de claridad, soluciones, distractores, figuras, descripciones, ejemplos, pistas, retroalimentación y apoyos; además de recorridos para comprobar publicación y un registro de correcciones y decisión. Sus resultados están expresamente pendientes. Es una pauta de trabajo, no un instrumento pedagógico validado.

Para cerrar la parte externa del bloque se necesita que un profesional revise el nivel y los objetivos, pruebe las actividades equivalentes en la plataforma y registre observaciones y decisión sobre la revisión exacta del borrador. Si modifica contenido, debe volver a revisarlo antes de publicarlo. No se marcaron casillas de aprobación institucional ni se envió la pauta a terceros.

## Límites

Los oráculos solo comprueban las cuatro muestras descritas. No demuestran que cualquier propuesta de Gemini sea correcta, que las pistas futuras sean adecuadas o que el contenido responda al nivel de todos los niños de 6 a 8 años. No se evaluaron aprendizaje, autonomía, usabilidad con estudiantes ni diagnósticos. El objetivo académico de 90 % de autonomía continúa sin medir.

Las pruebas JavaScript no sustituyen una sesión en Canvas, un lector de pantalla real, la escucha de voz ni dispositivos físicos. No se repitió el recorrido visual en navegador o el motor Godot real en este bloque. Esas comprobaciones y la conformidad integral con accesibilidad siguen separadas de la preparación pedagógica.
