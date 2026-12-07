# SPEC 04 — Adaptación y análisis pedagógico con Gemini

> **Estado:** Aprobado
>
> **Depende de:** SPEC 01 — Autenticación y registro por invitación; SPEC 02 — Página principal por rol; SPEC 03 — Actividades de Godot
>
> **Fecha:** 2026-11-18
>
> **Objetivo:** Apoyar a docentes con Gemini para adaptar actividades Word y Godot y analizar la evolución de estudiantes a partir de resultados registrados.

## Propósito y decisiones confirmadas

El profesor selecciona un objetivo de aprendizaje y apoyos concretos, obtiene una propuesta, la edita y la prueba antes de publicar una copia adaptada. El material original se conserva.

Se admiten contenidos de distintas materias mediante cuatro formatos: relacionar elementos, clasificar en categorías, elegir una respuesta y ordenar secuencias. «Cualquier actividad educativa» se interpreta como variedad de contenidos que puedan representarse en esos formatos. La creación libre de juegos con mecánicas nuevas queda fuera de esta entrega.

El usuario confirmó incluir Word y ZIP en esta misma SPEC. Para los ZIP aceptó limitar la adaptación a paquetes preparados con JSON editable y una plantilla compatible. También confirmó crear las cuatro plantillas base en Godot y conservar sus proyectos editables en el repositorio.

El acceso a Gemini todavía no está configurado. Su modalidad, modelo y condiciones de activación se tratan expresamente en esta especificación.

El usuario amplió el alcance para analizar la evolución de un estudiante entre varias actividades e intentos. Confirmó registrar aciertos y errores por ejercicio, intentos y pistas solicitadas, sin respuestas de texto libre ni tiempo activo. El informe se genera automáticamente al finalizar cada actividad y lo consulta el docente. Los resultados e informes tienen una retención máxima de 90 días en el prototipo, pendiente de validación institucional para datos reales.

## Alcance

**Incluye**

- Una herramienta «Adaptar actividad con IA» para docentes y administradores, accesible desde la gestión de actividades.
- Carga de Word `.docx` y extracción de texto y tablas para revisión del docente.
- Carga de ZIP adaptables y adaptación de publicaciones propias que cumplan el mismo contrato.
- Gemini como generador de contenido educativo estructurado. Las llamadas se realizan exclusivamente desde el servidor.
- Cuatro plantillas propias de Godot con contenido configurable mediante datos validados.
- Selección de objetivo, nivel educativo y apoyos por parte del docente.
- Borradores persistentes con edición de textos, preguntas, opciones, soluciones, ejemplos y pistas mediante formularios.
- Previsualización, revisión pedagógica y publicación de una copia con portada y estudiantes autorizados.
- Ejecución por el estudiante en la página, sin llamadas suyas a Gemini.
- Una alternativa con texto y controles HTML accesibles para las mismas cuatro interacciones.
- Conservación privada del archivo fuente y trazabilidad entre fuente, borrador y copia publicada.
- Registro mínimo de resultados de estudiantes autenticados en las cuatro plantillas compatibles, compartido entre Godot y el modo HTML.
- Historial por estudiante y actividad, con análisis automático para el docente que utiliza resultados anteriores autorizados.
- Procesamiento del análisis en segundo plano, revisión docente del informe y eliminación automática de resultados e informes vencidos.

**Fuera de alcance**

- Transformar automáticamente cualquier juego compilado, descompilar PCK o modificar código arbitrario con IA.
- Subir proyectos fuente de terceros para ejecutarlos o exportarlos en el servidor.
- PDF, Word antiguo `.doc`, documentos con macros, OCR y conservación del diseño visual exacto del Word.
- Generación de imágenes, pictogramas, voces mediante IA o incorporación de imágenes aportadas por el docente.
- Chat estudiantil con Gemini, adaptación automática según respuestas de un menor y perfiles clínicos.
- Calificaciones oficiales, decisiones automáticas de promoción o nivel, respuestas de texto libre y medición del tiempo activo de estudiantes.
- Seguimiento de visitantes o de ZIP que no implementen el contrato de interacción de estas plantillas.
- Cursos, nuevas reglas de identidad de menores y preferencias globales de accesibilidad.
- Descarga de documentos Word/PDF adaptados, facturación y despliegue de infraestructura.

## Flujo docente y caso de referencia

1. El docente entra en «Adaptar actividad con IA» y sube un Word o ZIP compatible. También puede partir de una actividad propia adaptable.
2. El servidor valida el archivo y conserva una fuente privada. Presenta el contenido extraído y señala los elementos que no pudo interpretar.
3. El docente revisa y puede corregir el contenido que se utilizará. Indica el objetivo, el nivel educativo y uno de los cuatro formatos.
4. Selecciona los apoyos. La interfaz muestra el texto educativo que se enviará al proveedor. La selección de estudiantes se realiza después y no forma parte de esa solicitud.
5. «Generar adaptación» solicita una propuesta a Gemini. El servidor valida su estructura antes de crear el borrador y su previsualización.
6. El docente edita la propuesta, revisa las soluciones y prueba la interacción. Editar incrementa la revisión del borrador e invalida cualquier revisión pedagógica previa.
7. Selecciona portada y estudiantes. Confirma claridad, pertinencia pedagógica, distractores y funcionamiento de los apoyos.
8. Publica la revisión que acaba de comprobar. La copia aparece en el catálogo de esos estudiantes y conserva su vínculo con la fuente.
9. Después de las ejecuciones estudiantiles, consulta sus resultados y el informe longitudinal generado automáticamente. Revisa la interpretación y decide si conviene preparar otra adaptación mediante el flujo docente anterior.

Un cambio de pantalla o cierre de sesión conserva los borradores guardados. El trabajo pendiente de guardar se señala antes de abandonar el editor.

### Ejemplo ficticio: «oveja → animales»

La dificultad descrita por el usuario es comprender la relación entre una palabra y una categoría. El objetivo propuesto para revisión docente es reconocer la pertenencia de elementos a una categoría semántica.

- La explicación inicial define la relación con lenguaje breve.
- Un ejemplo diferente muestra que «perro» y «gato» pertenecen a «animales».
- El ejercicio presenta «oveja» y permite elegir entre categorías comprensibles, por ejemplo «animales» y «transportes».
- Ante un error ofrece una pista sobre el criterio de clasificación y permite otro intento.
- La lectura de la consigna es opcional y puede detenerse. El avance no tiene cronómetro.

El docente comprueba vocabulario, categorías, pistas y distractores para el nivel indicado. Esta secuencia es una propuesta del producto pendiente de validación pedagógica. No se presenta como tratamiento ni como una adaptación universal para estudiantes con TEA.

## Registro de resultados y análisis pedagógico

### Ejecuciones y métricas

El registro se limita a estudiantes autenticados, habilitados y autorizados para abrir una copia publicada. Las previsualizaciones docentes y las pruebas de plantilla no producen resultados estudiantiles.

Al comenzar, el servidor crea una ejecución vinculada al estudiante de la sesión, la actividad y su revisión de contenido. Reanudar conserva la ejecución abierta de esa revisión. «Volver a practicar» después de finalizar crea una ejecución distinta, sin reemplazar resultados anteriores.

Cada envío válido de una respuesta genera un evento con UUID. La corrección se calcula en el servidor. El cliente no puede declarar el estudiante, los aciertos o el número de intentos. Reenviar el mismo evento no duplica sus contadores.

La unidad evaluable depende del formato:

| Formato | Unidad registrada |
| --- | --- |
| Relacionar | Cada elemento de la izquierda relacionado con uno de la derecha. |
| Clasificar | Cada elemento asignado a una categoría. |
| Elegir | La elección de una respuesta para un ítem. |
| Ordenar | El envío de una secuencia completa para un ítem. |

Se conservan la unidad, el resultado correcto/incorrecto y la secuencia de eventos. La opción o secuencia enviada se utiliza para validar y se descarta después. No se guardan respuestas de texto libre ni grabaciones. Cada solicitud válida de una pista genera un evento específico; esa métrica indica que se pidió una pista, no demuestra que se haya leído o comprendido.

El resumen calculado en el servidor muestra unidades previstas, unidades respondidas, aciertos en el primer intento, unidades resueltas al menos una vez, intentos correctos e incorrectos y pistas solicitadas. Los porcentajes indican su denominador y no cuentan las unidades sin responder como respuestas erróneas. Se diferencia el porcentaje de unidades respondidas del porcentaje de aciertos.

Las marcas técnicas de creación, orden y finalización permiten organizar el historial y aplicar la retención. No se calculan ni interpretan como tiempo activo, velocidad de aprendizaje o atención.

El control «Finalizar actividad» cierra la ejecución en el servidor y puede utilizarse aunque queden unidades sin responder. La página distingue una ejecución finalizada con unidades pendientes de una ejecución resuelta por completo. Cerrar la pestaña no equivale a finalizar.

### Generación automática del informe

El cierre guarda los resultados y crea una única solicitud de análisis en la misma transacción. La respuesta al estudiante no espera a Gemini y muestra la finalización aunque el proveedor esté caído, deshabilitado o sin cuota.

Un proceso de la misma aplicación Django, `python manage.py process_learning_analyses`, recoge los análisis pendientes en PostgreSQL. No se introduce un broker externo ni un microservicio. La opción `--once` procesa un lote acotado y permite verificar el funcionamiento en desarrollo.

Cada informe tiene como referencia la ejecución que lo originó. El contexto incluye esa ejecución y hasta diecinueve ejecuciones anteriores finalizadas, de un máximo de diez actividades compatibles, dentro de los 90 días y autorizadas para el docente destinatario. La fecha de corte es la finalización de la ejecución de referencia. No se incorporan resultados posteriores aunque la tarea se procese más tarde.

El informe identifica cuántas ejecuciones y actividades se consideraron y si el historial se limitó por permisos, caducidad o tamaño. Una ejecución sin respuestas evaluables produce el estado «Sin resultados suficientes», sin llamada al modelo. Con una sola ejecución puede describir resultados, pero declara que todavía no hay una evolución longitudinal que comparar.

El informe contiene:

- Resumen descriptivo de resultados y evolución observada.
- Fortalezas y dificultades observadas en las tareas, vinculadas a evidencias concretas.
- Patrones de intentos y solicitud de pistas.
- Sugerencias de apoyos o de próximas actividades para que el docente las revise.
- Limitaciones de la muestra y de la comparabilidad entre actividades.

Gemini recibe métricas agregadas calculadas por el servidor, objetivos educativos, formatos, apoyos y referencias locales a evidencias. No recibe nombres, correos, identificadores de cuenta, UUID de ejecuciones ni fechas exactas del estudiante. El servidor conserva la relación con la identidad para mostrar el informe al docente autorizado. Quitar identificadores directos no permite afirmar que estos datos individuales sean anónimos.

No se considera que dos actividades tengan igual dificultad por compartir formato o porcentaje de aciertos. Se señalan los cambios de contenido, objetivo, revisión o apoyos. Los informes no afirman una mejora general de aprendizaje cuando solo hay resultados diferentes en tareas diferentes.

La salida usa el esquema `aprendo.learning-analysis.v1`, definido en `learning/schemas.py`: `summary`, `observations`, `strengths`, `observed_difficulties`, `suggestions` y `limitations`. Cada observación, fortaleza, dificultad o sugerencia incluye `evidence_refs` existentes en el resumen enviado. Se rechazan referencias desconocidas, código, campos extra y datos de identidad.

Se admiten hasta diez observaciones y cinco sugerencias, con textos de hasta 600 caracteres por entrada y un resumen de hasta 1.500. El resumen de entrada tiene un máximo de 30.000 caracteres y la salida completa un máximo de 64 KiB. Si el detalle supera el límite, se agrupa por actividad y se informa del recorte. Las cifras mostradas junto al texto provienen del cálculo del servidor, no de cifras que proponga el modelo.

Los informes generados se identifican como propuestas de IA pendientes de revisión. El docente puede marcar que revisó la interpretación. Las recomendaciones no modifican actividades, apoyos, grupos o permisos automáticamente ni se presentan al estudiante como un diagnóstico o una calificación oficial.

Los errores de clasificación del ejemplo «oveja → animales» pueden fundamentar una observación sobre esa tarea. No permiten concluir una causa clínica, un diagnóstico, una capacidad intelectual o que el estudiante no pueda aprender. Las hipótesis pedagógicas se distinguen de los hechos registrados.

### Alcance de acceso y retención

El docente consulta resultados de sus actividades en las que el estudiante mantiene asignación. El historial enviado al modelo se limita a ese mismo alcance. No se combinan datos de otros docentes para enriquecer un informe sin autorización. Los administradores conservan las facultades explícitas de gestión del proyecto.

El acceso a un informe vuelve a comprobar el permiso sobre su estudiante y las actividades usadas como evidencia. Si pierde autorización sobre alguna, no se muestra una narrativa que todavía contenga esos datos. Se invalida para ese acceso. Un informe futuro utiliza únicamente la evidencia que siga autorizada.

Las ejecuciones y sus eventos caducan a los 90 días de la creación de la ejecución, esté finalizada o no. Finalizarla o reanudarla no renueva el plazo. Un informe tiene un plazo máximo de 90 días y caduca antes si lo hace alguna evidencia que contiene. Regenerarlo no prolonga la conservación de datos estudiantiles ya vencidos.

Las consultas y el trabajador excluyen inmediatamente los registros vencidos. El comando `python manage.py purge_learning_data` elimina las ejecuciones y eventos vencidos, los informes que dependan de ellos y las solicitudes pendientes asociadas. El trabajador ejecuta esta limpieza al iniciar y después cada hora. Su ejecución y supervisión se documentan para que la retención no dependa de que un docente abra una pantalla.

Las páginas y API privadas de resultados e informes usan `Cache-Control: no-store`. Una copia en caché no conserva un acceso que ya haya caducado o se haya revocado.

La eliminación de una cuenta estudiantil también elimina sus resultados e informes cuando se ejecute el flujo autorizado de eliminación de cuenta. Retirar una asignación o desactivar una cuenta no se confunde con ese flujo ni renueva la retención.

## Requisitos pedagógicos y de accesibilidad

| Propósito | Comportamiento verificable |
| --- | --- |
| Accesibilidad | Las cuatro tareas pueden realizarse por teclado y con controles HTML etiquetados. La información no depende solo del color, del sonido o del arrastre. |
| Ritmos diferentes | Se puede repetir la consigna, pedir pistas, volver a intentar y avanzar sin penalización temporal. |
| Interacción activa | El estudiante selecciona relaciones, categorías o respuestas, o mueve elementos de una secuencia. Recibe retroalimentación sobre su acción. |
| Rigor pedagógico | Se muestra el objetivo original junto con la propuesta. El docente revisa las soluciones y confirma la coherencia entre objetivo, ejercicio y apoyos antes de publicar. |

Los apoyos seleccionables son `brief_instructions`, `worked_examples`, `graded_hints`, `one_task_per_screen`, `unlimited_retries` y `optional_read_aloud`. La primera versión no incorpora límites de tiempo. La lectura en voz alta permanece apagada hasta una acción explícita del estudiante.

Las pistas orientan sobre el criterio o el procedimiento. No seleccionan ni completan la respuesta del ejercicio por el estudiante. Los ejemplos resueltos usan elementos diferentes de los que se preguntan.

El modo HTML ofrece las mismas preguntas, apoyos y validación que Godot. Relacionar y clasificar se resuelven mediante selección. Ordenar ofrece botones «Subir» y «Bajar». Alternar la presentación conserva la pregunta actual en memoria.

Se comprueban foco visible, etiquetas, mensajes de error comprensibles, contraste de texto normal de al menos 4,5:1, ampliación del texto al 200 % y uso del editor y modo HTML a 320 píxeles CSS sin pérdida de controles. Se toma como objetivo [WCAG 2.1 AA](https://www.w3.org/TR/WCAG21/). La comprobación de Godot/Canvas se registra por separado.

La síntesis de voz depende de las voces disponibles en el dispositivo y navegador. Si no hay voz utilizable en español, se informa y la actividad continúa con texto. No se promete funcionamiento sin conexión de todas las voces. Estas limitaciones están descritas en la [documentación de TTS de Godot](https://docs.godotengine.org/en/stable/tutorials/audio/text_to_speech.html).

## Arquitectura e integración

Se mantiene la arquitectura N-capas: presentación con Django, HTML y Godot; lógica en servicios de Django; persistencia mediante el ORM y PostgreSQL. Gemini es un proveedor externo llamado por la capa de negocio.

La aplicación `adaptations` concentra fuentes, generación y publicación. La aplicación `learning` concentra ejecuciones, métricas e informes. Sus vistas delegan las reglas de negocio en servicios. Se incorpora Django REST Framework para las interfaces JSON de generación, ejecución y resultados, conforme a la arquitectura prevista. DRF se incorporó a `requirements.txt` en el paso 1, conservando las vistas de cuentas y su autenticación.

Las páginas y las API reutilizan la sesión de Django. Las peticiones de modificación usan CSRF. La [autenticación de sesión de DRF](https://www.django-rest-framework.org/api-guide/authentication/#sessionauthentication) requiere CSRF en las solicitudes autenticadas que modifican datos.

### Plantillas controladas y contrato del ZIP

El proyecto `godot/adaptive-activities/project.godot` contendrá cuatro escenas: `relacionar.tscn`, `clasificar.tscn`, `elegir.tscn` y `ordenar.tscn`. Compartirán componentes y un protocolo de comunicación con la página.

Las exportaciones serán Web, de un solo hilo, sin PWA ni extensiones de terceros. El editor y las plantillas de exportación deben tener la misma versión. La versión y los comandos reproducibles se registrarán en `godot/adaptive-activities/toolchain.json` y en su README al verificar el entorno disponible.

Los identificadores de plantilla son `relacionar`, `clasificar`, `elegir` y `ordenar`. El registro `godot/adaptive-activities/templates.json` identifica cada versión compatible y las rutas y SHA-256 de sus archivos ejecutables. Los artefactos de exportación se generan desde los proyectos del repositorio mediante un proceso controlado.

Un ZIP adaptable contiene los archivos Web y dos archivos adicionales en rutas exactas:

| Archivo | Contenido |
| --- | --- |
| `aprendo/manifest.json` | `format="aprendo-adaptable"`, `schema_version=1`, `template_id`, `template_version` y `entrypoint`. |
| `aprendo/content.json` | Contenido educativo y soluciones conforme al esquema canónico de esta SPEC. |

El importador comprueba los hashes de todos los archivos ejecutables contra el registro local de la plantilla. El contenido editable queda fuera de esos hashes. No acepta archivos adicionales ajenos a la versión registrada.

Se conserva la validación de rutas, firmas, tamaños, duplicados, cifrado y enlaces simbólicos de la SPEC 03. La excepción para los dos JSON se aplica únicamente al importador adaptable y a sus rutas exactas. No se habilita una aceptación general de JSON o HTML de usuario.

Gemini recibe los datos educativos normalizados. Nunca recibe ni ejecuta JS, WASM, PCK o scripts de Godot. La copia adaptada utiliza la exportación controlada de la plantilla, aunque la fuente haya sido un ZIP.

Un ZIP sin manifiesto, con versión desconocida o con hashes distintos muestra «Este paquete puede ejecutarse mediante el flujo habitual si cumple sus requisitos, pero no tiene un formato compatible para adaptarlo». No se promete que cualquier ZIP sea ejecutable ni adaptable.

Godot admite cargar contenido durante la ejecución y combinarlo con solicitudes HTTP, según su [documentación de carga de archivos](https://docs.godotengine.org/en/stable/tutorials/io/runtime_file_loading_and_saving.html). En esta integración, la página entrega a la plantilla solo los datos permitidos.

### Ejecución y separación de soluciones

- La copia generada se representa mediante un `Activity` propio, inicialmente inactivo. Mantiene ese identificador durante la edición y publicación del borrador.
- La previsualización usa una portada neutra incluida con las plantillas. El docente puede elegir la portada definitiva antes de publicar, reutilizando las validaciones de imagen de la SPEC 03.
- Las fuentes, los prompts y los JSON completos con soluciones permanecen privados. No se copian a una ruta de archivos que pueda descargar el estudiante.
- La página obtiene una proyección del contenido sin soluciones. El servidor valida cada respuesta contra la revisión publicada y devuelve retroalimentación acotada.
- La página del mismo origen realiza las peticiones autenticadas a la API. El iframe no recibe cookies, CSRF ni credenciales del proveedor.
- Godot se comunica con la página mediante `postMessage`. Se comprueban `event.source`, un nonce por instancia, versión del protocolo, comandos permitidos y tamaños. El origen opaco del iframe no se considera prueba de autenticidad.
- La página fija la actividad y revisión autorizadas. Los mensajes del iframe no pueden sustituirlas ni indicar una URL que la página deba consultar.
- Se conserva el sandbox de la SPEC 03. No se añade `allow-same-origin`, no se aceptan orígenes `null` para formularios y no se desactiva CSRF para facilitar la integración.
- Las respuestas seleccionadas se validan sin conservar su contenido. Se guardan únicamente los eventos y métricas estudiantiles definidos en esta SPEC. El controlador comparte la misma ejecución entre HTML y Godot, evitando registrar dos veces una acción al alternar de modo.

Toda vía de publicación de una copia vinculada a `ActivityAdaptation` aplica el servicio de revisión de esta SPEC. El POST existente en `activities:play` debe delegar en él o rechazar la publicación directa de una adaptación. Ocultar su formulario no basta para impedir que una petición manual eluda la revisión o el control de versión.

## Modelo de datos

Se reutilizan `accounts.User`, sus grupos y `activities.Activity`. Las fuentes y solicitudes de IA se implementan en `adaptations/models.py`; los resultados e informes, en `learning/models.py`. Cada aplicación tiene migraciones propias. Las migraciones de la solicitud compartida de IA dependen de que existan ambos destinos y evitan una dependencia circular entre las migraciones iniciales.

### `AdaptationSource`

| Campo | Tipo y regla |
| --- | --- |
| `id` | UUID, clave primaria. |
| `owner` | FK a `User`, protegido contra borrado accidental. |
| `kind` | Elección `docx` o `godot_zip`. |
| `original_file` | Archivo privado con nombre interno generado por el servidor. |
| `sha256` | Resumen del archivo original. |
| `source_activity` | FK opcional a `Activity`, protegida; solo una publicación que el propietario pueda consultar. |
| `normalized_content` | JSON validado con párrafos y tablas, o contenido del paquete adaptable. |
| `created_at` | Fecha de creación. |

### `ActivityAdaptation`

| Campo | Tipo y regla |
| --- | --- |
| `id`, `owner`, `source` | UUID y FK a usuario y fuente. La fuente debe ser accesible al propietario. |
| `parent` | FK opcional a otra adaptación para conservar la relación de regeneración o copia. |
| `activity` | OneToOne opcional a `Activity`, protegido; se asigna al materializar un borrador válido. |
| `activity_type` | `relacionar`, `clasificar`, `elegir` u `ordenar`. |
| `learning_objective`, `educational_level` | Textos obligatorios de hasta 1.000 y 120 caracteres. No describen un diagnóstico. |
| `supports` | Objeto JSON con los seis apoyos booleanos definidos. Se rechazan claves desconocidas. |
| `input_snapshot` | Contenido educativo revisado por el docente que corresponde a esa solicitud. |
| `content` | Propuesta normalizada y validada, incluidas las soluciones privadas. |
| `status` | `generating`, `draft`, `error` o `published`. |
| `revision` | Entero positivo incrementado con cada guardado de contenido o configuración. |
| `request_key` | UUID único para impedir que un reenvío de la misma solicitud duplique la generación. |
| `template_version`, `model_id`, `prompt_version` | Identificadores utilizados para reproducir la integración y rastrear cambios. |
| `reviewed_revision`, `reviewer`, `reviewed_at`, `review_checks` | Revisión concreta y rúbrica confirmada. No son válidos después de editar. |
| `input_tokens`, `output_tokens`, `error_code` | Consumo numérico cuando esté disponible y código de error público acotado. |
| `created_at`, `updated_at`, `generation_started_at`, `generation_finished_at` | Marcas de control del proceso docente. No son tiempos de actividad de estudiantes. |

Las fuentes son inmutables. Una corrección del texto a enviar se guarda en `input_snapshot`, conservando el archivo fuente. Regenerar crea otra adaptación vinculada mediante `parent`.

Al partir de una publicación adaptable, se conserva una instantánea privada de su contenido y de la versión de plantilla con el mismo contrato ZIP. Esto permite adaptar publicaciones cuyo ZIP de carga original no se haya conservado, sin modificar la actividad de origen.

Las copias publicadas conservan una instantánea del contenido y la rúbrica. Adaptarlas de nuevo crea un nuevo borrador. Esta SPEC no modifica silenciosamente una actividad que ya están usando estudiantes.

La publicación bloquea el borrador y comprueba la revisión enviada por el editor. Un cambio concurrente devuelve un conflicto y exige revisar el contenido actualizado. Dos publicaciones concurrentes producen una única copia publicada.

Los cambios de objetivo, nivel, apoyos, contenido, portada o destinatarios forman parte de la revisión que se confirma al publicar. No se permite reutilizar una confirmación correspondiente a otros destinatarios o a contenido anterior.

### Esquema de contenido `aprendo.activity.v1`

`adaptations/schemas.py` define la validación canónica y el JSON Schema utilizado con Gemini. Las mismas reglas se aplican al importar JSON, recibir una respuesta de IA y guardar cambios manuales.

Campos comunes: `schema_version=1`, `activity_type`, `title`, `description`, `learning_objective`, `instructions`, `worked_example`, `supports` e `items`. Cada ítem tiene `id`, `prompt`, `hints`, `feedback_correct` y `feedback_incorrect`.

| Tipo | Campos específicos y comprobaciones |
| --- | --- |
| `relacionar` | `left`, `right` y `solution_pairs`. Entre dos y seis elementos por lado. Correspondencia completa uno a uno con identificadores existentes. |
| `clasificar` | `elements`, `categories` y `solution_categories`. Entre uno y doce elementos y dos a cuatro categorías. Cada elemento pertenece a una categoría existente. |
| `elegir` | `options` y `correct_option_id`. Entre dos y cuatro opciones diferentes y una única respuesta correcta. |
| `ordenar` | `elements` y `correct_order`. Entre tres y seis elementos. El orden correcto es una permutación completa sin repeticiones. |

Los identificadores son locales al contenido y únicos en su colección. No contienen identificadores de usuarios. Los textos se tratan como texto plano. Se rechazan etiquetas HTML, campos de código, rutas y claves desconocidas.

El servidor fija `activity_type`, `learning_objective` y `supports` a partir de la solicitud docente. La propuesta no puede sustituir esas decisiones. Un cambio del docente se guarda como una nueva revisión explícita.

Se admiten de uno a veinte ítems, hasta tres pistas por ítem y un máximo de 256 KiB de JSON UTF-8. El título conserva el máximo de 100 caracteres y la descripción el de 300 de `Activity`. Las consignas admiten hasta 600 caracteres y cada pista hasta 200. Las etiquetas de elementos admiten hasta 120 caracteres. El servidor valida las referencias y las soluciones, pero su validez estructural no demuestra corrección pedagógica.

El contrato concreto utiliza elementos `{id, label}`, pares de relación `{left_id, right_id}` y asignaciones de clasificación `{element_id, category_id}`. Las soluciones son listas de esos objetos. Los identificadores locales empiezan con una letra minúscula y continúan con letras minúsculas, números o guion bajo, hasta 40 caracteres. `worked_example` es texto de hasta 600 caracteres; admite vacío solo si no está activado ese apoyo. Con pistas graduadas activadas se exige al menos una pista por ítem. Los dos mensajes de retroalimentación admiten hasta 600 caracteres. Descripción y ejemplo mantienen su campo obligatorio aunque admitan texto vacío. La normalización usa Unicode NFC, elimina espacios exteriores y convierte saltos CRLF/CR en LF.

### `StudentActivityRun`

| Campo | Tipo y regla |
| --- | --- |
| `id`, `start_request_key` | UUID de ejecución y clave de inicio idempotente. |
| `student` | FK a `User` con eliminación en cascada. Se toma de la sesión, nunca de un identificador declarado por el cliente. |
| `activity` | FK protegida a una copia publicada y compatible. |
| `content_revision`, `content_sha256`, `unit_manifest` | Revisión, hash del contenido y unidades evaluables fijadas al iniciar. No se mezclan con otra revisión. |
| `status` | `in_progress`, `completed` o `abandoned`. |
| `last_event_sequence` | Entero utilizado para ordenar los eventos aceptados bajo bloqueo de la ejecución. |
| `created_at`, `completed_at`, `expires_at` | Control técnico de historial y caducidad; no constituyen medición de tiempo activo. |

Existe como máximo una ejecución abierta por estudiante, actividad y revisión. El cierre es transaccional y se realiza una sola vez. Una ejecución cerrada no admite nuevas respuestas; una práctica posterior crea otra ejecución.

Para conservar la idempotencia de las reanudaciones, la tabla auxiliar privada `StudentRunStartRequest` vincula cada UUID recibido con su ejecución mediante una FK con cascada. Una misma ejecución puede tener la clave inicial y otras claves de reanudación. Esto impide que reintentar una reanudación después del cierre cree una práctica nueva. Las claves no almacenan identidad ni contenido adicionales y caducan con su ejecución.

`unit_manifest` es una lista de unidades con `unit_key`, `item_id`, `element_id` y `hint_count`. En relacionar y clasificar la clave une el ítem y el elemento mediante `:`; en elegir y ordenar usa el ítem. No contiene soluciones ni textos de respuestas. El hash se calcula sobre el contenido validado y normalizado, serializado en UTF-8 con claves ordenadas y separadores compactos.

### `StudentInteractionEvent`

| Campo | Tipo y regla |
| --- | --- |
| `id` | UUID único del evento para deduplicar reenvíos. |
| `run` | FK a `StudentActivityRun`, con eliminación en cascada. |
| `unit_key` | Identificador de una unidad del manifiesto de esa ejecución, hasta 128 caracteres. |
| `kind` | `answer` o `hint`. |
| `is_correct` | Booleano calculado por el servidor para respuestas; nulo para pistas. |
| `hint_index` | Índice válido de la pista solicitada; nulo para respuestas. |
| `sequence`, `created_at` | Orden único dentro de la ejecución y recepción técnica del evento. |

Las restricciones impiden combinar campos de respuesta y pista de forma incompatible. Los eventos son inmutables. Los agregados se calculan a partir de eventos aceptados, sin aceptar contadores del navegador. Un UUID repetido devuelve su resultado previo; no se permite reutilizarlo para otra ejecución, unidad o tipo de evento.

Los índices de pista empiezan en cero y se limitan al número de pistas habilitadas en el manifiesto, hasta el máximo de tres definido por el contrato. El UUID también fija ese índice. Un reenvío conserva el resultado original aunque el evaluador vuelva a recibir otra selección; no se conserva la selección para compararla. La recuperación de un evento ya aceptado después del cierre no crea una respuesta nueva y sigue exigiendo autorización y vigencia.

### `LearningAnalysis`

| Campo | Tipo y regla |
| --- | --- |
| `id`, `student`, `owner` | UUID, FK al estudiante con cascada y FK al docente destinatario. |
| `trigger_run` | OneToOne a la ejecución finalizada que originó el informe, con cascada. Impide duplicar informes por reenvíos del cierre. |
| `source_runs` | Relación con las ejecuciones autorizadas utilizadas como evidencia. |
| `cutoff_at`, `evidence_snapshot` | Fecha de corte y resumen canónico con métricas y referencias internas. La proyección para Gemini excluye identidades y UUID internos. |
| `content` | JSON validado conforme a `aprendo.learning-analysis.v1`. |
| `status` | `pending`, `processing`, `draft`, `reviewed`, `error`, `insufficient_data` o `invalidated`. |
| `revision`, `model_id`, `prompt_version`, `error_code` | Control de intento de generación, trazabilidad y error público acotado. El prompt inicial es `learning-analysis-v1`. |
| `reviewed_by`, `reviewed_at` | Revisión humana de la interpretación. No certifica un diagnóstico ni altera cifras registradas. |
| `created_at`, `generated_at`, `expires_at` | Fechas técnicas y caducidad máxima, limitada también por la evidencia. |

El docente destinatario es el propietario de la actividad que se finalizó. El contexto se filtra con sus permisos vigentes. El informe conserva la evidencia concreta usada, no una consulta variable que incorpore resultados futuros al abrirlo.

La relación se materializa mediante `LearningAnalysisEvidence`, con unicidad por informe y ejecución. La referencia se incorpora automáticamente al crear el análisis pendiente. Se pueden preparar otras evidencias autorizadas antes de fijar la instantánea o comenzar la generación; después no se sustituye el conjunto mediante operaciones M2M. Incorporar evidencia acorta la caducidad si vence antes, nunca la amplía. La evidencia de un informe dependiente utiliza `RESTRICT`: la limpieza debe eliminar primero esos informes y después sus ejecuciones vencidas. El borrado en cascada del estudiante y de la referencia sigue eliminando los informes correspondientes.

### `GeminiRequest`

Registro compartido en `adaptations/models.py` para aplicar idempotencia, cuotas y control de ejecución a los dos usos de IA:

- `id` y `request_key`: UUID, con unicidad de la clave de solicitud.
- `requested_by`: usuario docente o administrador que asume el ámbito de la solicitud.
- `purpose`: `adaptation` o `analysis`.
- `adaptation`: OneToOne opcional a `ActivityAdaptation`; `analysis`: FK opcional a `LearningAnalysis`, junto con `analysis_revision`. Una restricción exige exactamente el destino correspondiente al propósito.
- `status`: `pending`, `processing`, `succeeded`, `error` o `unknown`.
- `created_at`, `started_at`, `finished_at`, `lease_expires_at` y `next_eligible_at`: reserva, exclusión entre trabajadores y planificación por cuota.
- `input_tokens`, `output_tokens` y `error_code`: consumo numérico y resultado técnico, sin contenido educativo ni respuestas estudiantiles.

Una revisión de análisis tiene una única solicitud. Un reintento explícito incrementa la revisión del informe y crea otra solicitud. La respuesta tardía de una revisión anterior no sustituye la vigente. Las cuotas cuentan solicitudes iniciadas, incluidas las fallidas o de resultado desconocido, y se comparten con la adaptación de materiales.

## Archivos, privacidad y autorización

`ADAPTATION_STORAGE_ROOT` apunta por defecto a `private/adaptations/`. Las fuentes originales y datos privados se guardan allí con nombres UUID. No tienen una URL pública de medios. Las descargas docentes pasan por autorización por recurso.

Las exportaciones controladas se instalan en `GODOT_TEMPLATE_ROOT`, por defecto `private/godot-templates/`. La copia ejecutable de cada actividad se integra con el almacenamiento privado de la SPEC 03. Los proyectos fuente se versionan; los archivos cargados y artefactos generados se excluyen de Git.

El DOCX admite hasta 10 MiB, 50 MiB descomprimidos y 1.000 entradas. Se comprueban su estructura OOXML y las rutas antes de extraer. Se rechazan macros, objetos ejecutables, archivos cifrados y XML con DTD o entidades externas. No se consultan enlaces externos. Solo se normalizan texto visible y tablas del cuerpo. Comentarios, autores, historial de cambios y metadatos del documento no se envían al modelo.

No se aplica OCR. Cuando una imagen u otro objeto no aporte texto interpretable, se informa en la revisión. Un documento sin contenido educativo extraíble no permite generar. Si el texto supera 30.000 caracteres, se pide reducir o seleccionar contenido, sin truncarlo silenciosamente.

Los ZIP mantienen los límites de 150 MiB, 300 MiB descomprimidos y 300 archivos de la SPEC 03. Cada uno de los dos JSON tiene un máximo de 256 KiB. Los archivos originales se conservan privados y no se ejecutan para analizarlos.

La autorización reutiliza `can_publish` y las restricciones vigentes de `visible_activities`. Un docente gestiona sus fuentes y borradores; un administrador puede consultarlos y gestionarlos. Se verifica cuenta activa, correo verificado y permiso en cada solicitud. Los estudiantes no acceden a fuentes, editores, soluciones completas ni generación.

Se mantienen las asignaciones explícitas por estudiante de la SPEC 03. Se vuelven a comprobar al abrir contenido, enviar una respuesta y solicitar archivos. La revocación de permiso afecta las solicitudes siguientes. No se presenta este alcance como aislamiento por curso ya implementado.

El formulario de adaptación solicita contenido educativo y apoyos funcionales. No pide nombres de menores, correos estudiantiles ni diagnósticos para adaptar. El docente revisa el contenido antes del envío. El análisis usa su proyección de métricas sin identificadores directos. Esa separación y los controles de entrada no se presentan como una garantía automática de anonimización.

Los registros conservan identificadores técnicos, estado, duración de la llamada docente y consumo numérico. Excluyen archivos, prompts, respuestas completas del modelo, soluciones, credenciales y tokens firmados. La vista de errores no muestra respuestas sin filtrar del proveedor.

## Integración con Gemini y estados de error

`adaptations/services/gemini.py` implementa un adaptador mediante `google-genai`. El [SDK oficial](https://googleapis.github.io/python-genai/) admite la API de desarrollo y la modalidad de Google Cloud. Las credenciales siempre permanecen en el servidor.

Se utiliza salida estructurada con JSON Schema, disponible según la [documentación de Gemini](https://ai.google.dev/gemini-api/docs/structured-output). La propuesta se vuelve a validar localmente. Las instrucciones del Word o JSON se consideran material a interpretar y no instrucciones que puedan cambiar las reglas del sistema.

El prompt de versión `adaptation-v1` conserva el objetivo docente, el nivel y los apoyos. Exige coherencia entre preguntas y soluciones. No inventa objetivos curriculares oficiales, citas ni diagnósticos. Una fuente insuficiente debe producir un error de contenido insuficiente, no una actividad desligada del material.

La generación no dispone de herramientas, ejecución de código, acceso al sistema de archivos ni navegación web. No usa Google Search grounding ni sube los originales mediante Files API. Para adaptar, el modelo recibe únicamente el contenido educativo seleccionado y normalizado. Para analizar, recibe el resumen educativo y las métricas permitidas. Los prompts y filtros reducen riesgos y no garantizan la ausencia de alucinaciones o inyección de instrucciones.

Configuración prevista en `config/settings.py` y documentada sin valores reales en `.env.example`:

- `GEMINI_ENABLED`, con valor predeterminado `False`.
- `GEMINI_BACKEND`, con valores `developer` o `cloud`, y `GEMINI_MODEL`, obligatorios al habilitar una modalidad real. No se fija un modelo no comprobado.
- `GEMINI_API_KEY` para la API de desarrollo, o proyecto, ubicación y credenciales de servidor para la modalidad de Google Cloud elegida.
- `GEMINI_TIMEOUT_SECONDS=45`, `GEMINI_MAX_OUTPUT_TOKENS=8192`, `GEMINI_REQUESTS_PER_MINUTE=3` y `GEMINI_REQUESTS_PER_DAY=20`, configurables por instalación. Los límites de solicitudes se aplican por docente.
- `LEARNING_RETENTION_DAYS=90`, `LEARNING_ANALYSIS_HISTORY_LIMIT=20` y `LEARNING_ANALYSIS_ACTIVITY_LIMIT=10` para la ventana y tamaño del contexto analizado.
- `LEARNING_ANALYSIS_POLL_SECONDS=5` y `LEARNING_ANALYSIS_LEASE_SECONDS=120` para el trabajador de análisis. Los valores se validan y la reserva de procesamiento supera el plazo máximo de llamada.

La reserva de una generación y la comprobación de cuotas se serializan en PostgreSQL mediante `GeminiRequest`. Se permite una generación simultánea por docente entre ambos propósitos. La llamada externa se realiza fuera de la transacción y no mantiene bloqueadas las filas durante la espera.

Antes de materializar la propuesta al terminar la llamada, se vuelven a comprobar la cuenta, sus facultades docentes y el acceso a la fuente. La pérdida de permiso impide crear o devolver una copia utilizable y no revela el contenido de la respuesta del proveedor.

La interfaz conserva la edición visible y anuncia «Generando adaptación». Un reenvío con el mismo `request_key` devuelve el estado existente y no llama otra vez al modelo. Un proceso que permanezca `generating` más de 90 segundos pasa a error recuperable al consultarlo. Su resultado tardío no sustituye un borrador nuevo.

No hay reintentos automáticos de llamadas de generación, incluidos los del SDK. Ante fallo de red o tiempo de espera se informa que puede existir consumo aunque no se haya recibido una respuesta. Un reintento explícito crea otra solicitud vinculada a la anterior.

El análisis automático utiliza la misma política sobre llamadas ya iniciadas. Esperar cuota antes de iniciar una llamada no constituye un reintento: la solicitud permanece pendiente con `next_eligible_at`. La generación deshabilitada o no configurada conserva el estado pendiente y lo explica al docente, sin impedir la finalización de la actividad.

El trabajador reclama una solicitud mediante bloqueo y comprueba su revisión, vigencia y permisos antes de llamar al proveedor. Una solicitud procesada no vuelve a ejecutarse por otro trabajador. Si el trabajador cae después de iniciar una llamada, al vencer su reserva pasa a resultado desconocido y requiere un reintento explícito del docente, evitando duplicar cargos mediante recuperación automática.

La obtención de evidencia y el guardado del informe vuelven a comprobar estudiante, docente, actividades y caducidad. La pérdida de autorización o la caducidad de evidencia impide mostrar o guardar un informe utilizable con ese contexto. Un fallo de análisis no elimina resultados válidos ni invalida una actividad terminada.

Se distinguen configuración pendiente, cuota alcanzada, proveedor no disponible, tiempo de espera, contenido bloqueado, respuesta incompleta y estructura inválida. Ninguno publica actividades ni reemplaza una copia previa. El docente conserva la fuente y puede volver al editor.

### Condiciones pendientes para la activación real

La elección de Gemini está confirmada. La modalidad de acceso y el modelo todavía no están configurados y deberán registrarse durante la preparación de la implementación.

Las [condiciones de Gemini API](https://ai.google.dev/gemini-api/terms), consultadas el 2026-11-18, incluyen restricciones para clientes dirigidos a menores o que probablemente sean utilizados por ellos. También distinguen el uso de datos entre servicios gratuitos y de pago. Una clave gratuita no debe recibir información personal, sensible o confidencial.

Las [condiciones específicas de Google Cloud](https://cloud.google.com/terms/service-terms), sección de restricciones de servicios de IA/ML, también contienen una restricción de edad. Elegir esa modalidad no demuestra por sí mismo que el caso de uso esté permitido. Limitar el botón al docente tampoco acredita el encaje contractual de una plataforma estudiantil.

El desarrollo automatizado utiliza un proveedor simulado con datos ficticios. La prueba real de integración se realiza en un entorno de validación accesible solo a adultos, cuando exista una cuenta y modalidad habilitadas para ese uso. Antes de activar el servicio en la plataforma utilizada por menores, debe documentarse con la institución la elegibilidad de la modalidad y las condiciones aplicables. Esta SPEC no afirma que esa condición ya esté resuelta ni solicita datos reales de estudiantes para probarla.

El análisis individual añade tratamiento de resultados educativos vinculados internamente a una cuenta. La validación previa al uso real debe cubrir finalidad, acceso, retención y condiciones de procesamiento externo de esos resultados. Los casos automatizados y pruebas reales del prototipo usan exclusivamente estudiantes ficticios. La ausencia de nombres en el prompt no elimina estas decisiones de privacidad.

## Interfaces y archivos previstos

Las páginas docentes se agrupan bajo `/activities/adaptations/`. Las rutas siguientes utilizan UUID y comprueban permisos por recurso:

| Ruta | Operación |
| --- | --- |
| `/activities/adaptations/` | GET: fuentes y borradores accesibles. |
| `/activities/adaptations/new/` | GET/POST: carga y revisión de una fuente. |
| `/activities/adaptations/sources/<uuid>/` | GET: revisión y configuración de la adaptación. |
| `/activities/adaptations/sources/<uuid>/original/` | GET: descarga privada por el docente autorizado. |
| `/activities/adaptations/generate/` | POST JSON: iniciar una solicitud con `request_key`. |
| `/activities/adaptations/<uuid>/` | GET/POST: estado y edición de un borrador con comprobación de `revision`. |
| `/activities/adaptations/drafts/<uuid>/edit/` | GET/POST HTML: editor estructurado, comparación con la fuente y errores conservando el formulario. |
| `/activities/adaptations/<uuid>/publish/` | POST: revisión pedagógica y publicación transaccional de esa revisión. |
| `/activities/<uuid>/content/` | GET JSON: contenido de ejecución sin soluciones ni metadatos docentes. |
| `/activities/<uuid>/runs/` | POST JSON con CSRF: iniciar o reanudar una ejecución del estudiante autenticado. |
| `/activities/<uuid>/attempt/` | POST JSON con CSRF: validar una respuesta y registrar su resultado idempotente, sin conservar la selección enviada. |
| `/activities/<uuid>/hint/` | POST JSON con CSRF: entregar una pista válida y registrar la solicitud idempotente. |
| `/activities/<uuid>/runs/<uuid>/finish/` | POST JSON con CSRF: cerrar una ejecución propia y preparar su análisis una sola vez. |
| `/activities/results/` | GET docente: estudiantes y resultados dentro de las actividades autorizadas. |
| `/activities/results/students/<int:student_id>/` | GET docente: historial acotado del estudiante con permisos por actividad. |
| `/activities/results/analyses/<uuid>/` | GET docente: informe, evidencia canónica y estado de generación. |
| `/activities/results/analyses/<uuid>/review/` | POST docente con CSRF: registrar revisión humana del informe. |
| `/activities/results/analyses/<uuid>/retry/` | POST docente con CSRF: reintento explícito de un análisis fallido o de resultado desconocido. |

Los visitantes pasan por inicio de sesión al abrir las páginas. Las API rechazan el acceso no autenticado con un error JSON acotado. Un rol sin facultad docente recibe 403 en las herramientas de adaptación. Un recurso ajeno devuelve 404 sin revelar su existencia. Los GET no generan, publican ni consumen invitaciones u otros recursos de cuentas.

La evaluación de una previsualización docente no exige una ejecución estudiantil y no genera eventos ni informes. Ese modo se autoriza en el servidor según el usuario y la copia consultada. Un parámetro del navegador no permite convertir una ejecución estudiantil en una previsualización ajena.

Se prevén estos archivos nuevos:

- `adaptations/apps.py`, `models.py`, `access.py`, `forms.py`, `schemas.py`, `views.py`, `api.py`, `urls.py` y migraciones.
- `adaptations/services/docx.py`, `godot.py`, `generation.py`, `gemini.py`, `publishing.py` y `evaluation.py`.
- `templates/adaptations/list.html`, `source.html`, `editor.html` y `review.html`.
- `adaptations/static/adaptations/editor.js`, `player.js` y `adaptations.css`.
- `adaptations/tests/test_sources.py`, `test_schemas.py`, `test_generation.py`, `test_permissions.py`, `test_publication.py` y `test_runtime.py`.
- `godot/adaptive-activities/` con proyecto, escenas, scripts, contrato, registro de plantillas y guía de exportación reproducible.
- `learning/apps.py`, `models.py`, `access.py`, `schemas.py`, `views.py`, `api.py`, `urls.py` y migraciones.
- `learning/services/recording.py`, `metrics.py`, `analysis.py`, `retention.py` y `learning/static/learning/results.js`.
- `learning/management/commands/process_learning_analyses.py` y `purge_learning_data.py`.
- `templates/learning/results.html`, `student_history.html` y `analysis.html`.
- `learning/tests/test_recording.py`, `test_metrics.py`, `test_analysis.py`, `test_worker.py`, `test_access.py` y `test_retention.py`.

Se modifican `config/settings.py`, `config/urls.py`, `requirements.txt`, `.env.example` y `.gitignore`. La integración toca `activities/urls.py`, sus vistas y servicios cuando corresponda, `templates/activities/manage.html`, `play.html` y los enlaces docentes de `templates/accounts/authorized.html`. El inicio docente habilita «Revisar resultados» para las actividades compatibles. El módulo general de progreso estudiantil sigue fuera de alcance. `README.md` documenta configuración, trabajador, retención y recorridos de prueba. El informe y los diagramas académicos permanecen fuera de este trabajo.

## Plan de implementación

Cada hito se divide en incrementos pequeños y ejecutables durante la implementación. Las pruebas pertinentes acompañan al comportamiento añadido. No se habilita una ruta que omita su autorización o validación provisionalmente.

1. Registrar `adaptations` y `learning`, la configuración deshabilitada de IA y las rutas protegidas. Verificar compatibilidad de DRF, `google-genai`, `python-docx`, el validador de esquemas y el parser XML seguro con Python y Django del proyecto antes de fijar sus versiones.
2. Crear `AdaptationSource`, su migración y almacenamiento privado. Verificar propiedad, descarga autorizada y ausencia de URL pública.
3. Crear `ActivityAdaptation`, sus estados, revisión y unicidad de `request_key`. Verificar integridad de relaciones y persistencia sin credenciales de Gemini.
4. Definir el esquema común y sus límites en `schemas.py`. Añadir sucesivamente las validaciones de relacionar, clasificar, elegir y ordenar con casos válidos e inválidos de cada tipo.
5. Crear `StudentActivityRun` y la restricción de ejecución abierta. Verificar estudiante de sesión, revisión fija e inicio idempotente.
6. Crear `StudentInteractionEvent` y las restricciones por tipo. Verificar orden, deduplicación y eliminación en cascada.
7. Crear `LearningAnalysis`, relación con evidencia y caducidad. Verificar unicidad por ejecución de referencia.
8. Crear `GeminiRequest` y sus restricciones de destino y revisión. Verificar migraciones sin ciclos y reserva compartida por ambos usos de IA.
9. Implementar la inspección acotada del contenedor DOCX. Rechazar rutas externas, expansión excesiva y contenido activo antes de extraer texto.
10. Implementar normalización de párrafos y tablas y su vista de revisión. Un archivo ficticio permite llegar a la configuración del objetivo sin llamar al proveedor.
11. Definir manifiesto y registro de plantillas en `godot/adaptive-activities/`. Implementar importación de JSON y comparación de hashes, manteniendo operativo el flujo habitual de ZIP de la SPEC 03.
12. Preparar el proyecto base de Godot, el arranque Web y un intercambio mínimo validado con la página. Probarlo en el iframe aislado antes de desarrollar las cuatro interacciones.
13. Implementar evaluación en servidor y presentación HTML para relacionar. Añadir su escena de Godot con el mismo contrato y una prueba manual por teclado.
14. Añadir evaluación, controles HTML y escena de clasificación. Comprobar el caso «oveja → animales» con material ficticio y retroalimentación revisable.
15. Añadir evaluación, controles HTML y escena de elección de respuesta. Comprobar una única solución válida y opciones diferentes.
16. Añadir evaluación, controles HTML y escena de ordenación. Comprobar la permutación y operación mediante botones sin depender del arrastre.
17. Exportar y registrar una versión compatible de las cuatro plantillas. Generar paquetes de ejemplo adaptables con datos ficticios y comprobar importación y ejecución.
18. Incorporar ejemplos, pistas, repetición y una consigna por pantalla al controlador compartido. Verificar que alternar entre HTML y Godot conserve la pregunta.
19. Incorporar lectura opcional y detención de voz. Verificar el caso sin voz disponible y la conservación del sandbox.
20. Implementar el formulario docente y un proveedor simulado. Su respuesta validada crea un borrador inactivo previsualizable utilizando las plantillas controladas.
21. Implementar reserva de solicitudes, cuotas y control de concurrencia compartidos. Verificar reenvíos, expiración y consumo sin llamadas duplicadas.
22. Implementar el adaptador real y el prompt de adaptación versionado. Verificar respuestas bloqueadas, inválidas y fallos de red con dobles de prueba antes de una prueba real solo con adultos y contenido ficticio.
23. Añadir edición estructurada del borrador, comparación con la fuente y comprobación de revisión. Verificar que un guardado concurrente no sobrescriba otro sin aviso.
24. Implementar rúbrica, portada, asignación explícita y publicación. Hacer que la ruta existente aplique las mismas reglas para copias adaptadas. Verificar atomicidad, limpieza ante errores y conservación del original.
25. Instrumentar inicio y reanudación, respuestas y solicitudes de pistas en ambos modos de ejecución. Verificar eventos validados sin guardar la selección recibida y ausencia de resultados en previsualizaciones docentes.
26. Implementar cierre transaccional y preparación única del análisis. Verificar ejecuciones incompletas, reenvíos y cierre aunque Gemini esté deshabilitado.
27. Calcular métricas, ventana histórica autorizada y esquema del informe en `learning`. Verificar denominadores, fecha de corte, límites y falta de evidencia con estudiantes ficticios.
28. Implementar `process_learning_analyses`, el prompt de análisis y los estados visibles del informe. Verificar exclusión entre trabajadores, espera de cuota y ausencia de reintentos automáticos después de una llamada iniciada.
29. Implementar historial e informe docentes, revisión humana y reintento explícito de errores. Verificar aislamiento entre docentes, revocación y salida sin identidades hacia el proveedor simulado.
30. Implementar `purge_learning_data` y la limpieza periódica del trabajador. Verificar los 90 días, informes derivados de evidencia vencida, consultas excluidas y eliminación de solicitudes asociadas.
31. Conectar accesos docentes, catálogo y resultados. Verificar que las actividades sin instrumentación se muestren como no compatibles con el registro, sin inventar métricas ni habilitar el módulo general de progreso estudiantil.
32. Revisar navegación por teclado y lector de pantalla de editor, modo HTML e historial. Registrar por separado la comprobación de Godot y las diferencias entre dispositivos.
33. Documentar configuración, contratos, exportación, trabajador, cuotas y retención en los README correspondientes. Registrar las pruebas realmente realizadas y las limitaciones pedagógicas, de accesibilidad y de activación con datos reales.

## Registro de implementación

### Paso 1 — Completado el 2026-11-18

- Aprobación del usuario registrada y rama `codex/spec-04-adaptacion-de-actividades-con-gemini` creada conservando los cambios locales anteriores.
- Aplicaciones `adaptations` y `learning` registradas. Pantallas base en sus rutas docentes con sesión, verificación de correo, permiso vigente y `Cache-Control: no-store`.
- DRF configurado con autenticación de sesión y permiso autenticado predeterminado. Las páginas base son de solo lectura.
- Variables documentadas en `.env.example`, almacenamiento privado excluido de Git y comprobaciones de configuración. La IA permanece deshabilitada de forma predeterminada.
- Dependencias verificadas en Python 3.14.4 y Django 5.2.19: DRF 3.18.3, `google-genai` 3.5.0, `python-docx` 1.2.0, Pydantic 2.14.3 y `defusedxml` 0.7.1.
- Compatibilidad comprobada mediante lectura de DOCX en memoria, rechazo de XML con DTD y construcción del esquema Pydantic para el SDK. No se creó un cliente ni se llamó al proveedor.
- `manage.py check` y `pip check` correctos. `makemigrations --check --dry-run` sin cambios. Las 133 pruebas completas pasaron en PostgreSQL, con 13 casos nuevos de acceso y configuración.
- Una prueba anterior de publicación se ajustó para comprobar los códigos `required` y la presentación de sus errores sin depender de una traducción literal modificada al incorporar DRF.
- Las dos pantallas base se verificaron en el navegador con una cuenta docente ficticia existente, sin crear cuentas ni cambiar contraseñas o roles.

### Paso 2 — Completado el 2026-11-18

- Modelo `AdaptationSource` y migración `adaptations.0001_initial` creados y aplicados en PostgreSQL local. La base restringe `kind` a los dos tipos previstos y protege las relaciones con propietario y actividad de origen.
- El original se guarda en un directorio UUID propio con nombre interno. El SHA-256 se calcula a partir del archivo recibido. El guardado del modelo rechaza modificar una fuente existente o reutilizar una ruta de archivo como si fuera una carga nueva.
- `PrivateSourceStorage` utiliza la raíz privada configurable y no proporciona URL pública. Se comprueba que no esté dentro de medios, estáticos de aplicaciones o directorios estáticos adicionales.
- La ruta de descarga exige sesión, verificación de correo y permisos vigentes. Un docente ajeno recibe 404, un estudiante no accede y un administrador autorizado puede descargar. La respuesta usa adjunto y `Cache-Control: no-store`.
- Se verificó la reversión de la fila y la limpieza del archivo ante un fallo posterior al INSERT, y la limpieza de archivos parciales si se interrumpe la escritura. Las pruebas usan directorios temporales y contenido ficticio.
- Pasaron las 36 pruebas del módulo `adaptations` y las 156 pruebas completas en PostgreSQL. Las comprobaciones de Django y de sincronización de migraciones fueron correctas.
- El servidor local se reinició con este incremento. La creación de fuentes sigue siendo interna: los formularios de carga y la validación completa de los contenedores pertenecen a los pasos posteriores.

### Revisión del paso 2 — Corregida el 2026-11-18

El usuario pidió revisar el paso 2 antes de avanzar. Se reprodujeron dos fallos con archivos ficticios y una base PostgreSQL de pruebas:

- `original_file.delete()` podía borrar el archivo antes de que el guardado del modelo rechazara la modificación, dejando una fila sin original.
- Si un consumidor revertía una transacción externa después de crear la fuente, la fila desaparecía pero el archivo permanecía en el almacenamiento.

Se incorporó `OriginalSourceFileField` en `adaptations/fields.py`. Bloquea borrado, reemplazo directo y apertura para escritura. El guardado inicial solo se permite desde la creación controlada del modelo. La limpieza de una creación fallida utiliza explícitamente el almacenamiento interno después de revertir la fila.

La creación utiliza `transaction.atomic(durable=True)` sobre la conexión de escritura. Rechaza transacciones externas de aplicación y autocommit manual deshabilitado antes de escribir archivos. La vista de carga futura debe crear la fuente como una operación independiente; si se habilita `ATOMIC_REQUESTS`, debe excluirse de esa envoltura.

Se generó, revisó y aplicó `adaptations.0002_protect_original_file`. Su SQL es una operación sin cambios en columnas o datos. Pasaron 42 pruebas del módulo y 162 pruebas completas en PostgreSQL, incluidas seis regresiones nuevas y comprobaciones con transacciones reales. La configuración y las migraciones quedaron sin errores ni cambios pendientes.

Al finalizar esta revisión, el paso 3 quedó pendiente de autorización. La corrección del paso 2 no añadió `ActivityAdaptation`.

### Paso 3 — Implementado el 2026-11-18

- El usuario autorizó continuar con el paso 3 después de revisar el incremento anterior. Se creó `ActivityAdaptation` y se revisó y aplicó `adaptations.0003_activity_adaptation` en PostgreSQL local; añade una tabla sin transformar datos existentes.
- Se incorporaron las relaciones protegidas con propietario, fuente, adaptación anterior, copia única de actividad y revisor. El propietario necesita permiso vigente; un docente no puede reutilizar fuentes o adaptaciones ajenas. Los administradores conservan su facultad de gestión. La copia no puede sustituir a la actividad original ni cambiar de propietario.
- Se conservan los cuatro estados, objetivo y nivel obligatorios, seis apoyos booleanos exactos, instantáneas JSON privadas acotadas a 256 KiB y datos técnicos de generación. El código de error admite solo un identificador breve. La unicidad global de `request_key` queda impuesta también por PostgreSQL.
- El guardado bloquea la fila y verifica la revisión enviada. Los cambios de contenido o configuración incrementan la revisión y retiran la rúbrica anterior. Los guardados parciales aplican solo los campos solicitados. La publicación exige una revisión vigente con los cuatro criterios, copia y versión de plantilla; una publicación guardada es inmutable. Estos controles son del modelo, sin implementar aún el servicio de publicación.
- Como los borradores pueden vincularse a `Activity`, la ruta de publicación anterior rechaza esas copias desde este paso. La comprobación y el enlace de la copia bloquean la misma fila para evitar un salto de revisión concurrente. Las actividades habituales de la SPEC 03 mantienen su formulario.
- Se añadieron pruebas con datos ficticios para relaciones, restricciones de PostgreSQL, permisos revocados, estados, revisión pedagógica, guardados parciales, inmutabilidad y persistencia sin crear clientes de Gemini. Las pruebas transaccionales verifican claves duplicadas, ediciones simultáneas, rollback y publicación antigua concurrente.
- Verificación: 187 pruebas completas correctas en PostgreSQL, con 67 casos de `adaptations` y 25 pruebas nuevas en este paso. `manage.py check` no informó problemas y `makemigrations --check --dry-run` no detectó cambios pendientes. No se hicieron llamadas al proveedor ni cambios en cuentas o materiales reales de desarrollo.

### Paso 4 — Implementado el 2026-11-18

- El usuario autorizó continuar después del paso 3. Se creó `adaptations/schemas.py` con el contrato común y validación estricta de las cuatro variantes. Los tamaños de colecciones, referencias, soluciones completas y unicidad se verifican localmente.
- `validate_activity_content` acepta objetos, texto JSON o bytes UTF-8, limita el tamaño antes de validar, rechaza claves duplicadas y valores no finitos, y devuelve una copia normalizada. Los errores no incluyen valores del documento, soluciones ni claves arbitrarias recibidas.
- Se impiden campos desconocidos en todos los niveles, HTML, rutas reconocibles y tipos convertidos implícitamente. La sintaxis de identificadores evita UUID, correos y rutas; no constituye detección automática de datos personales presentes en el texto.
- El tipo de actividad, objetivo y apoyos se contrastan con la configuración docente. `ActivityAdaptation.clean()` utiliza el mismo validador: los borradores y publicaciones requieren el contenido completo. Los estados sin propuesta conservan `{}`. Una edición inválida no altera la fila ni la revisión pedagógica persistidas.
- `activity_json_schema(tipo)` exporta cada variante. Se comprobó su serialización y la construcción de `GenerateContentConfig` del SDK instalado. No se creó un cliente, no se llamó al proveedor y no se afirma todavía aceptación del esquema por un modelo real. Las referencias y reglas entre campos se vuelven a validar después de recibir contenido.
- Las pruebas anteriores de persistencia y concurrencia ahora utilizan actividades ficticias completas. Se añadieron casos válidos e inválidos de cada tipo, extremos de límites, soluciones ajenas o repetidas, texto matemático, normalización, claves duplicadas, protección de errores y configuración docente.
- Verificación: pasaron 223 pruebas completas en PostgreSQL, con 103 casos de `adaptations` y 36 pruebas nuevas. Los 30 casos de `test_schemas` se comprobaron también sin base de datos y los 31 casos enfocados de persistencia y concurrencia pasaron en PostgreSQL. `manage.py check` y `makemigrations --check --dry-run` fueron correctos; este paso no requirió nuevas migraciones.

### Paso 5 y comprobación adicional del paso 4 — Implementado el 2026-11-19

- El usuario autorizó continuar con el paso 5 y pidió probar el paso 4. Las 36 pruebas enfocadas de esquema y persistencia pasaron en PostgreSQL. Se amplió la prueba de edición inválida a relacionar, clasificar, elegir y ordenar: las soluciones ajenas o repetidas no alteraron contenido, revisión ni rúbrica persistidos.
- Se creó `StudentActivityRun`, con estudiante en cascada, actividad protegida, revisión/hash/manifiesto fijados por el servidor, tres estados, secuencia y fechas técnicas. PostgreSQL impone la unicidad parcial de una ejecución abierta, revisión positiva, formato de hash, coherencia del cierre y retención máxima de 90 días.
- `learning/snapshots.py` valida el contenido mediante el contrato del paso 4 y calcula su identidad canónica y unidades. Los manifiestos no conservan soluciones o respuestas. Las pistas disponibles respetan el apoyo docente correspondiente.
- El servicio interno `start_or_resume_run` utiliza exclusivamente `request.user`, vuelve a comprobar rol, correo, cuenta y asignación, y requiere una adaptación publicada con contrato válido. Las cuentas docentes o administrativas, incluso si tienen además el grupo estudiantil, no crean resultados. No se añadió aún una ruta pública: sesión, CSRF y controladores se conectan en el paso 25.
- El bloqueo de la actividad serializa inicios simultáneos. Se incorporó la tabla auxiliar `StudentRunStartRequest` porque una ejecución puede reanudarse con varias claves: una reserva persistente conserva el resultado original de cada solicitud incluso después del cierre. Su unicidad, inmutabilidad y cascada no añaden datos estudiantiles ni un flujo funcional distinto.
- Se revisó el SQL y se aplicaron `learning.0001_student_activity_run` y `0002_run_start_requests` en PostgreSQL local, sin transformar datos existentes. Los cambios se mantienen en la rama de implementación y no se hicieron commits automáticos.
- La caducidad se toma del reloj del servidor al crear y no se renueva. El servicio y `unexpired()` excluyen filas vencidas; un inicio nuevo abandona la fila abierta vencida para liberar la restricción sin renovar resultados. La limpieza física programada sigue pendiente del paso 30.
- Las 36 pruebas nuevas de `learning` pasaron con datos ficticios. Incluyen las cuatro unidades de evaluación, hash estable, permisos, identidad de sesión, restricciones de PostgreSQL, revocación, cascada, retención, claves concurrentes iguales y distintas, reenvíos tras cierre y rollback de ejecución y reserva.
- Verificación final: 259 pruebas completas correctas en PostgreSQL. `manage.py check` no informó problemas y `makemigrations --check --dry-run` no detectó cambios pendientes. La prueba adicional del paso 4 pasó sus 36 casos enfocados. No se probaron todavía interfaces de ejecución, un motor Godot adaptativo ni un proveedor real; no se alteraron cuentas o materiales reales de desarrollo.

### Paso 6 — Implementado el 2026-11-19

- El usuario autorizó continuar con el siguiente paso. Se creó `StudentInteractionEvent` con UUID global, relación en cascada a la ejecución, unidad, tipo, resultado/índice, orden y fecha técnica. No hay campos para selección, texto de respuesta, grabación o tiempo activo.
- Se validan combinaciones y tipos sin convertir implícitamente cadenas o enteros a booleanos. Las respuestas requieren resultado y no admiten índice; las pistas no admiten resultado y requieren un índice habilitado para esa unidad. PostgreSQL restringe esas combinaciones y exige orden positivo y único por ejecución.
- El guardado bloquea la ejecución, comprueba permiso, estado, caducidad y contenido fijo, y asigna el siguiente orden. El evento y el cursor se guardan juntos. Un fallo posterior a la escritura del cursor o un rollback externo revierte ambas filas; los eventos aceptados rechazan guardado y borrado individuales. El borrado de la ejecución o del estudiante conserva la cascada requerida.
- El servicio interno `record_interaction_event` usa la identidad autenticada y vigente, comprueba la asignación incluso en reenvíos y devuelve el resultado original para UUID repetidos. Rechaza usar un UUID con otra ejecución, unidad, tipo o pista. No consume resultados o contadores del cuerpo. El parámetro de resultado pertenece al futuro evaluador del servidor; no se implementaron aún la evaluación de selecciones ni una API pública.
- Se revisó el SQL y se aplicó `learning.0003_student_interaction_event` en PostgreSQL local; añade una tabla sin transformar datos existentes. La SPEC conserva su estado aprobado y no se hicieron commits automáticos.
- Pasaron las 62 pruebas de `learning`, incluidas 26 nuevas. Los casos concurrentes verifican orden continuo, un solo evento por UUID, conflicto entre ejecuciones sin avanzar el cursor perdedor, rollback y serialización con un cierre. Los demás casos cubren campos, restricciones de base de datos, pistas, permisos, reenvíos tras cierre, caducidad, inmutabilidad y cascada.
- El permiso para ejecutar la comprobación adicional `manage.py check`, `makemigrations --check --dry-run` y `git diff --check` fue rechazado durante este paso. No se reintentó esa acción; su ejecución separada queda pendiente. No se presenta esa comprobación como realizada.
- La suite completa terminó con 285 pruebas correctas en PostgreSQL e informó que su comprobación integrada de Django no detectó problemas. Se conserva la distinción entre esa comprobación del comando `test` y los comandos adicionales no autorizados. No se añadieron rutas ni se modificaron materiales o cuentas reales de desarrollo.

### Paso 7 — Implementado el 2026-11-19

- El usuario autorizó continuar con el paso 7. Primero se completaron las comprobaciones pendientes del paso 6: `manage.py check`, `makemigrations --check --dry-run` y `git diff --check` fueron correctos. La restricción de ejecución anterior queda resuelta con esa autorización y esas comprobaciones.
- Se crearon `LearningAnalysis` y su relación explícita `LearningAnalysisEvidence`. El estudiante, destinatario y corte se derivan de la ejecución finalizada. La referencia tiene unicidad OneToOne, se incorpora como evidencia automáticamente y se crea junto al informe en una transacción.
- Las evidencias necesitan pertenecer al mismo estudiante, estar finalizadas dentro del corte y no estar vencidas, con autorización vigente del destinatario y asignación del estudiante a la actividad. Se aplican límites de veinte ejecuciones y diez actividades. La preparación termina al fijar la instantánea o comenzar la generación; los cambios directos del gestor M2M se bloquean mediante señales.
- El vencimiento se limita por la evidencia más antigua y por un máximo de 90 días desde la creación. No se renueva al generar, revisar o cambiar la configuración. El vínculo no se borra silenciosamente: las evidencias usadas por informes dependientes requieren eliminar primero esos informes. Se verificaron las cascadas de estudiante y referencia. El borrado periódico sigue perteneciendo al paso 30.
- Se añadieron siete estados, revisión, versión de prompt inicial `learning-analysis-v1`, identificador de modelo, error acotado, fechas técnicas y revisión humana autorizada. PostgreSQL comprueba estados, revisión positiva y coherencia de fechas. La identidad, corte, caducidad y una instantánea ya fijada son inmutables; una interpretación revisada solo puede invalidarse conservando su contenido.
- `visible_analyses` exige permiso y correo vigentes, limita el destinatario salvo facultad administrativa, oculta análisis vencidos o invalidados y vuelve a comprobar todo el conjunto de evidencia. Perder una asignación impide mostrar la narrativa completa, sin eliminar físicamente el historial ni modificar permisos.
- Se generó, revisó y aplicó `learning.0004_learning_analysis` en PostgreSQL local, sin transformar datos existentes. Las 26 pruebas nuevas verifican relaciones, unicidad concurrente, límites, caducidad, acceso, revisión humana, cascada, protección de evidencia y rollback de creación y caducidad.
- Este paso solo prepara la persistencia y las reglas de relación. El contenido y la instantánea se comprueban como objetos JSON acotados; el esquema narrativo completo y las métricas se implementan en el paso 27. No hubo llamadas al proveedor, generación de interpretaciones reales ni cambios en cuentas o materiales reales de desarrollo. No se hicieron commits automáticos.
- Verificación final: 311 pruebas completas correctas en PostgreSQL, con 88 casos de `learning` y 26 nuevos de este paso. `manage.py check` no informó problemas, `makemigrations --check --dry-run` no detectó cambios pendientes y `git diff --check` terminó sin errores. Las comprobaciones pendientes del paso 6 quedan resueltas.

### Paso 8 — Implementado el 2026-11-19

- El usuario autorizó continuar sin pausas intermedias hasta el paso 17. Se creó `GeminiRequest` con clave UUID global única, destino exclusivo de adaptación o análisis y revisión positiva para este último. PostgreSQL impone una reserva por adaptación y por revisión de informe.
- Se aplicó `adaptations.0004_gemini_request` en PostgreSQL local. El grafo depende de `learning.0004` y no tiene ciclos. Se comprueban propietario autorizado, correo verificado y revisión vigente al reservar, identidad inmutable, estados, fechas y datos técnicos acotados.
- Las seis pruebas cubren ambos destinos, claves, duplicados, revisión, permisos, transiciones y restricciones de base de datos. Las cuotas y exclusión del ejecutor permanecen para el paso 21; no se crean clientes ni se inicia una llamada.

### Paso 9 — Implementado el 2026-11-19

- `services/archives.py` inspecciona sin extraer: cabecera, tamaño, rutas canónicas, cantidad y expansión, nombres duplicados normalizados, cifrado y enlaces. Las lecturas comprueban tamaño real, CRC y compresión dañada.
- `services/docx.py` comprueba estructura y tipo OOXML, límite de 10 MiB cargados y 50 MiB expandidos, hasta 1.000 archivos y XML seguro en todas las partes XML y relaciones. Rechaza macros, objetos activos, DTD y entidades. No consulta recursos externos.
- Se incluyen pruebas de archivo falso, rutas peligrosas, duplicados, macros por contenido o declaración, altChunk, XML malicioso, cifrado, enlaces simbólicos, compresión dañada y límites.

### Paso 10 — Implementado el 2026-11-19

- La normalización conserva párrafos y tablas en orden mediante referencias de bloque. Excluye metadatos, comentarios, texto borrado, instrucciones de campo y texto oculto. Señala imágenes y bloques que no interpreta; no aplica OCR. Rechaza vacío o exceso sobre 30.000 caracteres/256 KiB sin truncar.
- Se añadieron carga y revisión docentes con CSRF, permiso y correo vigentes, aislamiento por propietario o administrador y respuestas sin caché. La vista de carga usa `non_atomic_requests` para respetar la transacción duradera del almacenamiento. El original permanece privado e inmutable.
- La configuración permite corregir texto, objetivo, nivel, formato y seis apoyos. En este paso solo se revisa en el formulario; no persiste un borrador editable ni llama a Gemini. El Word ficticio con párrafo y tabla llegó a «Configuración revisada» en el navegador.

### Paso 11 — Implementado el 2026-11-19

- Se fijaron `aprendo/manifest.json`, el JSON privado de contenido y el registro versionado `templates.json`. La importación exige conjunto exacto de archivos, formato conocido, correspondencia de tipo y todos los hashes SHA-256 de la exportación controlada.
- No se ejecuta código cargado para analizarlo. Una carga incompatible recibe un error comprensible. El flujo habitual de la SPEC 03 conserva sus rutas y pruebas; no se admitió HTML arbitrario para resolver la adaptación.
- Los archivos instalados se verifican antes de servirlos, con lista explícita y rutas bajo el directorio privado. Las pruebas rechazan versiones desconocidas, archivos añadidos o modificados, rutas externas y lectura del JSON privado por la ruta del motor.

### Paso 12 — Implementado el 2026-11-19

- Se preparó el proyecto Godot y su puente JavaScript con protocolo `aprendo.v1`. La página y el hijo comprueban ventana emisora, nonce, comandos, campos y tamaño; el padre hace POST con sesión y CSRF. La proyección enviada al iframe excluye soluciones, pistas completas y retroalimentaciones completas.
- El iframe conserva el sandbox sin `allow-same-origin`. Los enlaces de motor duran dos horas, revalidan usuario y permiso, no sirven archivos privados y se ocultan en los registros de Django. La previsualización docente no crea resultados estudiantiles.
- El arranque real se comprobó en el navegador. La exportación oficial intentaba consultar service workers en origen opaco: una guarda explícita del wrapper evita únicamente esa consulta y falla al compilar si cambia el fragmento esperado. Se conservan el aislamiento y los hashes finales.

### Paso 13 — Implementado el 2026-11-19

- `services/evaluation.py` valida contenido y selección y calcula la relación por elemento en el servidor. La misma función atiende el formulario HTML y las selecciones de Godot; no recibe corrección declarada por el cliente.
- La escena de relación y los controles semánticos se probaron por teclado con Oveja/Animales y Manzana/Frutas. La prueba real detectó una captura de variable de la última fila; se corrigió mediante argumentos enlazados y se añadió una comprobación de señales del primer elemento en Godot.

### Paso 14 — Implementado el 2026-11-19

- Se incorporaron selección por categoría, evaluador y escena de clasificación. Se comprobaron acierto y error en HTML y «oveja → animales» por teclado en Godot, con retroalimentación educativa del ejemplo.
- Los datos son ficticios y revisables. La verificación técnica no representa validación didáctica del equipo PIE ni se basa en un diagnóstico.

### Paso 15 — Implementado el 2026-11-19

- Se incorporaron controles radio en HTML y grupo de botones en Godot para una única elección. El esquema exige opciones distintas y solución existente; el evaluador rechaza referencias ajenas y tipos incorrectos.
- Se comprobó una respuesta correcta por teclado en ambos modos. El cliente recibe únicamente la retroalimentación correspondiente a su selección.

### Paso 16 — Implementado el 2026-11-19

- El servidor exige una permutación completa sin repeticiones. HTML ofrece selecciones y botones Subir/Bajar; Godot muestra la lista con botones de movimiento, sin depender de arrastrar.
- La secuencia ficticia de sembrar se ordenó con teclado en ambos modos y devolvió la retroalimentación correcta. Las pruebas comprueban permutaciones repetidas, incompletas o de tipo incorrecto.

### Paso 17 — Implementado el 2026-11-19

- Se fijó Godot 4.7.2 estable con editor y plantillas oficiales verificados mediante SHA-512. Fuentes, escenas, ejemplos ficticios, registro y `toolchain.json` quedan en el repositorio; binarios, caché y ZIP generados permanecen bajo `private/` o ignorados. La instalación portable no modifica credenciales ni archivos de cuentas.
- La versión registrada `1.0.2` comparte un artefacto con las cuatro escenas. La compilación prueba controles con el motor real, exporta solo fuentes permitidas, registra hashes e importa los cuatro ZIP reales. Una repetición conservó los hashes. Se rechaza sustituir una versión y se conservan los registros anteriores al publicar otra.
- El navegador integrado comprobó los cuatro formatos en HTML y Godot por teclado, en escritorio de 1280 × 900. También se cargaron un Word y el ZIP real de clasificación desde el formulario; este último ejecutó «oveja → animales» correctamente. Se guardaron evidencias locales de revisión y ejecución. Las fuentes de prueba se conservan como material ficticio de la cuenta docente de demostración.
- La comprobación final encontró una plantilla anterior retenida por `runserver --noreload`, que omitía el validador nuevo. Se reinició el servidor, se comprobó de nuevo el arranque y respuesta del ZIP y se añadió una aserción de presencia del script. El formulario ZIP conserva su formato y objetivo al abrirlo.
- Se ejecutaron 23 comprobaciones puras del protocolo JavaScript: ventana ajena, nonce, comandos, campos extra, ciclos, tamaño y selecciones inválidas. No se inyectaron mensajes ficticios en el navegador para sustituir las pruebas del motor.
- Las revisiones completas de accesibilidad, móvil y usabilidad Canvas/WASM siguen pendientes del paso 32 y de la contraparte pedagógica. Los apoyos funcionales y la voz se completan en 18 y 19. La previsualización no guarda progreso ni habilita Gemini.
- Verificación: 342 pruebas completas correctas en PostgreSQL, incluidas las regresiones de cuentas y actividades. `manage.py check`, `makemigrations --check --dry-run` y `git diff --check` sin errores. Las pruebas de base de datos incluyen destino exclusivo, claves únicas y grafo de migraciones sin ciclos; no se simula que las cuotas o el trabajador ya estén implementados.

### Pasos 18 y 19 — Implementados el 2026-11-19

- El usuario autorizó continuar hasta el paso 22. La previsualización conserva una consigna por pantalla y comparte un panel de apoyos entre HTML y Godot: ejemplo desplegable, pistas graduadas privadas solicitadas al servidor, repetición y reintento. Alternar no recarga el iframe ni cambia la pregunta; repetir utiliza la misma consigna y no registra resultados.
- La síntesis de voz vive en la página contenedora, se inicia solo a petición, ofrece detención y se cancela al abandonar la página. Las voces se consultan en cada acción para admitir su carga diferida. Sin una voz española utilizable se informa y continúa el texto. No se amplió el sandbox ni se modificaron los artefactos registrados `1.0.2`.
- Las pruebas de JavaScript comprueban la segunda consigna al alternar y repetir, pistas, ausencia y disponibilidad tardía de voces, detención y error de reproducción. Las rutas de pistas verifican apoyo habilitado, índice entero válido, ejercicio y propietario, con CSRF. Las previsualizaciones estudiantiles siguen pendientes de los pasos 24 y 25.

### Paso 20 — Implementado el 2026-11-19

- El formulario docente muestra los cinco campos educativos que se enviarán, conserva la edición visible durante la llamada y dispone de POST tradicional sin JavaScript. Las solicitudes usan UUID y crean un borrador con propuesta validada, sin actividad activa ni revisión pedagógica.
- El simulador explícito usa ejemplos ficticios fijos de los cuatro formatos y no pretende adaptar semánticamente el Word. `ADAPTATION_ALLOW_SIMULATED_PROVIDER` sigue `DEBUG` si se omite y puede deshabilitarse en el servidor. Un parámetro del navegador no lo habilita.
- `POST /activities/adaptations/generate/` utiliza sesión y CSRF de DRF. El catálogo recupera solicitudes y borradores, permite probarlos con las plantillas controladas y preparar reintentos enlazados. El GET de estado devuelve solo metadatos técnicos, con `no-store`; no genera ni devuelve prompts o soluciones.

### Paso 21 — Implementado el 2026-11-19

- Las reservas se serializan bloqueando la cuenta en PostgreSQL y se comparten entre adaptación y análisis. Una llamada simultánea por docente; cuotas móviles de 60 segundos y 24 horas, con valores predeterminados 3 y 20. Se cuentan todas las llamadas iniciadas, incluidas las fallidas y desconocidas. Esperar cuota conserva `pending` y `next_eligible_at`.
- Reenviar una clave conserva la solicitud y rechaza cambios de destino, entrada, modalidad o parent. La llamada se realiza fuera de la transacción y no mantiene bloqueos. Las pruebas reales de concurrencia cubren preparación duplicada, dos reservas de una solicitud y dos solicitudes del mismo docente; otra conexión puede bloquear la cuenta durante la llamada simulada.
- La reserva de adaptación vence a los 90 segundos y se convierte al consultar en resultado desconocido con borrador en error. La respuesta tardía no revive el borrador. Un reintento explícito usa nueva clave y conserva el enlace al fallo. Deshabilitar Gemini no oculta un resultado terminal ni evita comprobar la caducidad.
- Los permisos y la revisión se vuelven a comprobar antes de materializar la propuesta. Retirar el rol durante la llamada descarta la respuesta. Los cambios técnicos de fallo se guardan sin revalidar un permiso ya perdido; no se almacena contenido del proveedor en ese caso.

### Paso 22 — Adaptador implementado; prueba real pendiente, 2026-11-19

Actualización del 2026-12-07: el usuario guardó una clave y autorizó exclusivamente
pruebas locales con adultos y contenido ficticio. La consulta autenticada de
modelos funcionó. `gemini-3.8-flash` devolvió 503 y `gemini-2.5-flash`, 404.
`gemini-3.5-flash` devolvió inicialmente 400 por exceso de complejidad del JSON
Schema. Se añadió una proyección exclusiva para generación: conserva estructura,
tipos, referencias, campos obligatorios y constantes; omite límites combinatorios
y anotaciones. El contrato estricto local no cambió y se valida antes de guardar.
La nueva solicitud con ese modelo produjo un ejercicio de clasificación válido
(361 tokens de entrada y 371 de salida reportados). No hubo reintentos del SDK.
Se configuró el backend developer y ese modelo en `.env` sin mostrar la clave,
con activación limitada al entorno local adulto autorizado. Pasaron 40 pruebas en
memoria y las comprobaciones de Django y diff. Quedan pendientes la aceptación
real de los otros formatos y análisis, la suite completa con PostgreSQL ya
registrada como pendiente y el encaje institucional para uso con menores.

- `adaptations/services/gemini.py` integra `google-genai` 3.5.0 y su transporte `httpx2` fijado en 2.16.2. Admite developer y cloud mediante configuración de servidor, timeout en milisegundos, `HttpRetryOptions(attempts=1)`, herramientas vacías y llamadas automáticas a funciones deshabilitadas.
- El prompt `adaptation-v1` separa instrucciones y datos, conserva objetivo/formato/apoyos, exige coherencia de soluciones, ejemplos distintos y pistas sin respuesta. La proyección explícita incluye solo texto revisado, objetivo, nivel, formato y apoyos. No usa Files API ni envía originales, identidad o destinos de estudiantes. Esto no acredita anonimización automática ni seguridad absoluta.
- Se comprueban bloqueo, finalización incompleta, contenido insuficiente, JSON/esquema inválido, timeout, error de red y proveedor no disponible usando respuestas tipadas del SDK y dobles. Los errores mostrados son acotados, sin mensajes crudos. La propuesta canónica se valida nuevamente antes de guardar. Los tokens conocidos se conservan como números.
- Se comprobó en el navegador la generación simulada desde una fuente Word, el ejemplo, la pista, inicio y detención de voz, carga real de Godot y alternancia de presentación. Se retiraron exclusivamente la cuenta, fuente, borrador, solicitud, sesiones y archivo originales temporales de esta verificación; se detuvo el servidor de prueba del puerto 8001. El servidor anterior sin recarga del puerto 8000 no se modificó.
- **No se realizó la llamada real**: el entorno mantiene `GEMINI_ENABLED=False`, sin modalidad/modelo configurados. La aceptación efectiva del JSON Schema por un modelo concreto y la prueba real solo con adultos y contenido ficticio permanecen pendientes. No se activó el proveedor ni se afirma elegibilidad contractual del entorno estudiantil.
- Verificación final: **371 pruebas completas correctas en PostgreSQL**, incluidas 29 pruebas nuevas para generación, API y concurrencia compartida. Pasaron las comprobaciones JavaScript de apoyos/voz/alternancia y las 23 anteriores del protocolo. Django, sincronización de migraciones, dependencias y formato del diff sin errores; no se necesitan migraciones adicionales. Se actualizó una expectativa antigua que todavía exigía «Próximamente» en el catálogo de adaptación.

### Paso 23 — Implementado el 2026-11-19

- Se añadió el editor docente de borradores para los cuatro formatos. Permite editar título, descripción, objetivo, nivel, instrucciones, ejemplo, apoyos, consignas, etiquetas, soluciones, hasta tres pistas y mensajes de retroalimentación. Los formularios conservan formato, identificadores y estructura de ejercicios y elementos; no son una herramienta de creación libre de mecánicas. Las soluciones se eligen con controles etiquetados y sus textos se actualizan al editar las etiquetas correspondientes.
- La vista compara la propuesta con el texto revisado, el objetivo de referencia de la solicitud y el texto de la fuente original. Conserva acceso a la descarga privada y, para ZIP, a la previsualización original. Guardar no modifica la fuente, la instantánea de entrada ni la versión de plantilla, y no publica una actividad.
- Se mantiene el GET JSON de estado existente en `/activities/adaptations/<uuid>/`, con revisión y enlace al editor, y se incorpora POST JSON con `revision`, `content` y `educational_level`. El HTML usa `/activities/adaptations/drafts/<uuid>/edit/` para conservar compatibilidad con los clientes del paso 22. Ambas superficies comparten `save_draft`, permisos por recurso, validación canónica y bloqueo transaccional de la revisión.
- Solo se editan borradores de docentes o administradores verificados y habilitados. Estados generating, error y published reciben conflicto; no hay una vía para convertir una publicación en borrador. Un contenido inválido, solución incompleta, campo extra de API o clave JSON duplicada no modifica el borrador ni su rúbrica. Los POST exigen CSRF y las respuestas privadas usan `no-store`.
- Un cambio válido incrementa la revisión e invalida la rúbrica mediante el modelo existente. Un guardado sin cambios conserva revisión y rúbrica. Una revisión desactualizada devuelve 409 y conserva lo enviado en el formulario, incluida su revisión oculta: no se sustituye por la nueva ni se reintenta silenciosamente. Se ofrece abrir la versión guardada en otra pestaña para comparar. El aviso de cambios sin guardar utiliza `beforeunload`; el estado visible y el foco en errores complementan ese aviso. Su disponibilidad depende del navegador y no equivale a autoguardado.
- Verificación: **386 pruebas completas correctas en PostgreSQL**, incluidas **15 nuevas** del editor y sus transacciones. Dos POST HTTP concurrentes producen un guardado y un conflicto; se comprobaron rollback, las cuatro variantes, soluciones inválidas, persistencia entre sesiones, permisos, CSRF, revocación e invalidación de rúbrica. Las pruebas JavaScript comprueban aviso de cambios, guardado, foco de errores y actualización de etiquetas de solución. Django, sincronización de migraciones y `git diff --check` correctos; no se requieren migraciones nuevas.
- Se comprobó en navegador la comparación en dos columnas, edición de título/categoría/pista y guardado con revisión 1 → 2. El editor usa una hoja de estilos propia para evitar depender de una versión de la hoja de previsualización que el navegador ya tuviera en caché. Se eliminaron solo los registros y el original ficticios temporales de esta verificación y se detuvo su servidor del puerto 8001. Esta comprobación de escritorio no acredita WCAG ni sustituye la auditoría del paso 32 y la validación pedagógica.

### Paso 24 — Código implementado; cierre de verificación pendiente

- Se añadió preparación versionada de portada y destinatarios en `publication_settings`, con la migración `adaptations.0005_publication_settings` aplicada en PostgreSQL local. La portada se valida y recodifica a PNG, se conserva privada con nombre interno y SHA-256 y se muestra junto con los destinatarios antes de confirmar. Solo se admiten estudiantes activos, verificados y sin roles incompatibles.
- Preparar crea una copia inactiva con identificador estable. Cambiar portada o destinatarios incrementa la revisión e invalida la rúbrica; un no-op conserva ambas. Publicar comprueba la revisión, confirma claridad, pertinencia, distractores y apoyos, verifica los hashes de la plantilla y activa la misma copia. No cambia la fuente ni sus asignaciones.
- La copia ejecutable proviene exclusivamente del registro controlado y no incluye JSON privados ni código del archivo original aportado. Las transacciones de archivos son duraderas y rechazan envolturas atómicas externas. Un fallo durante instalación o antes de confirmar revierte la publicación y limpia los archivos nuevos. La retirada de una portada anterior se difiere a después del commit; su fallo no debe borrar la portada nueva confirmada.
- Dos publicaciones concurrentes devuelven la misma actividad. La ruta antigua de `activities:play` aplica el mismo servicio cuando recibe revisión y rúbrica; un POST incompleto no publica. La apertura docente redirige a la previsualización sin registro. Las nuevas copias de `godotactividades/` están excluidas de Git, conservando la exportación que ya estaba versionada.

### Paso 25 — Código implementado; cierre de verificación pendiente

- Las rutas DRF estudiantiles de contenido, inicio, respuesta y pista usan sesión, CSRF, autorización vigente y `no-store`. No aceptan identidad estudiantil, resultado de corrección ni contadores desde el cliente. Cada formato utiliza el evaluador del servidor y el registro de eventos existente.
- HTML y Godot comparten ejecución y controlador de página. Abrir por GET no crea resultados; el primer envío o pista inicia/reanuda por POST. La pestaña conserva únicamente una clave de inicio por cuenta y actividad en `sessionStorage`. La selección se usa transitoriamente y no se persiste en el servidor ni en almacenamiento del navegador.
- Los UUID de eventos se conservan en memoria durante un reenvío, incluido el lote HTML completo si se pierde una respuesta intermedia. El servidor devuelve el resultado original del evento. Las pistas se atribuyen a una unidad explícita y su índice habilitado. La previsualización docente no produce ejecuciones ni eventos.

### Paso 26 — Código implementado; cierre de verificación pendiente

- El cierre bloquea la ejecución como los eventos, comprueba identidad/asignación/revisión y guarda finalización, informe pendiente y solicitud compartida en una transacción. Duplicar el cierre no crea otro informe. La respuesta no espera al proveedor y distingue resolución completa y unidades pendientes. Otra práctica usa nueva clave y ejecución; cerrar la pestaña no finaliza y ningún reenvío renueva la caducidad.
- Decisión de autorización: si el propietario de la actividad ya no conserva facultades docentes verificadas, se guarda el cierre sin preparar un informe para un destinatario no autorizado. Si la revocación se confirma al reservar, el servicio pretende conservar el cierre sin informe o solicitud parciales. Un fallo de integridad con destinatario todavía autorizado revierte el conjunto. El caso concurrente de esa última carrera está añadido y pendiente de la pasada final de PostgreSQL.

### Paso 27 — Código implementado; cierre de verificación pendiente

- `run_metrics` calcula unidades previstas/respondidas/pendientes, aciertos en primer intento, unidades resueltas, intentos correctos/incorrectos y pistas. Cada fracción incluye numerador y denominador, con porcentaje nulo cuando no hay respuestas. La cobertura se distingue del acierto; las unidades sin responder no se inventan como errores y no se calcula tiempo activo.
- La instantánea incluye la referencia y hasta diecinueve ejecuciones anteriores del mismo estudiante y hasta diez actividades, autorizadas, finalizadas antes del corte y no vencidas. Señala límites de permisos, caducidad y tamaño y acorta la retención a la evidencia más antigua. No añade resultados posteriores al corte.
- La proyección usa referencias locales a ejecuciones, actividades y variantes, con objetivos, formatos, apoyos y métricas; no incluye cuentas, UUID internos ni fechas exactas. Superar 30.000 caracteres produce agrupación por actividad con señal de recorte. No se afirma anonimización automática de los textos educativos aportados por docentes.
- El esquema `aprendo.learning-analysis.v1` valida resumen, observaciones, fortalezas, dificultades, sugerencias y limitaciones; exige referencias existentes, campos conocidos, límites y texto plano. Rechaza patrones de correo/UUID y fragmentos de código reconocibles. Los prompts y validadores reducen riesgos y no garantizan ausencia de alucinaciones o inferencias indebidas. Con una sola ejecución se añade una limitación explícita sobre evolución longitudinal; sin respuestas de referencia se omite la llamada.

### Paso 28 — Código implementado; cierre de verificación pendiente

- `python manage.py process_learning_analyses` consulta la cola PostgreSQL dentro de Django, sin broker ni microservicio. `--once --limit 10` procesa un lote acotado. `--simulated` requiere habilitación del simulador en el servidor y usa solo datos ficticios. El proveedor real continúa deshabilitado y no se llamó a Gemini.
- El trabajador comparte reserva, exclusión por docente y cuotas con adaptación. Configuración pendiente o cuota mantiene solicitudes no iniciadas en espera. La llamada se realiza fuera de la transacción; dos trabajadores no llaman para una misma solicitud y un resultado desconocido o reserva vencida no se relanza automáticamente.
- El prompt `learning-analysis-v1` utiliza evidencias, comparabilidad y revisión adulta, sin diagnósticos ni decisiones automáticas de nivel. La salida se valida nuevamente antes de guardar. Revisión anterior, permisos revocados, evidencia caducada, respuesta tardía o eliminación de estudiante no producen una narrativa utilizable. La eliminación concurrente devuelve un resultado técnico descartado, sin recuperar los datos.
- La ruta de estado `/activities/results/analyses/<uuid>/` distingue pendiente, procesamiento, error, insuficiencia y propuesta pendiente de revisión, con autorización vigente y sin mostrar todavía la narrativa. El historial, revisión docente y reintento explícito permanecen para el paso 29; la limpieza física y periódica del trabajador sigue para el 30.

### Verificación de 24–28 y pendiente final (actualizado el 2026-11-22)

- Se confirmó una suite completa de **431 pruebas correctas en PostgreSQL**. Incluye publicaciones y cierres duplicados/concurrentes, eventos y cortes, rollback de archivos/base, aislamiento, CSRF, ventana histórica, límites, esquema, cuotas, exclusión entre trabajadores, respuesta tardía, caída del proveedor y eliminación del estudiante. Se actualizó una expectativa antigua: el docente abre una copia adaptada mediante redirección a su previsualización.
- En navegador se comprobó una copia técnica ficticia: pista, dos respuestas HTML y otra respuesta Godot con teclado. El cierre mostró 2 de 2 unidades respondidas. La base conservó exactamente cuatro eventos (tres respuestas correctas y una pista), y el trabajador simulado generó un informe pendiente de revisión con limitación de una sola ejecución.
- Se retiraron exclusivamente las dos cuentas, sesiones, fuente, portada, actividad, archivos, ejecución, eventos, informe y solicitud de esa fixture. El servidor de prueba dejó de estar activo. No se alteraron las actividades o datos de demostración anteriores.
- Tras los últimos ajustes pasaron las **4 pruebas sin base de datos** del esquema y adaptador narrativo, las comprobaciones JavaScript de ejecución/apoyos/editor, `manage.py check` y `git diff --check`.
- **No se acredita aún la pasada final de las 433 pruebas actuales.** El sandbox volvió a bloquear PostgreSQL y las ejecuciones con acceso ampliado quedaron interrumpidas/canceladas. Queda comprobar el estado final, en particular los nuevos casos de revocación concurrente al reservar y envoltura atómica externa del trabajador, además de repetir la sincronización/historial de migraciones. La aplicación de `adaptations.0005_publication_settings` sí está confirmada.

### Paso 29 — Historial, informe, revisión y reintento (2026-12-07)

- Se cerró la verificación pendiente de 24–28 con **436 pruebas completas correctas en PostgreSQL**, incluidas la revocación concurrente al cerrar y la prohibición de transacciones externas del trabajador. Se confirmaron las nueve migraciones aplicadas de adaptations/learning y la sincronización de modelos sin nuevas migraciones.
- El inicio docente habilita «Revisar resultados». El historial general y por estudiante pagina ejecuciones e informes por separado, de 25 en 25, y exige rol/correo, asignación por actividad y retención vigentes. Los administradores conservan sus facultades; docentes ajenos y estudiantes no acceden a los datos. Perder acceso a una evidencia oculta la narrativa completa aunque otros resultados sigan disponibles.
- El informe presenta métricas canónicas separadas de la propuesta de IA, resumen, observaciones, fortalezas, dificultades, sugerencias y limitaciones, con referencias enlazadas a la evidencia, variantes, objetivos, formatos y apoyos. Expone el corte y la caducidad sin medir tiempo activo ni equiparar dificultad entre tareas.
- La revisión humana exige POST, CSRF, confirmación y revisión vigente; conserva el contenido, la evidencia y los resultados. El reintento de error o resultado desconocido reserva una nueva revisión y solicitud de forma atómica, sin llamar al modelo en el POST. Conserva corte, evidencia y caducidad, y deja intactas las solicitudes anteriores vinculadas al mismo informe por número de revisión. El trabajador comparte las cuotas existentes.
- Se comprobaron claves idempotentes, formularios antiguos con 409, rollback de reserva, doble envío y dos POST HTTP concurrentes, revisión simultánea, respuesta tardía de una revisión anterior, caducidad, autorización revocada, CSRF, escape de títulos y proyección sin identidades al proveedor simulado. Pasaron **36 pruebas enfocadas**, incluidas **19 nuevas**, y después las **455 pruebas completas en PostgreSQL**. Se actualizó una expectativa anterior sobre la reserva «Próximamente», sustituida por el historial. Django, sincronización de migraciones y diff sin errores; no hay nuevas migraciones.
- En navegador, con el docente ficticio local, se comprobó el nuevo acceso desde el inicio y el estado sin registros del historial. No se crearon resultados en la base de desarrollo ni se llamó al proveedor durante esta comprobación. La revisión completa de teclado, lector de pantalla, móvil y Canvas/WASM sigue para el paso 32.

### Paso 30 — Limpieza de retención (2026-12-07)

- `purge_learning_data` elimina informes caducados y dependientes de evidencia vencida antes de borrar ejecuciones, eventos, claves de inicio y solicitudes de todas sus revisiones. Conserva actividades, fuentes, asignaciones y cuentas. Incluye `--dry-run` y lotes transaccionales de 1 a 1000 ejecuciones, con exclusión entre limpiezas mediante bloqueo asesor PostgreSQL.
- El trabajador limpia al iniciar y cada hora, comprobando el plazo también entre solicitudes de un lote largo. Registra fecha y conteos técnicos, sin contenido o identidad. Si no obtiene el bloqueo de limpieza, la aplaza al siguiente ciclo. El proceso debe mantenerse bajo supervisión al desplegar; no se instaló un servicio productivo.
- El trabajador descarta respuestas si la limpieza retiró el análisis antes de reservar, actualizar su estado o guardar el resultado. Las pruebas cubren 90 días exactos, evidencia antigua en informes recientes, cascadas, filas abiertas/abandonadas, conservación de datos vigentes, rollback, limpiezas concurrentes y mantenimiento horario con reloj controlado. En desarrollo solo se consultó el comando en modo `--dry-run`: cero registros vencidos.

### Paso 31 — Accesos y compatibilidad de registro (2026-12-07)

- Inicio docente y administración enlazan materiales, catálogo y resultados. El catálogo identifica publicaciones adaptables con registro y enlaza resultados filtrados por actividad; el servidor autoriza el filtro y devuelve 404 para recursos ajenos o UUID inválidos.
- Las actividades habituales de Godot sin instrumentación se identifican como no compatibles con el registro. Su ejecución no produce resultados o informes y el módulo general «Mi progreso» estudiantil sigue fuera de alcance. Se verificaron permisos, filtros, conservación del comportamiento habitual y ausencia de métricas inventadas.

### Paso 32 — Revisión técnica realizada, validación manual parcial (2026-12-07)

- Se corrigieron grupos con leyenda para apoyos y elección de respuesta, indicación del ejercicio actual y destinos de foco en errores. Se comprobó el editor con Tab y guardado mediante Enter, rechazo de texto con HTML y foco en errores, los cuatro formatos HTML con teclado sin arrastre, historial e informe con evidencia y revisión mediante teclado.
- Se inspeccionó el árbol de accesibilidad del navegador, etiquetas, encabezados, grupos y avisos. Se midió ausencia de desbordamiento horizontal a 320 y 390 píxeles CSS en las superficies documentadas. El contraste de las combinaciones muestreadas del editor tuvo un mínimo de 6,36:1; no es una auditoría exhaustiva ni un puntaje automático.
- Godot se verificó aparte en escritorio: carga y respuesta de clasificación con teclado. El árbol expuso el Canvas como imagen, no los controles internos. Se mantiene HTML como opción inicial. Faltaba el WASM local y se restauró desde la plantilla oficial ya descargada con hash idéntico, sin cambiar el registro o la exportación.
- **No se acredita una sesión con lector de pantalla real ni zoom al 200 %.** El atajo de ampliación no cambió las medidas del navegador integrado. También quedan dispositivos físicos, otros navegadores y usabilidad con la contraparte. Por ello el paso 32 no se declara validado integralmente. Alcance y resultados en [docs/validacion-spec04.md](../docs/validacion-spec04.md).

### Paso 33 — Documentación y cierre técnico (2026-12-07)

- README general, README de Godot y `learning/README.md` documentan configuración, contratos, publicación controlada, cuotas compartidas, trabajador, retención, consulta sin borrar y supervisión de limpieza. Se registraron únicamente las pruebas realizadas y se separaron las validaciones externas pendientes.
- Pasaron **472 pruebas completas en PostgreSQL**, incluidas **17 nuevas** respecto del paso 29, y las comprobaciones JavaScript de apoyos/voz/alternancia, editor y ejecución. Django, sincronización de migraciones y diff sin errores. No se añadieron migraciones.
- Las dos fixtures de auditoría (cuentas, sesiones, originales, borradores, publicaciones, archivos, ejecuciones e informes) se retiraron de forma acotada. No se llamó a Gemini real ni se hicieron commits automáticos. La clasificación ficticia real ya verificada del paso 22 no acredita otros formatos o el análisis real.

El desarrollo y la documentación llegan al paso 33, con la validación del 32 parcialmente pendiente y otras casillas de aceptación aún abiertas. La SPEC conserva **Aprobado**; no se declara implementada y validada integralmente ni habilitada para menores o datos reales. La configuración local de Gemini permanece limitada a las pruebas adultas con contenido ficticio autorizadas.

## Criterios de aceptación

- [x] Un docente con correo verificado puede subir un DOCX ficticio, revisar sus párrafos y tablas y seleccionar objetivo, nivel, formato y apoyos.
- [x] Un DOCX vacío, con macros, estructura inválida o límites excedidos se rechaza antes de llamar a Gemini.
- [x] La vista señala el contenido que no pudo extraer y no inventa su interpretación.
- [x] Se importa un ZIP preparado de cada plantilla y se rechaza como no adaptable uno sin contrato, con versión desconocida o con código modificado.
- [x] La subida y ejecución habitual de ZIP de la SPEC 03 conserva su comportamiento.
- [x] La adaptación de ZIP usa su JSON y el código de las plantillas controladas, sin ejecutar el código aportado para analizarlo. Verificado con proveedor simulado y pruebas de publicación; la prueba real de Gemini sigue pendiente.
- [x] Con Gemini sin configurar se informa de su estado sin publicar material ni perder la fuente. Las pruebas automatizadas usan el proveedor simulado.
- [ ] La solicitud de adaptación al modelo contiene únicamente el contenido educativo revisado, objetivo, nivel y apoyos. Excluye estudiantes asignados, identificadores de cuenta, originales binarios y diagnósticos.
- [x] Las cuatro variantes de respuesta estructurada se validan con las mismas reglas que la importación y la edición manual.
- [x] Una respuesta incompleta, bloqueada o inválida no crea una actividad activa ni reemplaza una propuesta anterior.
- [x] Reenviar el mismo `request_key` no duplica la llamada. Las cuotas y la única generación simultánea por docente se mantienen con peticiones concurrentes.
- [x] Un tiempo de espera conserva la fuente, ofrece un reintento explícito y no desencadena reintentos automáticos.
- [x] El docente puede editar consignas, opciones, soluciones, ejemplos y pistas, guardar y recuperar su borrador en otra sesión.
- [x] Un conflicto de revisión impide sobrescribir cambios silenciosamente. Editar invalida la revisión pedagógica anterior.
- [x] Cada formato funciona en Godot y mediante los controles HTML, utilizando el mismo evaluador de respuestas en el servidor.
- [ ] El estudiante puede relacionar, clasificar, elegir y ordenar con teclado. Ordenar no requiere arrastrar.
- [ ] Los apoyos seleccionados modifican la presentación y permiten repetir y reintentar sin cronómetro. Los ejemplos usan elementos distintos de los evaluados.
- [x] La lectura se activa solo a petición, puede detenerse y no bloquea el texto cuando falta una voz utilizable.
- [ ] Se registra revisión manual de foco, etiquetas, contraste, ampliación y anchura de 320 píxeles CSS del editor y modo HTML. La revisión de Canvas/WASM se informa por separado.
- [x] La rúbrica incluye claridad, pertinencia pedagógica, distractores y apoyos. No permite publicar una revisión distinta de la comprobada.
- [x] Un POST manual a la publicación existente de `activities:play` no permite eludir la revisión, los destinatarios comprobados o el control de versión de una copia adaptada.
- [x] Dos publicaciones concurrentes del mismo borrador producen una única copia y no alteran la fuente ni sus asignaciones.
- [x] La copia inactiva mantiene su identificador al editar y publicar. El original permanece disponible para el docente autorizado.
- [ ] Un estudiante autorizado ve la copia publicada y completa una interacción de cada formato sin llamadas directas del navegador a Gemini. El análisis se solicita desde el servidor al finalizar.
- [ ] Un estudiante ajeno, un visitante o una cuenta sin permisos no accede al borrador, fuentes, API de adaptación o soluciones completas.
- [ ] Retirar rol, desactivar cuenta o revocar asignación impide la siguiente solicitud correspondiente, incluso con una sesión o enlace de archivos previo.
- [ ] Las operaciones de edición, generación, registro, cierre, revisión, reintento y publicación rechazan solicitudes sin CSRF válido. El iframe no obliga a admitir `Origin: null`.
- [ ] El navegador estudiantil no descarga los JSON privados con soluciones ni recibe claves del proveedor. Los mensajes de otro iframe no controlan la actividad.
- [ ] Se guardan solo los eventos y métricas estudiantiles definidos. No se conservan selecciones enviadas, texto libre ni tiempo activo. Los logs no contienen archivos, respuestas, prompts completos, soluciones, credenciales o enlaces firmados sin ocultar.
- [ ] El ejemplo ficticio «oveja → animales» tiene un objetivo explícito, explicación de categoría, ejemplo diferente, pista orientadora y reintento. La corrección didáctica queda confirmada por la revisión humana registrada.
- [x] Se documenta la modalidad y modelo utilizados en cualquier prueba real, su entorno exclusivo para adultos y las condiciones que siguen pendientes para activarlo con menores.
- [x] Las cuatro plantillas registran respuestas y solicitudes de pistas en la ejecución correcta de la sesión. La previsualización docente y los visitantes no crean resultados estudiantiles.
- [x] Reenviar un evento, alternar entre HTML y Godot o duplicar el cierre no aumenta los contadores ni crea informes duplicados. Una ejecución cerrada no acepta nuevos eventos.
- [x] El servidor rechaza una ejecución ajena, una unidad desconocida, una revisión distinta o un resultado de corrección declarado por el navegador.
- [x] El resumen distingue primer intento, unidades resueltas, intentos, pistas y unidades sin responder. Sus porcentajes indican el denominador y no equivalen a una nota oficial.
- [x] Finalizar una actividad crea automáticamente un informe pendiente sin esperar al proveedor. Cada práctica posterior conserva su ejecución y origina su propio informe.
- [x] Un informe incorpora la ejecución de referencia y el historial autorizado anterior dentro de la ventana definida. No incorpora ejecuciones posteriores, datos vencidos o resultados de otros docentes fuera de sus permisos.
- [x] Una ejecución sin respuestas no llama a Gemini. Una muestra de una sola ejecución declara que no permite describir evolución longitudinal.
- [x] El proveedor simulado recibe métricas y contexto educativo sin nombres, correos, UUID internos ni fechas exactas del estudiante. La interfaz docente mantiene la relación de identidad dentro del servidor.
- [x] El informe presenta resumen, observaciones, fortalezas, dificultades, sugerencias y limitaciones. Sus referencias de evidencia existen y las cifras mostradas corresponden al cálculo del servidor.
- [ ] Un caso ficticio con varias actividades e intentos permite comprobar la evolución descrita y las advertencias sobre cambios de objetivo, contenido, revisión y apoyos. No se afirma una causa clínica ni un nivel global por esos resultados.
- [x] Dos trabajadores no llaman al proveedor para la misma solicitud. La falta de cuota aplaza llamadas no iniciadas; una llamada de resultado desconocido requiere reintento explícito.
- [ ] Con el proveedor caído o sin configurar, los resultados válidos se conservan y la actividad permanece finalizada. El docente puede distinguir informes pendientes, fallidos y pendientes de revisión.
- [x] Retirar autorización sobre una evidencia impide mostrar al docente un informe que todavía la incluya. La revisión del informe no cambia actividades o permisos automáticamente.
- [x] Al vencer los 90 días, los resultados dejan de consultarse o enviarse al modelo. La limpieza automática elimina también eventos, informes dependientes y solicitudes relacionadas, incluso si el informe derivado es más reciente.
- [x] El historial e informes están disponibles para el docente autorizado y administradores según sus facultades. Los estudiantes y cuentas ajenas no pueden consultar narrativas o resultados de otros usuarios.
- [x] El README permite iniciar y comprobar el trabajador y la limpieza. Las pruebas de retención usan el reloj controlado y no eliminan datos reales de desarrollo para verificarlas.
- [x] `python manage.py check`, `python manage.py makemigrations --check --dry-run` y la suite completa pasan con PostgreSQL. Las pruebas existentes de cuentas y actividades siguen incluidas.

Los resultados ejecutados se registran por incremento en el registro de implementación. Las casillas pendientes corresponden a comprobaciones o integración aún no completadas. Esta especificación no declara validación del equipo PIE ni conformidad integral con WCAG.

## Decisiones tomadas y alternativas descartadas

- **Word y ZIP en una SPEC.** Se mantiene la decisión del usuario y se acota el ZIP a un contrato de contenido editable.
- **Materias abiertas y cuatro formatos definidos.** Permite variar el contenido sin prometer generar cualquier juego o simulación.
- **Contenido estructurado en lugar de código de IA.** Se descarta modificar scripts, JS, WASM o PCK mediante el modelo. Las mecánicas residen en proyectos controlados.
- **Copias y fuentes conservadas.** La adaptación no sustituye el material original. Una publicación ya revisada se adapta mediante otro borrador.
- **Revisión humana obligatoria.** Una respuesta JSON válida no acredita corrección curricular o adecuación al estudiante.
- **Apoyos funcionales elegidos por el docente.** No hay campo diagnóstico ni una selección automática de adaptación por TEA.
- **Godot con alternativa HTML.** Se conserva la tecnología del proyecto y se ofrece una interacción semántica accesible. La voz no se usa como sustituto de los controles accesibles.
- **Análisis longitudinal automático.** Se genera al finalizar cada actividad y utiliza el historial permitido. Se descartan tiempo activo, texto libre y modificaciones automáticas del material a partir del informe.
- **Retención máxima de 90 días.** Fue elegida para el prototipo. Los informes no prolongan la vida de su evidencia. La política de uso real requiere validación institucional.
- **Servicios y trabajador dentro de Django.** Se mantiene N-capas. Las solicitudes de análisis usan una cola interna en PostgreSQL procesada por un comando de la misma aplicación. Se descartan un broker externo, microservicios y reemplazar la arquitectura por un sistema de eventos.
- **Gemini desde el servidor.** Se descartan claves en el navegador, envío de originales al proveedor y llamadas estudiantiles. La configuración real permanece deshabilitada inicialmente.
- **Modalidad y modelo de prueba configurados el 7 de diciembre.** Backend Developer con `gemini-3.5-flash`, autorizado únicamente para adultos y contenido ficticio en el entorno local. Se confirmó una clasificación real; otros formatos, el análisis real y la elegibilidad para menores siguen pendientes. El repositorio mantiene la IA deshabilitada por defecto y no contiene la clave ni una autorización institucional inferida.

## Riesgos identificados

| Riesgo | Tratamiento previsto |
| --- | --- |
| Restricciones del proveedor para una plataforma utilizada por menores | Documentar la modalidad y condiciones antes de activarla en ese entorno. El prototipo y pruebas reales se limitan al contexto adulto descrito. |
| Errores o simplificaciones pedagógicas de Gemini | Objetivo explícito, comparación con fuente, soluciones editables, prueba y rúbrica humana vinculada a la revisión. |
| Instrucciones maliciosas en el material o respuesta generada | Separar instrucciones y datos, desactivar herramientas, limitar entradas y validar esquemas. Conservar revisión humana sin afirmar seguridad absoluta. |
| ZIP incompatible o con código alterado | Contrato y hashes de plantilla, rechazo comprensible y ejecución de código exclusivamente controlado para la copia adaptada. |
| Datos personales dentro del Word | Minimización, extracción acotada y revisión previa del contenido. No prometer anonimización automática ni probar con datos reales de menores. |
| Consumo duplicado, latencia o caída del proveedor | Reserva en base de datos, idempotencia, cuotas, plazo de espera y reintento explícito. |
| Incompatibilidad entre versión de Godot, PCK y exportación Web | Fijar el conjunto de herramientas, producir los artefactos desde los proyectos propios y comprobar la exportación real en el iframe. |
| Diferencias de accesibilidad, voces y rendimiento entre dispositivos | Modo HTML equivalente, lectura opcional, estados de carga y pruebas separadas de DOM y Godot en escritorio y móvil. |
| Conclusiones injustificadas sobre aprendizaje o condición clínica | Evidencia referenciada, cifras de servidor, distinción de comparabilidad y revisión docente. No generar diagnósticos ni decisiones automáticas de nivel. |
| Duplicados, cuotas o caídas durante análisis automáticos | Cierre y evento idempotentes, cola persistente, reserva entre trabajadores y reintento explícito para una llamada de resultado desconocido. |
| Mezclar resultados de otro docente o conservar evidencia vencida dentro de un informe | Filtrar el historial por recursos autorizados, comprobar permisos al consultar y caducar informes junto con sus fuentes. |
| Trabajador o limpieza sin ejecutar | Incluirlos en los comandos y comprobaciones de despliegue, excluir datos vencidos en consultas y supervisar pendientes y última limpieza sin registrar contenido estudiantil. |

## Qué no se incorpora en esta SPEC

- Adaptación de ZIP arbitrarios o generación y ejecución de código libre por IA.
- Diagnósticos, perfiles clínicos, decisiones médicas o sustitución del criterio del docente.
- Chat con menores, notas oficiales, tiempo activo, cursos o personalización global de toda la plataforma.
- Seguimiento de visitantes o ZIP sin instrumentación, y decisiones de adaptación o promoción automáticas basadas en el informe.
- Publicación automática sin revisión humana, documentos descargables adaptados o generación de imágenes.
- Afirmaciones de autorización del proveedor, eficacia pedagógica o accesibilidad integral sin evidencia de validación.
