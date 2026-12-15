# SPEC 10 — Mejora y estabilización de la creación de actividades educativas

> **Estado:** Implementado (P0); P1 pospuesto
>
> **Depende de:** SPEC 04 — Adaptación y análisis pedagógico con Gemini; SPEC 08 — Correcciones de invitaciones y adaptación de documentos; SPEC 09 — Actividades visuales y creación docente guiada
>
> **Fecha:** 2026-12-14
>
> **Objetivo:** Mejorar la fidelidad y claridad de las actividades propuestas por Gemini y su corrección docente, conservando los cuatro formatos y el recorrido completo hasta el registro de resultados.

## Contexto, aprobación y límite de entrega

El usuario indicó un plazo de dos días y pidió una auditoría previa, una SPEC reducida y respeto de los puntos de aprobación. Después aprobó explícitamente implementar el incremento priorizando el recorrido completo. La entrega técnica y sus límites constan en [docs/spec-10-validacion.md](../docs/spec-10-validacion.md).

Se creó la rama independiente `codex/spec-10-estabilizacion-creacion-actividades` desde `ea48d87ede409d3025e1bfbb9a0eae7987d9ad81`, último commit de `codex/revision-spec-09-y-correcciones`, comprobado también en GitHub. La configuración personal `.vscode/` se conserva fuera de este trabajo.

El usuario confirmó esta prioridad: **primero validar el recorrido completo; después duplicar/eliminar ejercicios si queda estable**. Se distingue un alcance obligatorio P0 y una mejora condicionada P1. No se condiciona la entrega principal a incorporar un editor de estructura completo.

## Diagnóstico del estado actual

La auditoría revisó `AGENTS.md`, las instrucciones locales de SPEC, las SPEC 04/08/09, contratos, adaptador Gemini, generación, preparación documental, edición, asistente docente, reproductores, editor visual y pruebas existentes. Las propuestas académicas se mantienen separadas de la evidencia de implementación.

| Componente existente | Evidencia y capacidad actual | Límite relevante para este incremento |
| --- | --- | --- |
| `adaptations/schemas.py` | Cuatro contratos; soluciones completas y coherentes por identificadores; 1–20 ejercicios; texto plano; validación de objetivo y apoyos. | Valida estructura y relaciones, pero no comprensión, fidelidad a la fuente ni calidad de las pistas. |
| `adaptations/visual_schemas.py` | Versión 2 con `tokens`, `sequence`, `image`, posiciones únicas y presupuestos gráficos. | Un conteo válido puede representar mal el documento. Tres cantidades no determinan una regla de crecimiento única. |
| `services/gemini.py` | `adaptation-v5`; salida estructurada; campos reservados aportados por el servidor; catálogo autorizado; PDF inline; herramientas deshabilitadas. | Las instrucciones de calidad son generales; faltan criterios explícitos de variedad, anticipación, comprensión y distractores por formato. |
| `services/generation.py` | Instantánea, UUID idempotentes, cuotas compartidas, permisos, reservas y descarte de respuestas tardías; recursos utilizados comprobados. | Esas garantías no certifican la calidad educativa. Deben mantenerse al mejorar el proveedor. |
| `services/document_preparation.py` | Word textual o PDF privado revisado; consentimiento, procedencia y hashes comprobados. | El asistente inicia en texto. El catálogo aporta descripciones/dimensiones de imágenes, no sus píxeles; leer el PDF es una decisión independiente. |
| `wizard.py` y `wizard/prepare.html` | Seis pasos y guardados explícitos; selección de recursos; generación real o simulada identificada. | El selector de formato es una lista sin explicación por asignatura. El resumen muestra claves internas y omite detalles útiles del envío. El paso Generación no muestra los diagnósticos acotados que ya conserva la solicitud. |
| `editor_forms.py`, `services/editing.py`, `visual-editor.js` | Corrección de textos, soluciones, pistas, figuras y etapas sin otra llamada al proveedor; revisión optimista y vista previa. | La estructura de ejercicios es fija en el formulario. El error visual es genérico; los nombres visuales no están completos en la lista segura de rutas de `schemas.py`. |
| HTML/SVG y Godot | Mismos datos de ejercicio y evaluación del servidor; figuras deterministas; imágenes privadas; teclado y alternativa HTML. | Canvas tiene límites de semántica accesible. No se justifica sustituir los motores ni recompilar Godot por cambios exclusivamente docentes. |
| `learning` y publicación | Eventos mínimos e idempotentes, informes, rúbrica y publicaciones inmutables. Pistas tras tres errores de la misma unidad. | Una nueva demostración debe comprobar el registro real y diferenciarlo de la vista previa docente. |

### Material y proveedor disponibles

La consulta local encontró el Word autorizado «Quema de secuencias», fuente `b3ce176c-7338-49ee-a0b9-15e207549926`, con contenido visual detectado y un PDF privado listo de 15 páginas. No se modificó el material durante la auditoría.

El borrador visual `f684546c-d611-4608-9cc0-4d83a190c3c7` permanece en estado `draft`, revisión 4, plantilla `1.1.3`, con `prompt_version=manual-visual-v1`. Es una referencia preparada manualmente a partir del contenido anterior: **no acredita generación visual real de ese Word por Gemini**. La SPEC 08 documenta una generación real anterior de relaciones textuales; la SPEC 09 documenta una generación visual real con material ficticio de otro caso.

La configuración local declara Gemini habilitado y modelo `gemini-3.5-flash`. Esto confirma configuración, no disponibilidad actual del proveedor ni saldo/cuota. No se hizo una llamada externa a Gemini en esta fase de definición. Se mantiene la autorización para pruebas locales con adultos y contenido ficticio o el material educativo autorizado, sin datos identificables de estudiantes.

## Problemas concretos y prioridad

1. **P0 — Elección poco informada.** El docente debe comprender qué puede representar cada formato antes de generar.
2. **P0 — Fidelidad y variedad no demostradas.** El esquema no evita actividades de memorización desconectadas del objetivo, repeticiones o interpretaciones geométricas erróneas.
3. **P0 — Contexto visual poco explícito.** Seleccionar una imagen para mostrarla no significa que Gemini haya visto sus píxeles. Debe quedar claro si recibirá texto o PDF.
4. **P0 — Correcciones difíciles de localizar.** Hay diagnósticos seguros disponibles, pero faltan mensajes visuales concretos y su presentación en el recorrido guiado.
5. **P0 — Recorrido completo pendiente para el nuevo objetivo.** Falta una evidencia trazable de generación visual real, corrección, publicación temporal y respuesta registrada del caso principal.
6. **P1 — Estructura fija del editor.** Duplicar/eliminar puede ahorrar regeneraciones, pero solo se incorporará después de cerrar P0.

## Alcance

**Incluye en P0**

- Una guía de las cuatro plantillas dentro del paso Actividad, con interacción, límites, ejemplos por asignatura y enlaces a las demostraciones existentes.
- Mejora acotada del prompt a `adaptation-v6`, con instrucciones pedagógicas verificables y ejemplos breves de uso de cada formato.
- Revisión del resumen previo al envío: objetivo, nivel, formato con nombre comprensible, apoyos, modalidad textual/PDF y número de recursos seleccionados.
- Advertencia de los límites de interpretación visual y recomendación del PDF autorizado cuando sea pertinente. La selección y confirmación del docente siguen siendo explícitas.
- Errores accionables de figuras y generación, sin soluciones, contenido crudo ni rutas privadas en diagnósticos o registros.
- Conservación y comprobación de todas las posibilidades actuales de edición, previsualización, rúbrica, publicación, práctica y resultados.
- Validación matemática y de reutilización en Lenguaje, Ciencias e Historia mediante materiales pequeños ficticios o autorizados.

**Incluye en P1, condicionado al cierre de P0**

- Duplicar un ejercicio existente para añadir otro editable del mismo formato y eliminar un ejercicio de un borrador, conservando al menos uno y los límites del contrato.
- No se crearán ejercicios vacíos ni se modificará la cantidad de opciones, elementos o categorías dentro de un ejercicio en este incremento.

**Fuera de alcance**

- Reconstruir la aplicación, cambiar Django/Gemini/Godot, introducir otro proveedor o desarrollar nuevas mecánicas.
- Generación libre de videojuegos, creación manual completa desde cero, imágenes generadas por IA, OCR garantizado o diagramas arbitrarios.
- Chat, adaptación durante la práctica, diagnósticos, nuevas métricas, temporizadores obligatorios o cambios de privacidad/identidad.
- Cambiar invitaciones, infraestructura, facturación, modelo de Gemini o planes de pago.
- Garantizar que un prompt detecte todos los errores semánticos o sustituya la revisión pedagógica.

## Cambios propuestos

### 1. Guía de plantillas y contexto del envío

La guía será contenido de presentación reutilizable, no otra colección de motores o un generador paralelo. La selección continúa usando `SourceConfigurationForm.activity_type`.

| Formato | Qué hará el alumno | Aplicaciones que verá el docente | Límite que se explicará |
| --- | --- | --- | --- |
| Relacionar | Vincular cada elemento con un destino. | Operación–resultado; palabra–significado; animal–hábitat; personaje–acontecimiento. | De 2 a 6 por lado y correspondencia uno a uno. No sirve para varias respuestas compartiendo destino. |
| Clasificar | Asignar cada elemento a una categoría. | Figuras; tipos de palabras; seres vivos; grupos por un criterio explícito. | De 2 a 4 categorías; cada elemento tiene una categoría prevista. |
| Elegir | Escoger una respuesta entre alternativas. | Comprensión, problemas matemáticos, anticipación de patrones y conceptos. | De 2 a 4 alternativas diferentes y una respuesta correcta. |
| Ordenar | Organizar elementos en una secuencia. | Figuras, acontecimientos, procesos y fragmentos narrativos. | De 3 a 6 elementos y un orden completo coherente con la fuente. |

El docente podrá leer la guía y abrir una demostración sin consumir cuota. Los enlaces no perderán la configuración guardada; se mantendrá el aviso de cambios pendientes. El formato elegido nunca se cambiará automáticamente.

Para material visual se distinguirán dos tareas: **interpretar** mediante PDF/texto revisado y **mostrar** imágenes/figuras en la actividad. Si solo se envía texto, se explicará que las descripciones deben contener la información necesaria. Tener un PDF disponible no autoriza su envío por sí solo.

### 2. Propuesta de Gemini y abstención

Se conservan los contratos educativos 1/2 y la proyección de esquema remoto. El prompt versionado pedirá:

- Transformar el material en acciones del alumno: comparar, aplicar, clasificar por un criterio, comprender una relación o anticipar una figura, según el objetivo y formato.
- Preparar preferentemente entre 2 y 4 ejercicios distintos cuando el material lo permita; no rellenar con duplicados ni inventar contenido para alcanzar ese número.
- Utilizar únicamente la fuente revisada y los recursos autorizados. Si el contexto no permite interpretar una figura, pedir revisión en vez de inventar cantidades o geometría.
- Conservar posiciones, cantidades, orden y relaciones relevantes. No deducir una regla única solo de tres valores.
- Usar alternativas plausibles, inequívocas y comparables. La solución debe poder justificarse con el material.
- Ofrecer de 1 a 3 pistas cuando estén activadas, progresivas y centradas en observar o proceder, sin indicar la opción correcta ni el siguiente total.
- Separar ejemplo resuelto y ejercicio; explicar un procedimiento útil en la retroalimentación. La respuesta correcta puede explicarse después de responder, conforme al flujo existente.
- No revelar soluciones futuras en títulos, rótulos o descripciones accesibles. Describir lo observable sigue siendo necesario para el acceso equivalente.
- Ajustar lenguaje, extensión y complejidad al nivel y apoyos, sin utilizar diagnósticos como medida de capacidad.

Existe una tensión que debe comprobarse: el prompt actual pide `{}` ante material insuficiente, mientras el esquema remoto exige campos educativos. Se propone permitir una segunda salida **solo en el contrato del proveedor**, sin convertirla en actividad:

`{"generation_issue":{"reason":"uncertain_visual","suggested_format":null}}`

`reason` tendrá únicamente `insufficient_material`, `uncertain_visual` o `incompatible_format`. `suggested_format` será nulo o uno de los cuatro formatos. Se rechazará cualquier clave adicional o texto libre en este objeto.

El adaptador traducirá esa salida a códigos y mensajes locales permitidos de hasta 64 caracteres, conservados en los campos de error existentes. Las sugerencias serán orientaciones revisables del modelo y no cambiarán la selección. No se guardará una propuesta utilizable ni se publicará nada. Los errores de red y estructura no se presentarán como una incompatibilidad pedagógica diagnosticada.

La compatibilidad de esta alternativa con el modelo configurado se comprobará temprano en una prueba real. Si introduce rechazo o complejidad excesiva del esquema, se conservará la ruta estable de error y se registrará expresamente la limitación; no se declarará resuelta la abstención semántica específica ni se debilitará el contrato para ocultarla.

No habrá una segunda llamada de IA para corregir o aprobar propuestas automáticamente. Las respuestas válidas seguirán siendo borradores pendientes de revisión humana.

### 3. Corrección docente y errores

Se aprovechará el formulario existente para instrucciones, preguntas, soluciones, ejemplos, pistas y figuras. La vista inmediata continuará usando los mismos datos visuales que el reproductor, sin solicitudes a Gemini.

Los mensajes distinguirán: cantidad fuera de 0–64; fila de más de 16 fichas; capacidad insuficiente; posiciones repetidas/fuera de la cuadrícula; conteo distinto de posiciones; secuencia fuera de 2–6 etapas; recurso no autorizado y presupuesto visual excedido. La ayuda de los controles mostrará sus límites.

Se ampliará la lista segura de nombres visuales de `schemas.py` y su traducción a campos comprensibles. Las rutas técnicas desconocidas continuarán ocultas. El paso Generación presentará los diagnósticos ya almacenados por `GeminiRequest`, con orientación para revisar texto/PDF, recurso o formato. No se mostrarán respuestas crudas del proveedor.

Un error conservará la entrada docente y el borrador guardado. Se mantendrán conflictos 409, revisión vigente, invalidación de rúbrica y reintento explícito. Consultar estado o volver a un paso no generará otra solicitud.

### 4. Evaluación de duplicar y eliminar — P1

El backend ya acepta contenido completo validado, pero el formulario reconstruye los ejercicios desde el borrador guardado. Esto hace viable una operación acotada sobre un ejercicio completo; un editor de estructura libre exigiría más cambios.

Si P0 está validado, se incorporarán acciones explícitas de **guardar y duplicar** y **guardar y eliminar** usando la revisión enviada. Se validarán primero los campos actuales y después el contenido resultante. Un error no eliminará datos.

La copia conservará sus figuras y soluciones locales y recibirá un identificador de ejercicio nuevo; los identificadores de ejercicios conservados no cambiarán. No se superarán 20 ejercicios ni los presupuestos de fichas/imágenes. Al eliminar, se conservará al menos uno y se ajustará el manifiesto de referencias utilizadas; los archivos originales no se borrarán como efecto de esta acción. Se respetarán las retenciones y limpieza existentes.

Se probarán doble envío, conflicto de revisión, permisos y rollback. No se permitirá operar sobre una publicación. Si no hay tiempo o estas garantías fallan, P1 quedará documentado como pendiente y se entregará el editor estable con las correcciones P0.

## Datos, compatibilidad y archivos afectados

No se prevén nuevas tablas, migraciones, versiones del contrato educativo ni dependencias. Se reutilizan `ActivityPreparation`, `ActivityAdaptation`, `GeminiRequest`, los recursos privados y los modelos de `learning`. El objeto de abstención pertenece exclusivamente al transporte del proveedor; no es `ActivityAdaptation.content`.

Se conservan hashes, publicaciones y ejecuciones históricas. El nuevo prompt se aplica a solicitudes nuevas. Las claves anteriores siguen identificando su resultado original; no se regeneran automáticamente al abrirlas. Las plantillas `1.0.2` y `1.1.3` continúan disponibles y no se sobrescriben sus artefactos.

| Archivos | Cambio acotado previsto |
| --- | --- |
| `templates/adaptations/wizard/prepare.html`, `adaptations/wizard.py`, `adaptations/forms.py`, `adaptations/static/adaptations/wizard.css` | Guía, resumen, advertencias, diagnósticos y estados. Reutilizar demostraciones y guardados actuales. |
| Nuevo `adaptations/template_guidance.py` | Datos breves de ayuda por formato, reutilizables sin lógica de generación. |
| `adaptations/services/gemini.py` | Prompt v6, límites pedagógicos y salida controlada de abstención. |
| `adaptations/services/generation.py`, `adaptations/api.py` | Integración de códigos seguros y su presentación, preservando reservas, cuotas y autorización. |
| `adaptations/schemas.py`, `adaptations/visual_fields.py`, `adaptations/static/adaptations/visual-editor.js` | Rutas visuales permitidas, errores comprensibles y ayuda por control. |
| `adaptations/editor_forms.py`, `adaptations/views.py`, `services/editing.py`, `templates/adaptations/editor.html` | Cambios mínimos para errores; acciones de ejercicios solamente si se habilita P1. |
| `accounts/tutorials.py`, `templates/accounts/accessibility_help.html` | Explicar la selección y las nuevas acciones realmente disponibles. |
| `adaptations/tests/`, `learning/tests/` | Casos de contenido, proveedor, edición y recorrido hasta respuestas/eventos, con datos ficticios. |
| Nuevos `adaptations/tests/fixtures/spec10/` y `docs/spec-10-validacion.md`, `README.md` | Materiales pequeños reutilizables, evidencia y guía final. |

`document_preparation.py`, los reproductores y el módulo de resultados son puntos de integración y regresión. No se modificarán sin un fallo reproducible dentro del recorrido. Un cambio imprescindible en Godot requeriría otra versión y hashes; no forma parte del plan inicial.

## Casos de aceptación de contenido

### Quema de Secuencias — principal

Se usará el Word/PDF autorizado con objetivo «Reconocer patrones visuales y anticipar el crecimiento de figuras», nivel quinto y sexto básico y formato **elegir** para la prueba de anticipación. La elección es de esta prueba; la aplicación conserva los cuatro formatos.

El caso geométrico de referencia tendrá dos columnas y, respectivamente, una, dos y tres filas: **2, 4 y 6 fichas**. La pregunta será cuántas habrá en la cuarta figura si se añade otra fila igual: **8**, con alternativas plausibles como 6, 8, 10 y 12. No basta con escribir «dos, cuatro, seis» en una etiqueta; las tres figuras deberán verse y poder corregirse.

Se comprobarán la cantidad y posición de cada ficha, solución, alternativas, ejemplo distinto, pistas sin respuesta explícita, retroalimentación y teclado. El caso 2–4–6 será una referencia explícita de prueba: si esa geometría no corresponde a la sección elegida del Word, no se atribuirá al documento; se probará separadamente como material ficticio.

Estas referencias adicionales se declararán con su geometría, no como reglas inferidas automáticamente:

| Cantidades de las tres figuras | Geometría de la fixture | Cuarta figura esperada en esa fixture |
| --- | --- | --- |
| 1, 2, 3 | Fila que incorpora una ficha por etapa. | 4 |
| 2, 4, 6 | Dos columnas y una fila adicional por etapa. | 8 |
| 4, 7, 10 | Centro y tres brazos de una, dos y tres fichas. | 13 |
| 4, 8, 12 | Cuatro brazos que crecen; centro vacío. | 16 |
| 1, 4, 9 | Cuadrados de 1×1, 2×2 y 3×3. | 16 |
| 2, 6, 12 | Rectángulos de 1×2, 2×3 y 3×4. | 20 |

Son fixtures de validación, no una ruta especial de producción ni un catálogo de respuestas incrustadas para ese documento. La aceptación visual real exige comparar lo generado por Gemini con la fuente utilizada y registrar los desacuerdos; Pydantic no realiza esa aprobación.

### Otras asignaturas

Se prepararán materiales pequeños ficticios y explícitos, sin estudiantes reales:

- **Lenguaje:** texto breve con preguntas de comprensión en elegir y fragmentos narrativos en ordenar. Las respuestas se deben justificar por el texto.
- **Ciencias:** seres vivos y un criterio de clasificación declarado; etapas del ciclo del agua en ordenar, sin secuencias científicamente contradictorias.
- **Historia:** personajes y acontecimientos de una cronología ficticia identificada como tal; ordenar fechas y relaciones del material. No se presentarán hechos inventados como historia real.

Se revisarán al menos una generación real por asignatura y el caso matemático, cubriendo conjuntamente los cuatro formatos. Los otros casos del cuadro se comprobarán también mediante fixtures e integración. Una variante sin prueba real se identificará como tal, aunque su fixture manual o simulada sea correcta.

## Plan de implementación priorizado

### P0 — entrega principal

1. **Base reproducible.** Conservar el commit inicial y registrar pruebas, configuración autorizada y material de aceptación. Preparar las fixtures pequeñas y una rúbrica de revisión semántica: fuente, objetivo, pregunta/solución, geometría, pistas, nivel y apoyos.
2. **Guía de selección.** Incorporar ayudas y enlaces de los cuatro formatos en Actividad. Verificar teclado, configuración conservada y ausencia de llamadas al proveedor.
3. **Resumen y modalidad.** Mostrar nombres comprensibles, apoyos y recursos; distinguir texto/PDF y exhibir sus límites. Mantener confirmación antes de enviar PDF.
4. **Errores de corrección.** Mejorar mensajes y rutas visuales seguras; mostrarlos en el asistente y formulario sin perder entradas. Añadir regresiones antes de modificar el prompt.
5. **Calidad del proveedor.** Introducir `adaptation-v6` y la abstención controlada. Probar el esquema remoto temprano con una llamada autorizada; verificar formato, objetivo, apoyos, referencias y errores sin relajarlos.
6. **Generación real de referencia.** Generar una propuesta nueva desde Quema, comparar fuente y figuras, corregirla mediante el editor y conservar el resultado para revisión. No modificar ni reutilizar el borrador manual como evidencia de generación real.
7. **Recorrido completo.** Publicar únicamente una copia temporal para perfiles adultos ficticios, responder por teclado en HTML y Godot, y comprobar evaluación, deduplicación, eventos y separación de la vista previa. Retirar los datos temporales; dejar el borrador del usuario pendiente de revisión.
8. **Reutilización y cierre P0.** Validar materiales de otras asignaturas y regresiones; registrar separado qué pasó con fixtures, simulación, proveedor real y navegador. Corregir solo fallos reproducidos del recorrido.

### P1 — únicamente con P0 comprobado

9. **Operaciones de ejercicios.** Implementar duplicar/eliminar con guardado, permisos, revisión, límites y rollback. Si la estabilidad o el plazo no lo permiten, registrar la postergación sin alterar el editor estable.

### Entrega

10. **Evidencia y uso.** Completar `docs/spec-10-validacion.md`, actualizar ayuda/README y entregar el borrador generado para revisión, junto con los límites y operaciones disponibles. Mantener los cambios revisables y no hacer merge ni publicar contenido real automáticamente.

Como organización propuesta: el primer día prioriza los pasos 1–5; el segundo, 6–8 y la entrega. El paso 9 solo entra si queda margen. No se presenta esta distribución como tiempo medido ni se sacrifican P0 o sus pruebas para añadir P1.

## Criterios de aceptación

### Obligatorios P0

- [x] Antes de generar, el docente puede leer qué hará el alumno en cada formato, sus límites y ejemplos de las cuatro asignaturas, y abrir la demostración sin consumir cuota.
- [x] El resumen muestra objetivo, nivel, formato, apoyos, recursos y modalidad; cambiar de pantalla no altera silenciosamente esas decisiones.
- [x] El envío de PDF exige la confirmación y representación autorizada existentes. Seleccionar recursos no se anuncia como lectura automática de sus píxeles.
- [x] Las nuevas solicitudes conservan exactamente objetivo, formato y apoyos. No reciben identidad, diagnósticos, claves o rutas internas.
- [x] El proveedor puede producir una propuesta válida o un error controlado; no se cambian soluciones ni se generan sustitutos para ocultar un fallo. La abstención semántica específica queda comprobada o documentada como limitación explícita, sin afirmar que existe cuando no pudo validarse.
- [x] El caso matemático generado realmente tiene figuras observables y fidelidad revisada respecto a la fuente utilizada; el caso 2–4–6 representa la geometría declarada y evalúa 8 para la cuarta figura.
- [x] Las seis referencias geométricas tienen pruebas de cantidades, distribución y orden; ninguna prueba deduce una regla única de tres valores sin su geometría declarada.
- [x] Las propuestas reales revisadas cumplen fuente/objetivo, variedad justificada, pregunta-solución, alternativas razonables, pistas sin respuesta y nivel. Se registran también los rechazos; un esquema válido no basta.
- [x] La reutilización queda comprobada con Lenguaje, Ciencias e Historia y los cuatro formatos; se identifica qué variantes no recibieron una llamada real.
- [x] El docente modifica instrucciones, soluciones, pistas y figuras, obtiene una vista inmediata y guarda sin otra llamada a Gemini. Los errores indican el campo y conservan el trabajo.
- [x] La revisión cambia e invalida la rúbrica cuando corresponde; un formulario obsoleto no sobrescribe una revisión nueva. Las publicaciones y ejecuciones anteriores no cambian.
- [x] La copia temporal publicada utiliza el contenido guardado y revisado que se previsualizó. El alumno ficticio puede completarla por teclado; el servidor evalúa y registra los eventos esperados sin duplicados.
- [x] Las pistas conservan el umbral de tres errores de la misma unidad. Ejemplos, voz y reintentos mantienen su comportamiento según apoyos; no aparecen cronómetros obligatorios.
- [x] Timeout, cuota, contenido insuficiente, figura inválida y error del proveedor conservan fuente, preparación y resultados previos; el reintento es explícito y no crea actividad activa accidentalmente.
- [x] Las pantallas modificadas conservan foco, etiquetas, preferencias y legibilidad a 320/390 píxeles con texto ampliado y alto contraste. Las verificaciones de Canvas se registran por separado.
- [x] Pasan la suite existente y las regresiones nuevas aplicables; los defectos pendientes se documentan y no se declara una validación pedagógica o WCAG integral.

### Condicionados P1

- [ ] Duplicar/eliminar conserva al menos un ejercicio, los límites, identificadores de lo conservado, soluciones y manifiesto válido; no llama a Gemini ni opera sobre publicaciones.
- [ ] Conflictos, doble envío, errores y rollback no borran trabajo ni aprueban contenido. Si se posterga P1, el registro de entrega lo señala expresamente.

## Pruebas realizadas y resultados de esta auditoría

El 14 de diciembre de 2026 se ejecutó la suite **sin modificar código de producto**:

| Tipo | Ejecución y resultado | Qué demuestra |
| --- | --- | --- |
| Unitarias e integración de Django/PostgreSQL | `manage.py test --noinput`: **583 correctas**, 161,647 segundos. | Regresión automatizada del estado inicial, incluidas concurrencia, permisos, contratos, generación, edición, publicación y resultados. |
| JavaScript | `node --test adaptations/tests/*.test.cjs accounts/tests/*.test.cjs learning/tests/*.test.cjs`: **12 archivos de prueba correctos**. | Controles, sesiones, apoyos, figuras y puentes mediante sus entornos de prueba. |
| Protocolo | Comando documentado en README para `protocol.test.js`: **23 comprobaciones correctas**. | Validaciones del canal; no equivale a interacción real en Canvas. |
| Consulta de preparación | Fuente visual, PDF listo de 15 páginas y borrador manual revisión 4 comprobados. | Disponibilidad local de los datos, sin modificar ni enviar el material. |
| Proveedor simulado/SDK sustituido | Cobertura dentro de la suite existente. `RealAdapterTests` sustituye el cliente con un mock. | Esas pruebas no son llamadas reales a Gemini. |
| Gemini real, nuevas fixtures e interfaz SPEC 10 | No se ejecutaron durante la auditoría inicial; resultados posteriores en el [registro final](../docs/spec-10-validacion.md). | La auditoría inicial se distingue de la implementación aprobada y sus pruebas reales. |

Las pruebas específicas se añadieron junto a los cambios aprobados. Se ejecutaron las enfocadas por incremento y la suite completa al integrar el conjunto. Las llamadas reales utilizaron los servicios existentes y sus cuotas, sin eludir el límite ni automatizar reintentos de consumo incierto.

El registro final incluirá: material y modalidad, versión de prompt/modelo, procedencia real/simulada/manual, identificador de solicitud/borrador, resultado estructural, revisión semántica, corrección docente, contenido publicado temporalmente y eventos observados. Se registrarán tokens y fallos cuando el proveedor los reporte, sin secretos ni datos estudiantiles.

## Decisiones, riesgos y limitaciones

- **Reutilizar lo existente.** Dibujos, editor, cuatro interacciones y evaluación ya funcionan. Se corrigen puntos concretos del recorrido en vez de crear un motor o una arquitectura nueva.
- **Separar validación estructural de pedagógica.** Los conteos internos pueden ser válidos y la figura equivocada. La comparación con la fuente y revisión humana siguen siendo obligatorias.
- **Conservar la decisión docente.** Ni una recomendación de formato ni la existencia de PDF autorizan un cambio o envío automático.
- **Mantener seguridad y compatibilidad.** El contrato adicional de abstención no se entrega al alumno. No admite instrucciones ejecutables ni texto libre del proveedor. Objetivo, apoyos, manifiesto y permisos siguen bajo control del servidor.
- **P1 subordinado a P0.** El usuario confirmó esta prioridad; añadir ejercicios completamente vacíos queda fuera para reducir riesgo de formularios incompletos y referencias inválidas.
- **No confundir evidencia.** Una fixture manual, el simulador o un cliente SDK sustituido no acreditan adaptación real. La prueba principal requiere una solicitud nueva y revisión semántica.
- **Disponibilidad externa.** La cuota, latencia o rechazo del esquema pueden impedir una prueba real. Se registra el fallo y se conserva la versión estable; no se activa pago, otro modelo ni proveedor como sustitución silenciosa.
- **Alcance de accesibilidad.** HTML es la alternativa semántica inicial. Las verificaciones automáticas y de teclado no acreditan lectores de pantalla, dispositivos físicos o usabilidad con niños.

## Trabajo futuro

Creación manual completa desde cero; edición libre de estructuras y mecánicas; generación arbitraria de videojuegos; motores o representaciones nuevos; generación de imágenes; OCR y reconstrucción avanzada de diagramas; adaptación dinámica durante la práctica; revisión semántica automática adicional; cambios generales de infraestructura y validación institucional con menores.

El usuario aprobó la SPEC 10 y autorizó su implementación priorizando el recorrido completo. Se cerraron los pasos 1–8 y 10: 590 pruebas Django, 13 archivos JavaScript, 23 comprobaciones del protocolo, build Godot 1.1.4, cinco recorridos HTTP completos y prácticas por teclado. El paso 9 (P1) se pospone conforme a su condición, para entregar P0 estable después de resolver fallos reales de proveedor y contraste. El borrador generado del fragmento de Quema queda pendiente de revisión humana; el PDF completo agotó el timeout y no se declara validado. La evidencia distingue material ficticio, correcciones docentes, llamadas reales y pruebas con mocks. No hubo commit, push ni merge.
