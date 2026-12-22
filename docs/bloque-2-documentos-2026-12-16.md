# Bloque 2 — Carga y preparación de documentos

Fecha: 16 de diciembre de 2026. Solicitud: probar el bloque de documentos y corregir sus errores. Se conservaron los cambios locales anteriores; sin commit, push ni merge.

## Alcance y entorno

La carga actual admite Word `.docx` de hasta 10 MiB y ZIP adaptables de hasta 150 MiB. **No existe carga directa de PDF**: el PDF disponible para adaptación se prepara a partir del Word, mediante LibreOffice en Docker. Probar el rechazo de un PDF cargado directamente no equivale a implementar esa función.

Se utilizó PostgreSQL con las bases exclusivas `qa_block2_20261216` para el recorrido HTTP y `test_qa_block2_20261216` para las pruebas automatizadas. Tres cuentas ficticias separaron docente propietario, otro docente y estudiante. Los originales y derivados de QA se almacenaron aparte, dentro de `private/`. Las solicitudes HTTP comprobaron sesión y CSRF; no se utilizó el navegador en esta pasada.

Docker Desktop estaba detenido y se inició para probar conversiones reales con la imagen ya configurada e inmutable. Se conservaron el aislamiento de red, usuario sin privilegios, sistema de archivos de solo lectura y límites del conversor. No se descargó otra imagen ni se modificó `.env`. Gemini quedó deshabilitado en la configuración QA y no se enviaron correos. No se modificaron cuentas, materiales ni sesiones habituales.

## Fallos reproducidos y corregidos

1. **Pérdida de texto en tablas anidadas.** La extracción omitía una tabla situada dentro de una celda: `Antes / Rojo–Azul / Después` quedaba como `Antes / Después`. Ahora conserva el contenido y su orden, avisa que se simplificó la distribución y permite revisar el PDF antes de adaptar. Se mantiene la confirmación docente si se elige describir la distribución en texto.
2. **Error interno con XML excesivamente profundo.** Un DOCX construido con 1.200 niveles internos producía `RecursionError`, sin el mensaje de validación esperado. Ahora se comprueba la profundidad sin recursión, con un máximo de 128 niveles, antes de extraer contenido. El formulario explica que hay que simplificar el Word y no crea una fuente ni archivos huérfanos.

Se incorporaron tres pruebas permanentes en `adaptations/tests/test_docx_import.py`: conservación de tablas anidadas, rechazo de profundidad excesiva y manejo de compresión no soportada. Esta última ya se rechazaba correctamente; no requirió cambio del lector ZIP. Las dos primeras reprodujeron los fallos antes de la corrección y pasaron después.

## Matriz observada: 39 casos de documentos

| Grupo | Casos y resultado |
| --- | --- |
| Word con texto | Acentos y signos en español, párrafos intercalados con tablas, tablas anidadas y celdas combinadas: carga y revisión correctas. |
| Imágenes | Word mixto y Word que contiene únicamente una imagen escaneada: aceptados como material visual. Se extrajo una imagen de cada uno y se creó un recurso privado con descripción accesible. El modo texto exigió confirmar la descripción. |
| Longitud textual | 30.000 caracteres aceptados; 30.001 rechazados con mensaje y sin archivos nuevos. |
| Tamaño Word | Un DOCX estructuralmente válido de exactamente 10 MiB se aceptó; otro de 10 MiB más un byte se rechazó. También se rechazó una carga mayor al límite. |
| Archivos inválidos | Word vacío, contenedor dañado, PDF renombrado como Word, macros, XML con DTD y profundidad excesiva: rechazados sin crear fuentes ni archivos. |
| Enlaces externos | Word aceptado con advertencia de que los recursos externos no se consultaron. El conversor mantuvo la red deshabilitada. |
| PDF cargado directamente | Rechazado con el mensaje de formatos permitidos, sin crear una fuente. |
| Word real | `quema-de-secuencias-con-descripcion.docx`: carga correcta, 18.388 caracteres extraídos y detección de material visual. Se utilizó una copia privada de QA. |
| Conversiones reales | Siete solicitudes: tabla simple, tabla anidada, Word mixto, escaneo, 20 páginas, 21 páginas y Word real. Seis derivados correctos; el de 21 páginas se rechazó sin truncarlo ni alterar el original. |
| PDF válidos | Validación de PDF sintéticos de 1 y 20 páginas. |
| PDF inválidos | Rechazo de cero páginas, 21 páginas, archivo vacío, archivo corrupto, tamaño mayor de 10 MiB, cifrado, anotaciones y JavaScript. |

El total comprende **22 cargas HTTP, 7 conversiones reales y 10 casos del validador PDF**. Los rechazos previstos son resultados correctos, no errores pendientes.

## Resultado del Word real y protección de archivos

El Word real produjo un PDF privado de **15 páginas y 1.019.848 bytes**, con imágenes en las 15 páginas. El lector extrajo 17.830 caracteres del PDF; esta cifra es distinta de la extracción OOXML y no acredita equivalencia semántica completa ni OCR. La tabla anidada ficticia conservó sus cuatro textos tanto en la extracción como en el PDF.

Cada derivado correcto se descargó por la ruta autenticada con `Content-Disposition: attachment`. Otro docente obtuvo 404 y el alumno 403. La selección revisada del PDF fijó su identificador y SHA-256, y el servicio de generación recuperó exactamente esos bytes. Repetir la solicitud de preparación devolvió la misma representación. Se comprobaron los hashes de los doce originales aceptados al terminar y la coincidencia del original real con su copia de QA. No se crearon solicitudes a Gemini.

El escaneo produjo un PDF con imagen y cero caracteres extraídos. Esto verifica su conservación visual; **no se implementó OCR** y no demuestra que Gemini interprete correctamente la imagen. La adaptación semántica y la revisión pedagógica del contenido corresponden al siguiente bloque.

## Verificación automatizada y cierre

Pasaron 18 pruebas iniciales de inspección y validación PDF, y después 41 pruebas enfocadas de carga Word, preparación y recursos visuales. La suite completa pasó **673 pruebas en PostgreSQL en 310,258 segundos**, incluidas las tres nuevas. No hubo cambios en JavaScript; no se repitió su suite, que había pasado en el bloque 1.

Las comprobaciones de Django, dependencias y migraciones no detectaron problemas ni cambios de esquema. La comprobación de migraciones se repitió con acceso a PostgreSQL después de que la primera ejecución restringida advirtiera un tiempo de conexión agotado. `git diff --check` no detectó errores.

Se comprobó que las siete conversiones no dejaron contenedores temporales. Se verificaron las tres cuentas ficticias, doce originales y siete representaciones antes de retirar únicamente la base QA y su directorio de archivos, cuyo destino absoluto se validó dentro de `private/`. Django retiró la base automática al terminar. Se conservó el registro saneado en `private/qa-block2-20261216-evidence.json`. No se inició ningún servidor web de QA. Docker Desktop quedó disponible para las próximas pruebas.

Límites: no se acredita soporte para `.doc`, carga directa de PDF, OCR, interpretación de todos los ejercicios de un documento por Gemini, calidad pedagógica ni accesibilidad completa.
