# SPEC 09 — Registro de implementación y validación

Fecha: 14 de diciembre de 2026. Rama: `codex/spec-09-actividades-visuales-y-creacion-guiada`.

## Resultado funcional

Los cuatro formatos admiten fichas, secuencias y referencias a imágenes privadas. El contrato textual de versión 1 sigue disponible; la versión 2 añade representaciones estructuradas y un manifiesto de imágenes. No se reinterpretan ni modifican publicaciones anteriores al consultarlas.

El recorrido docente muestra Material, Actividad, Generación, Edición, Prueba y Publicación. Los guardados y la generación son explícitos. El editor permite cambiar cantidades, formas, colores, distribución por celdas, etapas y descripciones, y ver el resultado sin otra llamada a Gemini. En pantallas amplias la vista previa aparece al lado; en móvil se accede mediante enlaces entre edición y previsualización.

La publicación visual exige los cuatro controles anteriores y dos adicionales: fidelidad de las figuras y accesibilidad visual. El servidor verifica revisión, asociaciones, archivos y plantilla compatible antes de activar la copia.

## Material de referencia conservado

Se creó otro borrador visual de «Quema de secuencias», sin modificar ni publicar la actividad anterior:

- Borrador: `f684546c-d611-4608-9cc0-4d83a190c3c7`, revisión 4 al terminar la preparación.
- Fuente original: `b3ce176c-7338-49ee-a0b9-15e207549926`.
- Plantilla: `1.1.3`.
- Vista docente: `/activities/adaptations/drafts/f684546c-d611-4608-9cc0-4d83a190c3c7/preview/`.
- Editor: `/activities/adaptations/drafts/f684546c-d611-4608-9cc0-4d83a190c3c7/edit/`.

Las cuatro parejas muestran etapas de 1–2–3 fichas en fila, 4–7–10 en Y, 4–8–12 en cruz sin centro y 6–11–16 en estrella. Se comprobaron los doce conteos del SVG en el navegador. La cruz mantiene el centro vacío. Una copia temporal del mismo contenido permitió revisar HTML y Godot con una cuenta ficticia, sin usar ni reiniciar el tutorial de la cuenta de demostración.

Este borrador requiere comparación y aprobación del docente. La geometría fue preparada como referencia revisable; no demuestra reconstrucción automática exacta de cualquier Word ni validación del equipo PIE.

## Archivos e imágenes

Se aplicaron `adaptations.0007_visual_assets_and_preparation` y `0008_unique_visual_preparation`. Los originales y derivados permanecen privados e inmutables. Una actividad utiliza únicamente las imágenes de su manifiesto y revisión.

Las cargas admiten PNG, JPEG y WebP estáticos, hasta 5 MiB, 4.096 píxeles por lado y 16 megapíxeles. Se aplica orientación, se recodifica sin metadatos y se limita el PNG a 1.024 píxeles por lado y 512 KiB. El recorte y giro crean otro recurso. Se limita cada fuente a 40 candidatos y 20 MiB; cada actividad, a 20 imágenes, y cada ejercicio, a 8 imágenes y 4 MiB en el canal del motor.

La extracción utiliza relaciones internas de Word y XML seguro; no consulta enlaces externos. SVG, WMF, EMF, objetos activos y medios inválidos no se convierten en recursos estudiantiles. En el navegador se verificó extracción de una imagen rasterizada de un Word ficticio, giro de 90 grados, recorte, descripción y selección, conservando el original. Se corrigió una importación incorrecta del lector XML encontrada durante esa prueba y se añadió cobertura de extracción e idempotencia.

## Generación y compatibilidad

El prompt es `adaptation-v5`. El proveedor propone datos gráficos y claves del catálogo autorizado; el servidor reconstruye el manifiesto y los campos reservados. La validación canónica conserva los límites locales. Una referencia inventada o una figura incoherente no se materializa como propuesta válida.

La prueba real con `gemini-3.5-flash` utilizó exclusivamente contenido ficticio y una cuenta adulta de pruebas. Produjo un borrador válido de versión 2 del formato elegir; el proveedor reportó 881 tokens de entrada y 594 de salida. No se enviaron datos de estudiantes ni se habilitó un chat. Esta prueba no acredita resultados reales del proveedor en los otros tres formatos: estos se comprobaron con simulación explícita y validación local.

El ejemplo simulado permanece identificado como fijo; sirve para probar el recorrido y no adapta semánticamente el documento. Cambiar figuras en el editor no llama al proveedor.

## Godot y navegador

Se registró la exportación visual `1.1.3`, con `visual_protocol=1`. La versión textual predeterminada permanece en `1.0.2`. No se sobrescribieron los artefactos anteriores. Los intentos intermedios 1.1.0–1.1.2 se conservaron como registros inmutables; el selector visual apunta a 1.1.3.

El build ejecuta las pruebas nativas de interacción y `test_visuals.gd`, que carga ambos scripts visuales y comprueba posiciones, secuencias y seguimiento del foco. Después exporta, calcula hashes e importa los cuatro paquetes de ejemplo. Se corrigió un error de tipos de GDScript que la primera exportación no había detectado, ampliando esa comprobación del build. También se activó el seguimiento del foco para que los controles fuera del recuadro se desplacen al navegar por teclado.

El padre obtiene únicamente los recursos autorizados del ejercicio y verifica tamaño y SHA-256 antes de enviarlos por un mensaje acotado. El canal verifica ventana, nonce, tipo, versión y estructura. El iframe conserva `sandbox="allow-scripts allow-pointer-lock"`, sin `allow-same-origin`; las imágenes privadas no se hicieron públicas ni se habilitó CORS para ellas.

Se ejecutaron los cuatro formatos con fichas e imágenes, tanto en HTML como en Godot. En Godot se enviaron respuestas correctas por teclado: selección de grupos en relacionar/clasificar, opción en elegir y botones de movimiento en ordenar. La comprobación se realizó en el servidor. La cuenta ficticia acumuló 10 eventos durante el recorrido; las vistas previas docentes no crean ejecuciones estudiantiles.

También se comprobó una publicación ficticia desde el navegador: configuración, simulación, edición de una cuadrícula de ocho fichas con centro vacío, guardado, portada, destinatario ficticio y los seis controles. Luego se creó otra versión editable de esa publicación. Es una prueba técnica del flujo, no una aprobación pedagógica de contenido real.

## Accesibilidad y presentación

Se comprobaron la ampliación HTML mediante teclado, cierre con Escape y retorno del foco, etiquetas de los controles, edición de celdas con Espacio y ordenación sin arrastrar. Las figuras conservan descripción y forma; las categorías conservan su nombre textual.

En anchuras emuladas de 320 y 390 píxeles se comprobó el editor con texto al 300 % y alto contraste. Tras corregir el ancho de la columna de previsualización, el documento midió respectivamente 305/305 y 375/375 píxeles de ancho visible/desplazable: sin desbordamiento horizontal de toda la página. La cuadrícula de celdas conserva su propio desplazamiento. El reproductor HTML también se comprobó a 320 píxeles con texto al 300 %.

Quedan para la contraparte la evaluación pedagógica, las descripciones equivalentes según cada objetivo, pruebas con lectores de pantalla, dispositivos físicos y usabilidad infantil. El Canvas no expone controles semánticos equivalentes a un formulario HTML; este sigue siendo la opción inicial. No se declara conformidad integral con WCAG ni autorización de Gemini para uso real con menores.

## Pruebas automatizadas

- Suite completa: **581 pruebas correctas** en PostgreSQL, después de integrar generación y publicación visuales.
- Comprobación posterior de los módulos de imágenes, generación y publicación: **48 pruebas correctas**, incluido el rechazo de una vinculación de preparación cambiada concurrentemente. Después pasaron las **9 pruebas de recursos visuales**, incluida la limpieza con consulta previa y preservación de recursos seleccionados/originales.
- JavaScript: **12 archivos de prueba correctos**, más **23 comprobaciones del protocolo**.
- Ayuda y accesibilidad del sitio: **8 pruebas correctas** después de documentar el uso de figuras y el recorrido docente.
- Django, sincronización de migraciones y dependencias: sin problemas. `git diff --check` sin errores de formato; Git avisa de conversiones locales LF/CRLF.

Las pruebas cubren contratos 1/2, soluciones privadas, conteos y posiciones inválidos, imágenes privadas/inmutables, integridad, autorización por fuente/asignación/revisión, limpieza ante fallo de persistencia, extracción de Word, cuotas/generación y publicación con plantilla y seis controles. La suite previa incluye eventos, informes y pistas tras tres fallos.

## Operación y limpieza

Para preparar una instalación nueva, aplicar migraciones y construir la plantilla con la herramienta oficial fijada en el README de Godot. Los binarios privados no viajan en Git. No sustituir hashes para aceptar una exportación diferente.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe godot/adaptive-activities/build.py
.\.venv\Scripts\python.exe manage.py purge_visual_preparations
```

La última orden es de consulta. `--apply` retira preparaciones sin borrador y candidatos sin referencias de más de 30 días, con un límite de 1.000 candidatos por ejecución. Conserva imágenes seleccionadas, recursos vinculados, originales y publicaciones. En un despliegue debe programarse su ejecución; no se instaló una tarea automática del sistema operativo.

Las cuentas, publicaciones, ejecuciones y archivos usados para las comprobaciones ficticias se retiran al cerrar las pruebas. Se conserva el Word del usuario y el nuevo borrador visual para su revisión. Los cambios permanecen locales, sin commits ni envío a GitHub.
