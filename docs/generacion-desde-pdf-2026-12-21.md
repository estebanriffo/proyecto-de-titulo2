# Generación real desde el PDF completo

Seguimiento posterior: el [recorrido de publicación y resolución de este borrador](recorrido-pdf-real-2026-12-22.md) comprobó la copia en QA, el curso, HTML/Godot, pistas y progreso. La interpretación del nuevo informe quedó pendiente tras tres respuestas HTTP 503; las métricas permanecen disponibles.

Seguimiento del 21 de diciembre de 2026 (UTC) a la [prueba de invitación y PDF](pruebas-invitacion-real-y-pdf-2026-12-20.md). Validación local autorizada con adultos, sin datos de menores. Base y almacenamiento QA separados de la plataforma habitual; `.env`, contraseñas y permisos habituales sin cambios.

## Resultado comprobado

Gemini produjo un borrador válido de dos ejercicios «Elegir» a partir del PDF completo de **15 páginas y 1.019.848 bytes** convertido previamente desde `quema-de-secuencias-con-descripcion.docx`. Se comprobó que los bytes adjuntos al SDK coincidían con el hash del PDF revisado. El Word original y su copia privada conservan sus hashes.

Se mantuvieron el modelo configurado `gemini-3.5-flash`, perfil `minimal` en QA, salida estructurada, herramientas deshabilitadas y un intento del SDK. El formulario identificaba las secuencias 2 y 14 y el objetivo, sin transcribir sus cantidades. No se usó simulación ni se sustituyó el PDF por texto durante estas solicitudes.

| Solicitud de esta continuación | Resultado | Duración |
| --- | --- | --- |
| 1 | HTTP 503; el mensaje del proveedor indicaba alta demanda. Sin propuesta. | 4,254 s |
| 2, explícita | Borrador válido, dos ejercicios y ejemplo visual. | 41,525 s |

La respuesta válida informó **9.568 tokens de entrada y 1.927 de salida**. Se detuvieron las llamadas al obtener el resultado; no se utilizó la tercera solicitud prevista como límite de la tanda. Las tres solicitudes anteriores y sus errores permanecen documentados como resultados anteriores, sin reinterpretar sus causas.

Esta continuación se limitó a tres solicitudes adicionales con el mismo docente ficticio. La configuración exclusiva del diagnóstico permitió seis solicitudes acumuladas; finalmente se hicieron cinco en total, incluidas las tres anteriores. No se modificaron la cuota del proveedor, `.env` ni la configuración de la plataforma habitual.

## Comparación independiente con el material

Se revisaron la imagen del tablero orientado y las descripciones del anexo en las páginas 10, 11 y 14. La comprobación del borrador utilizó esos datos como referencia, además del contrato educativo estricto.

| Ejercicio | Figuras mostradas | Distribución conservada | Siguiente cantidad según la regla del anexo |
| --- | --- | --- | --- |
| Secuencia 2 | 1, 2 y 3 fichas circulares | Una fila; 1, 2 y 3 columnas | 4 |
| Secuencia 14 | 2, 4 y 6 fichas circulares | Dos filas; 1, 2 y 3 columnas | 8 |

Cada ejercicio contiene tres figuras observadas, alternativas numéricas distintas y una sola solución correcta. La figura futura no está dibujada en el ejercicio. Se revisaron consignas, descripciones y pistas: orientan sobre el crecimiento sin dar explícitamente la cantidad futura. El ejemplo usa la secuencia distinta 4–6–8 y explica el siguiente total 10. Su pertinencia para niños de 6–8 años requiere revisión docente/PIE.

El anexo contiene tanto imágenes como descripciones textuales. Este resultado demuestra el envío y uso del documento PDF completo; no acredita por separado interpretación de imágenes sin texto, OCR ni adaptación de las veinte secuencias. Tres figuras aisladas tampoco determinan una única regla matemática: aquí se utilizó la interpretación documentada en el anexo.

## Recorrido y protecciones

Con el borrador real, las comprobaciones HTTP autenticadas y con CSRF activo confirmaron:

- Previsualización de ambos ejercicios, editor y formulario de publicación: 200.
- Respuestas correctas aceptadas, incorrectas evaluadas como tales y opciones ajenas rechazadas.
- Pistas disponibles por su ruta autorizada, sin incluirlas anticipadamente en el paquete público.
- Paquete de presentación sin campos de solución ni retroalimentación privada antes de responder.
- Entrada del motor Godot disponible, conservando el aislamiento del iframe.
- Acceso del otro profesor rechazado con 404.
- Reconsultar la solicitud satisfactoria no llama nuevamente al proveedor ni crea otro borrador.

El renderizador HTML real se ejecutó con los paquetes de ambos ejercicios: dibujó exactamente 1–2–3 y 2–4–6 círculos, mantuvo filas/columnas y las descripciones accesibles. Esta comprobación del renderizador y del punto de entrada no se presenta como una nueva prueba visual interactiva dentro de Godot o una auditoría de accesibilidad.

La previsualización no modificó contenido ni creó ejecuciones o eventos estudiantiles. No se aprobó la rúbrica ni se publicó una actividad. El borrador queda privado bajo el docente ficticio propietario del material; la cuenta docente del usuario conserva el aislamiento respecto de ese material.

## Corrección aplicada

El adaptador agrupaba HTTP 503 con los errores genéricos del proveedor. Ahora guarda el código seguro `provider_temporarily_unavailable` y muestra un aviso específico: Gemini no pudo atender temporalmente la solicitud; esperar unos minutos antes de preparar un reintento explícito. La respuesta cruda no se muestra ni se almacena.

Se mantienen diferenciados 429 (límite del proveedor), 408/504 (espera agotada) y otros errores. No se añadieron reintentos automáticos, cambios de modelo, relajación del esquema ni publicación automática. La regresión de API comprueba conservación del material, ausencia de contenido/publicación tras el fallo y una sola llamada al reenviar la misma clave.

La sobrecarga corresponde al servicio externo. La corrección mejora su identificación y manejo; no elimina los errores temporales de Gemini ni garantiza que toda generación futura sea válida.

## Verificación técnica y conservación

Pasaron 34 pruebas enfocadas de generación y proveedor de informes, incluidas clasificación de errores y la nueva regresión de API. Pasaron las comprobaciones JavaScript de generación, figuras y de los paquetes reales, además de `manage.py check` y `git diff --check`.

La pasada completa final terminó con **705 pruebas Django/PostgreSQL correctas en 305,105 segundos**, sin correo ni llamadas reales a Gemini desde el ejecutor. Se utilizó una base temporal propia, retirada al finalizar. La primera ejecución interrumpida no cuenta como aprobada; se comprobó la ausencia de otro ejecutor antes de repetirla y recrear su base residual.

Se conserva el servidor QA en `http://localhost:8001`, con cuentas, sesión del usuario, material, PDF y borrador para continuar las pruebas. Se reinició exclusivamente ese servidor para cargar la corrección. No se enviaron nuevos correos, no se modificó la cuenta de la plataforma habitual y no hubo commit ni push.

Evidencia sin correos, tokens de invitación, credenciales ni identificadores internos: [resumen JSON](evidencia-generacion-pdf-resumen.json).
