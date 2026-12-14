# SPEC 09 — Actividades visuales y creación docente guiada

> **Estado:** Implementado
>
> **Depende de:** SPEC 03 — Actividades de Godot; SPEC 04 — Adaptación y análisis pedagógico con Gemini; SPEC 05 — Funciones de personalización; SPEC 06 — Pistas docentes tras tres intentos fallidos; SPEC 06 — Interfaz y requisitos SENADIS; SPEC 07 — Tutorial contextual; SPEC 08 — Correcciones de invitaciones y adaptación
>
> **Fecha:** 2026-12-14
>
> **Objetivo:** Permitir crear y revisar actividades con imágenes, fichas y secuencias visibles en los cuatro formatos mediante un recorrido docente guiado con vista previa.

## Motivo y decisiones confirmadas

El usuario comprobó que la adaptación de «Quema de secuencias» presenta descripciones de fichas, pero el alumno necesita observar las figuras. Leer imágenes del Word mediante su PDF y mostrarlas dentro de una actividad son capacidades distintas. La SPEC 08 incorporó la primera; esta SPEC incorpora la segunda.

Actualmente `adaptations/schemas.py` define `Element` con `id` y `label`. Las consignas, ejemplos y elementos del editor y los reproductores son textuales. La publicación conserva una plantilla Godot controlada y el servidor evalúa respuestas por identificadores. La modificación debe llegar al contrato, generación, edición, publicación y ambos reproductores.

El usuario confirmó:

- Figuras automáticas y selección de imágenes del Word o subidas por el docente.
- Corrección docente de cantidad, forma, distribución, colores y descripción accesible.
- Rediseño de Materiales, carga/revisión, editor, previsualización y publicación.
- Pasos visibles y vista previa de lo que verá el alumno, manteniendo la identidad visual.

No se incorporará otro proveedor para generar imágenes. Gemini podrá proponer descripciones estructuradas de figuras y referencias a recursos autorizados. La plataforma realizará el dibujo y conservará la revisión humana.

## Alcance

**Incluye**

- Recursos visuales opcionales en relacionar, clasificar, elegir y ordenar.
- Fichas y figuras geométricas simples, agrupaciones y secuencias de figuras como primer conjunto de representaciones.
- Selección y recorte de imágenes rasterizadas incrustadas en un Word válido, y carga docente de PNG, JPEG o WebP.
- Recursos visuales en la consigna, elementos y ejemplo resuelto, conservando etiquetas y alternativas textuales.
- Editor de cantidades, disposición, forma, colores y descripciones, con vista previa inmediata sin llamar a Gemini.
- Presentación equivalente en HTML y Godot y ampliación accesible de imágenes o diagramas.
- Recorrido docente por pasos con guardado explícito, estados comprensibles y revisión visual antes de publicar.
- Compatibilidad con actividades textuales, fuentes y borradores existentes, sin modificar publicaciones ni ejecuciones históricas.
- Validación de recursos, autorización por actividad/revisión, almacenamiento privado y limpieza de archivos.

**Fuera de alcance**

- Chat, IA interactiva para alumnos o pistas generadas durante la práctica.
- IA de generación de imágenes, búsquedas de imágenes en Internet o descargas desde URL proporcionadas por usuarios o modelos.
- Editor de dibujo libre, animaciones, audio nuevo, vídeo, GIF animado, SVG de usuario, WMF, EMF y objetos Office activos.
- OCR garantizado o reconstrucción automática exacta de cualquier diagrama del documento.
- Carga directa de PDF, modificación del flujo de invitaciones o rediseño general del inicio y administración nativa.
- Nuevos formatos de respuesta distintos de los cuatro existentes, creación manual de actividades desde cero y modificación de paquetes Godot de terceros.
- Importar recursos visuales nuevos desde ZIP de usuarios. Los ZIP textuales existentes conservan su contrato actual.
- Publicación automática, nuevos permisos o uso real con menores mediante Gemini. Se mantienen las restricciones y autorizaciones de proveedor vigentes.

## Comportamiento de las actividades

### Presentación por formato

| Formato | Uso visual previsto | Interacción equivalente con teclado |
| --- | --- | --- |
| Relacionar | Figuras o secuencias en uno o ambos grupos. Todos los destinos necesarios permanecen visibles. | Seleccionar un elemento y su destino mediante controles etiquetados. |
| Clasificar | Elementos ilustrados y categorías con imagen y nombre. | Seleccionar una categoría para cada elemento sin arrastrar obligatoriamente. |
| Elegir | Consigna visual y opciones ilustradas o textuales. | Grupo de selección con nombre, foco y estado perceptibles. |
| Ordenar | Tarjetas con una imagen o figura por elemento. | Cambiar posiciones con controles accesibles; arrastrar solo podrá ser una alternativa. |

La representación aparece junto a su elemento, dentro del ejercicio. Una imagen general al inicio de la página no sustituye las figuras que el alumno debe comparar. Una misma colección puede combinar elementos visuales y textuales. Las etiquetas actuales siguen siendo obligatorias.

Las fichas y secuencias no dependerán de fotografías de texto ni de imágenes generadas por otro modelo. El servidor valida sus parámetros y ambos reproductores dibujan la misma configuración. Cambiar colores o ampliar la vista no altera cantidad, posición relativa, orden ni solución.

### Fichas, figuras y secuencias

`VisualSpec` admitirá tres variantes: `tokens`, `sequence` e `image`.

- `tokens`: cantidad entera entre 0 y 64; ficha circular, cuadrada o triangular; disposición en fila, cuadrícula o posiciones explícitas.
- Una cuadrícula admite de 1 a 16 filas y columnas, con capacidad suficiente. En posiciones explícitas, cada ficha ocupa una celda distinta dentro de esa cuadrícula y el número de posiciones debe coincidir con la cantidad declarada.
- `sequence`: entre 2 y 6 etapas, cada una con una representación `tokens` o `image`. No admite secuencias anidadas. Mantiene un orden explícito y rótulos como «Figura 1», sin deducir automáticamente una regla de crecimiento.
- `image`: referencia a una imagen previamente autorizada mediante una clave local de recurso. No acepta rutas, URL, HTML, código SVG ni bytes dentro del JSON educativo.
- Cada recurso lleva una descripción accesible de texto plano, con límite de 600 caracteres. Las etapas de una secuencia tienen sus propias descripciones.
- Una actividad admite como máximo 2.048 fichas dibujadas, 512 por ejercicio y 20 imágenes distintas utilizadas. El JSON educativo conserva su límite de 256 KiB. Los excesos se rechazan con un error del campo afectado, sin truncar.

Un grupo de cero fichas se representa como espacio delimitado, nunca como una imagen fallida. Se ofrece su alternativa textual según el objetivo de la actividad.

El editor permitirá distribuir fichas en celdas con controles operables por teclado. La disposición explícita permite representar cruces, figuras en Y y agrupaciones del documento de referencia sin ejecutar instrucciones gráficas arbitrarias. Se muestra al docente el conteo calculado de cada etapa para compararlo con la fuente.

La descripción debe aportar información equivalente a lo observable, sin incluir la pareja correcta, opción correcta o regla que el alumno debe descubrir. Si contar es el objetivo, no se añadirá automáticamente el total a la descripción como respuesta: se requiere una alternativa enumerable y revisión pedagógica. No se afirma que una regla automática pueda evaluar por completo la calidad de ese texto.

### Imágenes del Word y del docente

El original permanece privado e inmutable. Se añade una bandeja de candidatos del Word, obtenidos de relaciones internas OOXML y medios rasterizados válidos. No se siguen enlaces externos ni se extraen archivos mediante rutas libres. Dibujos, gráficos u objetos sin una imagen rasterizada utilizable muestran su limitación; el PDF completo de la fuente no se convierte automáticamente en un recurso estudiantil.

El docente selecciona qué imágenes utilizar. Puede girarlas en pasos de 90 grados y recortar una región rectangular, por ejemplo una secuencia dentro del tablero. El resultado se guarda como un recurso nuevo y conserva su procedencia. El recorte no sobrescribe la imagen ni el Word originales. No se envían automáticamente todos los logotipos e imágenes del archivo a la actividad o al modelo.

Límites iniciales de carga: PNG, JPEG y WebP estáticos de hasta 5 MiB, 16 megapíxeles y 4.096 píxeles por lado. Se verifica el contenido real, se aplica la orientación y se recodifica a PNG sin metadatos. El derivado tendrá como máximo 1.024 píxeles en su lado mayor y 512 KiB. Si no puede obtenerse sin exceder esos límites, se pide otro recorte o una imagen menor; no se degrada en silencio hasta volverla ilegible.

La bandeja admitirá hasta 40 candidatos por fuente, con lectura y memoria acotadas. Si hay más recursos se informa del límite. El docente puede cargar por separado la imagen que necesita. Se limita a 20 MiB el conjunto de candidatos normalizados de una fuente. Los recursos no seleccionados no se copian a publicaciones.

Las miniaturas tienen nombre comprensible y estado: pendiente, utilizable o rechazado. El docente confirma pertinencia, ausencia de información personal y descripción antes de incorporarlas. No se aceptan fotografías identificables de menores ni imágenes con diagnósticos o datos sensibles para estas pruebas.

### Generación y corrección

Antes de generar, el docente decide si quiere contenido textual, visual o mixto y selecciona los recursos permitidos. Gemini recibe solo el contexto educativo autorizado y un catálogo con claves locales, descripciones y dimensiones. Las referencias internas, propietarios y rutas del servidor no se envían como contexto educativo. La modalidad PDF de la SPEC 08 sigue disponible para interpretar el material.

El modelo puede proponer parámetros de fichas o usar claves del catálogo. No puede inventar archivos o referencias. El backend aporta los campos reservados de configuración y el manifiesto de imágenes desde datos confiables, manteniendo la separación establecida en `adaptation-v4`.

Se valida el contenido completo antes de crear un borrador utilizable. Una cantidad incompatible con sus posiciones, un recurso ajeno, una referencia inexistente o un límite excedido produce un error controlado. No se generan sustitutos para ocultar fallos ni se reparan soluciones automáticamente.

El docente puede corregir cualquier representación sin otra llamada al proveedor. Cambiar cantidad, posiciones, descripción, color, imagen o recorte incrementa la revisión e invalida la rúbrica anterior. La vista previa identifica los cambios pendientes y utiliza el contenido editado; generar de nuevo es otra acción explícita, con clave y cuotas existentes.

### Compatibilidad y revisión

El contrato textual `schema_version=1` continúa siendo válido. Se introduce `schema_version=2` para la estructura visual. Las actividades publicadas conservan su contenido, plantilla y archivos originales; no se migran sus resultados ni se agregan figuras por GET.

Un docente podrá crear una versión visual a partir de una actividad autorizada. Si la referencia está publicada, se crea otra copia en borrador. Si es un borrador, la incorporación se realiza con revisión optimista y confirmación explícita. Se conserva la procedencia y no se reinician ejecuciones por consultar una previsualización.

La revisión de versión 2 incluye claridad visual, conteo y orden de etapas, correspondencia con la fuente y descripción accesible. Se añaden los controles `visual_fidelity` y `visual_accessibility` a la rúbrica de esa versión; las rúbricas de versión 1 conservan sus campos. La publicación comprueba la revisión vigente y los hashes de todos los recursos utilizados.

La integridad estructural no demuestra que Gemini haya contado correctamente una imagen. El docente compara original, recurso y propuesta antes de aprobar. No se autoaprueba una figura porque pase el esquema.

## Recorrido y diseño docente

Se conserva la identidad visual y se aplica la guía local `frontend-design`. La zona principal será una mesa de preparación de material: herramientas de edición a la izquierda y una representación real del ejercicio a la derecha. La característica principal será el contenido educativo visible, con poco adorno y sin introducir animaciones decorativas.

Paleta base propuesta: `#EEF4F8` para el fondo, `#FFFFFF` para superficies, `#17334C` para texto, `#164F89` para acciones, `#B4C3D2` para separadores y `#A74800` para foco y avisos pertinentes. Las preferencias existentes de contraste y colores tienen prioridad; no se toma esta paleta como comprobación de contraste de todos los componentes.

Se mantiene la familia tipográfica accesible actual y sus alternativas configurables. Los tamaños y espacios usarán unidades relativas. Los textos y etiquetas se alinean a la izquierda; las figuras se centran dentro de su espacio sin alterar su distribución interna.

Materiales presenta originales y propuestas con estado, fecha y acción principal comprensibles. Se diferencian borrador, pendiente de generación, error y publicado mediante texto, además del color. Se eliminan botones repetidos sin una función distinta y se mantiene el acceso al material existente.

El asistente de preparación tiene seis pasos:

1. **Material:** elegir una fuente existente o cargar un Word/ZIP admitido, revisar texto/PDF y seleccionar imágenes.
2. **Actividad:** objetivo, nivel, uno de los cuatro formatos, apoyos y preferencia textual/visual.
3. **Generación:** resumen de lo que se enviará, botón explícito y estado de la solicitud. El simulador sigue identificado como ejemplo fijo.
4. **Edición:** ejercicios, soluciones privadas y recursos visuales, con vista previa del ejercicio seleccionado.
5. **Prueba:** recorrido como alumno, HTML/Godot, teclado, apoyos y comprobación de imágenes. No crea progreso estudiantil.
6. **Publicación:** portada, destinatarios, rúbrica de la revisión vigente y confirmación final por POST.

```text
Material → Actividad → Generación → Edición → Prueba → Publicación

┌────────────────────────────────┬──────────────────────────────┐
│ Configuración y correcciones   │ Así lo verá el alumno       │
│ Ejercicio seleccionado         │ Figura 1   Figura 2         │
│ Cantidad / forma / disposición  │    ●         ● ●           │
│ Texto y descripción accesible   │ Respuesta y apoyos          │
└────────────────────────────────┴──────────────────────────────┘
```

En móvil se presenta una columna: controles y acción «Ver vista previa» con regreso al ejercicio conservando el foco y los cambios. Las etapas de una secuencia se ajustan o apilan conservando su orden numerado. No se comprime el tablero hasta volverlo ilegible ni se fuerza desplazamiento horizontal de toda la página.

Los pasos muestran el estado actual mediante `aria-current="step"`. Guardar, continuar, generar y publicar son acciones diferentes. Avanzar no publica ni llama a Gemini. El guardado del trabajo educativo es explícito en el servidor; se informa de los cambios pendientes y los conflictos, sin prometer recuperación de modificaciones no guardadas.

Se conserva el mecanismo de sesión/CSRF y reautenticación de la misma cuenta. No se guardan archivos ni texto educativo en localStorage. Los tutoriales se actualizan al nuevo recorrido sin reiniciar la marca de bienvenida de las cuentas.

## Modelo de datos y contratos

### Preparación y recursos privados

Se incorporan las siguientes estructuras concretas en `adaptations/models.py`:

- `ActivityPreparation`: UUID, propietario, fuente protegida, configuración educativa acotada, claves de recursos seleccionados, paso actual, revisión, fechas y adaptación vinculada opcional. Almacena únicamente información educativa ya admitida por el proyecto. El primer guardado se realiza por POST, nunca al abrir una página.
- `AdaptationVisualAsset`: UUID, fuente protegida, propietario, origen `docx/upload/crop`, recurso padre protegido opcional, región y giro de procedencia, archivo PNG privado, SHA-256, dimensiones, tamaño y fecha. Los bytes y su procedencia son inmutables; un reemplazo crea otro recurso.
- `AdaptationVisualAttachment`: vínculo de adaptación con recurso protegido, clave local y hash esperado. La clave es única por adaptación y no es una ruta. Las publicaciones congelan sus asociaciones; en borradores se modifican bajo el bloqueo de revisión.

El almacenamiento usa `PrivateSourceStorage` o una extensión compatible fuera de medios y estáticos públicos. El servicio de creación deberá limpiar archivos ante fallos y rollback. Un recurso vinculado a una propuesta no se elimina aisladamente. Los candidatos no seleccionados podrán retirarse mediante una acción autorizada; la limpieza no rompe recursos compartidos o publicados. El trabajo de preparación sin propuestas podrá caducar a los 30 días de inactividad, sin eliminar su fuente original ni recursos referenciados.

### Contenido versión 2

Los campos y soluciones de los cuatro formatos se conservan. `Element` y `BaseItem` incorporan `visual` opcional. La raíz admite `worked_example_visual` opcional y un manifiesto `visual_assets` aportado por el servidor, con claves locales y hashes de los recursos efectivamente utilizados.

Ejemplo abreviado de representación de fichas:

```json
{
  "kind": "tokens",
  "count": 4,
  "shape": "circle",
  "layout": "grid",
  "rows": 2,
  "columns": 2,
  "fill": "#164F89",
  "description": "Fichas circulares distribuidas en una cuadrícula."
}
```

Una secuencia contiene `frames` ordenados con `label` y representación. Una imagen contiene `resource_key` y `description`. Las posiciones explícitas son pares de fila/columna enteros, con origen superior izquierdo. No hay comandos gráficos, texto HTML ni referencias ejecutables.

La validación pura comprueba estructura, límites, unicidad y referencias al manifiesto. Los servicios verifican también existencia, hash, procedencia y autorización en la base de datos. `input_snapshot` fija la versión de preparación, preferencia visual y recursos seleccionados con sus hashes. Cambiar cualquiera de ellos requiere otra solicitud de generación.

El manifiesto remoto de Gemini usa claves locales. Los campos privados de persistencia no se aceptan del modelo. La proyección estudiantil conserva la información visual necesaria y elimina soluciones, pistas aún no solicitadas y campos administrativos, como hace el evaluador actual con la información textual.

## HTML, Godot y seguridad de ejecución

Los dos reproductores implementarán los mismos parámetros y límites. HTML dibuja figuras a partir de datos validados mediante elementos gráficos creados por la aplicación; no inserta SVG o HTML recibido del usuario o del modelo. Godot dibuja los mismos elementos con el motor y utiliza texturas para los PNG autorizados.

Las imágenes se entregan mediante una vista que verifica cuenta activa, correo, rol, actividad, asignación y revisión. Un alumno no obtiene permiso sobre el Word original, la bandeja completa ni imágenes de otra actividad por conocer un identificador. Las respuestas privadas no se guardan en caché pública y los nombres de archivo no contienen soluciones.

El iframe conserva su origen aislado y no recibe `allow-same-origin`. Para mostrar recursos en Godot, la página contenedora carga los PNG autorizados y envía datos acotados al motor. No se habilita CORS público ni se exponen claves o URLs de almacenamiento. La transferencia verifica ventana, nonce, identificador de recurso, hash y límites; admite solo imágenes referidas por el manifiesto del ejercicio actual.

Los bytes de imágenes no se añaden a los mensajes de respuesta del alumno. El límite y estructura actuales de las selecciones siguen vigentes. Se define un canal de recursos versionado y separado de las respuestas, con mensajes de como máximo 800 KiB y presupuesto de 4 MiB por ejercicio cargado. Un exceso se informa antes de la publicación y se pide reducir los recursos. No se registran payloads binarios en logs.

Se añade una versión controlada de la plantilla Godot compatible con versión 2, inicialmente `1.1.0`, sin sobrescribir `1.0.2`. El protocolo se negocia según la plantilla fijada por el servidor, no por una preferencia del navegador. Una plantilla antigua no puede publicar contenido visual como si lo soportara. Se mantienen las versiones anteriores para ejecuciones existentes.

La carga es por ejercicio, sin iniciar WASM automáticamente ni precargar todas las imágenes de la actividad. Se muestran estado y reintento ante fallo. Si falta una representación necesaria, no se sustituye silenciosamente por una actividad sin figuras ni se habilita una respuesta basada en contenido incompleto.

## Accesibilidad y conservación del progreso

- Texto normal con contraste objetivo mínimo 4,5:1 y componentes gráficos necesarios con al menos 3:1 respecto a su entorno, aplicando las excepciones pertinentes y comprobación de cada caso.
- Cantidad, categoría y selección no dependen solo del color. Si el color es el objetivo pedagógico, se revisa su alternativa sin eliminar esa información al activar preferencias.
- Foco visible, nombres comprensibles, orden lógico y controles de al menos 44 × 44 píxeles en las pantallas modificadas.
- Ampliación de una imagen o figura mediante un control accesible, cierre con Escape y devolución del foco. Se respeta la prioridad del lector y tutorial existentes.
- Lectura opcional de instrucciones y descripciones mediante el servicio de voz actual, sin reproducir voz o animaciones inesperadas.
- Alternativa textual revisada disponible para recursos visuales; no se usan descripciones que revelen soluciones ocultas.
- Los cambios visuales de presentación no modifican respuestas correctas, progreso ni estado de pistas. Se mantienen UUID idempotentes, evaluación del servidor, retención y el umbral de tres errores.
- Se conservan unidad evaluable e identificadores. Las nuevas publicaciones tienen su propia revisión/hash y no alteran ejecuciones anteriores.
- Los informes conservan sus métricas y revisión. No se envían imágenes binarias ni se agregan eventos de seguimiento visual al análisis por este cambio.

Las auditorías DOM y las pruebas con Godot se registran por separado. PIE, lector real y dispositivos físicos mantienen sus validaciones específicas; las capturas o una puntuación automática no acreditan conformidad integral.

## Archivos previstos

- Contrato y preparación: `adaptations/schemas.py`, `adaptations/visual_schemas.py`, modelos y migraciones; `services/gemini.py`, `services/generation.py`, `services/editing.py`, `services/evaluation.py` y `services/publishing.py`.
- Recursos: nuevos `services/visual_assets.py`, `services/docx_images.py`, `services/visual_manifest.py`, vistas autorizadas, rutas y reglas de limpieza.
- Recorrido: nuevos `wizard.py`, `wizard_forms.py`, plantillas `templates/adaptations/wizard/` y recursos estáticos `wizard.css`, `wizard.js`, `visual-editor.js` y `visual-renderer.js`.
- Integración docente: `views.py`, `editor_forms.py`, páginas actuales de materiales/carga/fuente/editor/revisión y `accounts/tutorials.py`. Sus enlaces existentes continúan siendo utilizables.
- Estudiante: `templates/adaptations/preview.html`, `adaptations/static/adaptations/preview.js`, `learning/runtime.py` y `learning/static/learning/player.js`.
- Godot: `controller.gd`, nuevas escenas o controles de recursos visuales, `bridge.js`, protocolo y `build.py`; registro `templates.json` con artefactos versionados y hashes.
- Pruebas y documentación: contratos, recursos, permisos, concurrencia, editor, publicación, ejecución HTML/Godot, fixtures de los cuatro formatos y guía de validación de esta SPEC.

## Plan de implementación

1. Preparar fixtures de versión 1 y de los cuatro formatos visuales, incluyendo secuencias del Word de referencia. Añadir pruebas que documenten la compatibilidad esperada antes de modificar contratos.
2. Incorporar la unión de contratos 1/2 y las representaciones de fichas y secuencias con límites y validación de coordenadas.
3. Añadir referencias de imágenes y manifiesto de versión 2, sin exponer rutas ni soluciones en la proyección estudiantil.
4. Crear modelos/migraciones de recursos privados, asociaciones y protección de archivos, con pruebas de rollback y borrado.
5. Implementar carga y normalización de imágenes rasterizadas, con errores controlados para tipo, dimensiones, tamaño y metadatos.
6. Incorporar la inspección acotada de imágenes incrustadas en el Word y su bandeja de selección, sin alterar originales ni consultar enlaces externos.
7. Añadir giro/recorte autorizado y descripción de recursos como operaciones que crean derivados nuevos.
8. Incorporar la preparación persistida y su guardado explícito, revisión optimista y claves de solicitud; mantener los flujos existentes mientras el recorrido nuevo se desarrolla.
9. Integrar el catálogo permitido y las figuras en el proveedor simulado y Gemini, conservando configuración reservada, cuotas y validación canónica.
10. Implementar el dibujado compartido HTML de fichas, posiciones y secuencias, con fixtures de conteo y orden.
11. Añadir imágenes autorizadas y ampliación accesible a ese dibujado, con estados de carga y error.
12. Integrar la presentación visual en relacionar y clasificar, manteniendo controles por teclado y todos los destinos necesarios visibles.
13. Integrarla en elegir y ordenar, con respuestas por identificadores y alternativa al arrastre.
14. Añadir el editor docente de representaciones, soluciones y descripciones, con vista previa inmediata sin llamadas al proveedor.
15. Incorporar la creación explícita de versiones visuales desde borradores o publicaciones, con revisión y procedencia conservadas.
16. Implementar el canal acotado de recursos del iframe y los controles de fichas e imágenes en Godot, sin ampliar su origen o acceso a red.
17. Añadir equivalencia de los cuatro formatos al motor, con pruebas reales de escena y de mensajes inválidos.
18. Construir y registrar la plantilla Godot nueva con hashes, sin sobrescribir artefactos antiguos. Verificar importación y ejecución real de sus cuatro formatos.
19. Extender publicación y rúbrica según versión, comprobando revisión, hashes, asociaciones y compatibilidad de plantilla antes de activar una copia.
20. Rediseñar Materiales y los pasos Material/Actividad del asistente, preservando accesibilidad, preferencias y accesos existentes.
21. Integrar Generación/Edición con resumen del envío, estado idempotente, guardado y gestión de errores sin pérdida silenciosa de contenido.
22. Integrar Prueba/Publicación con vista real del alumno, HTML/Godot y confirmación diferenciada de aprobación/publicación.
23. Actualizar tutoriales, ayuda y navegación del recorrido. Revisar móvil, ampliación de texto y controles de foco con fixtures de imágenes y figuras reales.
24. Incorporar la limpieza de preparaciones caducadas y candidatos sin referencias, con consulta previa y preservación de originales/publicaciones.
25. Registrar las comprobaciones de seguridad, contratos y regresión, además del recorrido completo de revisión con el Word de referencia y los cuatro formatos. Separar pruebas simuladas, llamadas reales y pendientes pedagógicos.
26. Entregar el recorrido documentado y ejemplos reproducibles, y dejar la versión visual del material de referencia como borrador para revisión del docente. No publicar ni cambiar la actividad actual sin la acción correspondiente del usuario.

Se podrá usar una configuración temporal de activación para integrar estos incrementos sin exponer pantallas incompletas. Desactivar la creación visual no debe inutilizar actividades ya publicadas. Cada incremento mantendrá disponible el flujo textual hasta habilitar su sustituto verificado.

## Criterios de aceptación

- [x] Una actividad de cada formato puede mostrar un recurso en la consigna y recursos en sus elementos/opciones/categorías según corresponda, tanto en HTML como en Godot.
- [x] Las cuatro parejas del ejemplo de referencia muestran figuras observables y no solo rótulos como «1, 2 y 3 fichas».
- [x] El ejemplo de prueba de la secuencia 17 dibuja ocho fichas en la tercera etapa, sin rellenar automáticamente el centro y convertirlas en nueve.
- [x] Los conteos, posiciones y orden de una misma configuración coinciden en ambos reproductores; corregirlos en el editor actualiza la vista sin llamar a Gemini.
- [x] Se rechazan posiciones duplicadas/fuera de rango, cantidades incompatibles, secuencias anidadas y límites excedidos sin guardar una propuesta utilizable ni alterar soluciones.
- [x] Se pueden seleccionar imágenes internas rasterizadas de un Word y subir imágenes válidas, girarlas, recortarlas y describirlas sin modificar los originales.
- [x] Archivos activos, falsos tipos, bombas de descompresión/imagen, recursos externos y recortes fuera de límites se rechazan con errores comprensibles y sin archivos huérfanos.
- [x] Gemini solo utiliza recursos seleccionados y autorizados; una referencia inventada o ajena no llega a publicarse.
- [x] Un estudiante asignado puede ver las imágenes de la revisión publicada, pero no el Word original, recursos no utilizados, otras actividades ni borradores docentes.
- [x] Los mensajes del iframe rechazan ventana/nonce/tipo/hash/recurso/tamaño inválidos y no requieren `allow-same-origin` ni CORS público.
- [x] Las imágenes necesarias tienen alternativa revisable y ampliación por teclado; categorías, selección y conteos no dependen exclusivamente del color.
- [x] Los cuatro formatos se completan mediante teclado; ordenar no obliga a arrastrar y no se depende de imágenes dentro de opciones nativas que no puedan mostrarlas.
- [x] El recorrido muestra sus seis pasos, permite guardar y volver sin una llamada a IA implícita, y presenta conflictos de revisión sin sobrescribir cambios.
- [x] Materiales, carga/revisión, editor, previsualización y publicación comparten la nueva jerarquía visual y respetan preferencias, foco y estados de error/carga.
- [x] A 320 y 390 píxeles, con texto ampliado y alto contraste, no hay desplazamiento horizontal de toda la página, pérdida de controles ni figuras recortadas sin alternativa de ampliación.
- [x] Cambiar un recurso, descripción o representación invalida la revisión anterior. La publicación de versión 2 exige además los controles visuales y la plantilla compatible.
- [x] Las actividades textuales y sus publicaciones, hashes, resultados y plantillas previas siguen funcionando sin migración destructiva.
- [x] La vista previa docente no registra progreso estudiantil; evaluación, eventos idempotentes, informes y pistas tras tres fallos conservan su comportamiento.
- [x] Fallar la carga de una figura necesaria informa y ofrece reintento; no se presenta el ejercicio como completo sin ese contenido.
- [x] Queda registrada una prueba real del Word de referencia, una generación con figuras estructuradas y la ejecución HTML/Godot de los cuatro formatos, distinguiendo revisión técnica de aprobación pedagógica.
- [x] Se entrega un borrador visual revisable del material de referencia sin modificar una publicación anterior ni publicarlo automáticamente.

## Decisiones tomadas y alternativas descartadas

- **Dibujo estructurado:** permite contar y editar fichas con resultados reproducibles y sin contratar otra IA. No se aceptan comandos de dibujo libres.
- **Imágenes seleccionadas:** permiten conservar figuras difíciles de reconstruir y evitan convertir cada imagen del documento en material estudiantil sin revisión.
- **Contrato versión 2:** mantiene los datos de versión 1 y permite validar el contenido nuevo sin interpretar claves visuales desconocidas como si fueran texto antiguo.
- **Servidor y revisión humana:** conserva configuración, manifiestos, permisos y soluciones; el modelo no decide acceso ni aprobación.
- **Un recorrido por pasos:** responde a la elección del usuario y conecta preparación, edición y publicación. El área de mayor protagonismo será la vista del ejercicio, no un panel decorativo de estadísticas.
- **HTML y Godot en el mismo alcance:** se evita que el recurso desaparezca al alternar de modo. La exportación del motor sigue siendo controlada y versionada.
- **Sin migración automática del material actual:** el nuevo borrador se prepara mediante una acción explícita y conserva la publicación anterior si existe.
- **N-capas:** los servicios de validación y archivos siguen en Django, los datos en PostgreSQL y almacenamiento privado, y los clientes consumen presentaciones autorizadas. No se crean microservicios.

## Riesgos y comprobaciones pendientes

El modelo puede reconstruir mal una figura o interpretar incorrectamente su crecimiento. El esquema comprueba coherencia interna, no fidelidad pedagógica de una imagen. La comparación docente con la fuente y los conteos visibles en el editor son obligatorias.

Una imagen extraída del Word puede ser un tablero entero, estar girada o contener texto pequeño. La selección, giro, recorte y ampliación permiten preparar un recurso legible; los recursos que no lo sean deben reemplazarse antes de aprobar.

Descripciones que resuelvan la pregunta, versiones de alto contraste que alteren una clasificación por color y diferencias entre Canvas y DOM necesitan revisión contextual. Las preferencias no deben borrar información pedagógica.

Imágenes y mensajes grandes pueden afectar equipos modestos. Se aplican presupuestos, carga por ejercicio y alternativa HTML; se registrarán mediciones de las pantallas modificadas sin afirmar metas de rendimiento alcanzadas sin evidencia.

Los cambios de sesión, permisos o revisión se validan nuevamente al guardar, generar, descargar y publicar. No puede garantizarse retirar de la memoria de un navegador una imagen que ya recibió legítimamente; se impide seguir obteniendo contenido o enviando respuestas sin autorización vigente.

## Lo que no se hará en esta SPEC

No se añadirá chat, generación de imágenes de pago, un editor gráfico libre, acceso público a recursos privados ni publicación automática. No se sustituirá la validación docente por la aprobación del modelo. No se rediseñarán otras áreas del producto ni se declarará autorización de uso de Gemini con menores.

El usuario autorizó continuar con la implementación el 14 de diciembre de 2026. Los pasos 1 a 26 quedaron implementados y comprobados técnicamente ese día. El [registro de validación](../docs/spec-09-validacion.md) distingue pruebas automatizadas, recorridos de navegador, generación real y pendientes de la contraparte. Las comprobaciones técnicas no sustituyen la revisión pedagógica ni acreditan accesibilidad integral o uso del proveedor con menores.
