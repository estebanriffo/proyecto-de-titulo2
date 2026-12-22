# Recorrido del borrador generado desde PDF

Fecha: 22 de diciembre de 2026 (UTC). Continuación autorizada del [borrador obtenido desde el PDF completo](generacion-desde-pdf-2026-12-21.md). Demostración local con adultos, cuentas y resultados ficticios; sin estudiantes reales ni aprobación institucional.

## Publicación y asignación comprobadas

Se utilizó el mismo borrador generado realmente por Gemini desde el PDF de quince páginas, sin regenerarlo ni sustituir su contenido por ejemplos fijos. Se revisaron sus dos ejercicios, figuras, alternativas, ejemplo y pistas. La previsualización docente cargó también la plantilla Godot.

El formulario aceptó la portada PNG aportada anteriormente por el usuario. Guardar portada y destinatarios llevó la revisión de 2 a 3. Se seleccionó exclusivamente el curso ficticio «QA PDF — demostración adulta», con un alumno habilitado y sin destinatarios individuales.

Se ejercitó la rúbrica y se publicó la copia únicamente en QA. Este uso de la revisión es parte de una fixture técnica: no se presenta como validación de pertinencia para menores ni aprobación del equipo PIE. La copia usa la plantilla controlada 1.1.13; el hash del contenido educativo generado permanece igual. El original Word y el PDF privado mantienen sus hashes.

## Resolución con el alumno ficticio

| Paso | Resultado observado |
| --- | --- |
| Catálogo | La actividad aparece vinculada al curso del alumno. |
| Ejercicio 1, HTML | Tres intentos incorrectos, una pista solicitada y respuesta correcta de cuatro fichas. |
| Pistas | Ocultas al comenzar y después de los primeros dos errores; disponibles después del tercero. |
| Cambio de ejercicio | La pista vuelve a quedar oculta en la segunda secuencia. |
| Ejercicio 2, Godot | Las figuras conservan dos, cuatro y seis círculos en dos filas. Se seleccionaron ocho fichas y se comprobó la respuesta mediante Tab y Enter dentro del motor. |
| Escape | Devuelve el foco a «Usar controles de la página»; ese control permite detener Godot y recuperar HTML. |
| Finalizar | Mensaje de actividad finalizada y dos de dos unidades respondidas. |
| Mi progreso | Una práctica finalizada, cero en curso y dos de dos partes resueltas. |

La comprobación en base de datos encontró exactamente seis eventos consecutivos: tres respuestas incorrectas, una pista y dos respuestas correctas. Las métricas coinciden con el progreso y la evidencia del informe:

- Dos unidades esperadas, respondidas y resueltas; ninguna pendiente.
- Un acierto inicial de dos: 50 %.
- Dos intentos correctos, tres incorrectos y una pista.

El 50 % de aciertos iniciales y el 100 % de unidades finalmente resueltas describen magnitudes distintas. No se guardaron las selecciones del alumno ni se atribuyeron tiempos de atención o aprendizaje a estos datos.

## Informe y fallo temporal del proveedor

La finalización reservó el informe sin bloquear al alumno. El trabajador utilizó Gemini real y exclusivamente la proyección de métricas ficticias, sin correos ni identificadores internos; la evidencia utiliza `r1` y mantiene la limitación de una sola ejecución.

Las dos primeras solicitudes recibieron HTTP 503. La página docente mostró el aviso específico de indisponibilidad temporal y conservó todas las métricas. Cada reintento se preparó mediante la confirmación del formulario; no hubo reintentos automáticos del SDK ni una narrativa simulada de reemplazo.

El tercer y último intento también recibió HTTP 503. Se detuvieron las llamadas. Los tiempos desde la reserva hasta el cierre fueron **5,807 s**, **2,803 s** y **34,827 s**. No hubo respuesta narrativa ni métricas de tokens reportadas.

El informe conserva el mismo identificador y evidencia, con revisiones 1, 2 y 3 para las solicitudes explícitas. Permanece en `error`, con sus métricas visibles. Volver a procesar cualquiera de las tres solicitudes terminadas no llama al proveedor. Un POST con CSRF y confirmación para revisar el informe sin narrativa fue rechazado con **409**, sin marcarlo como revisado ni crear otra solicitud.

**Primer cierre, antes del reintento posterior:** publicación, asignación, resolución, pistas, progreso y resultados comprobados; generación y revisión de la nueva interpretación pendientes por indisponibilidad externa. El informe real exitoso del recorrido anterior del Word no sustituía este resultado del PDF.

## Reintento posterior: interpretación generada

El usuario autorizó un nuevo reintento. Se preparó mediante el formulario docente, conservando el mismo informe, la ejecución, el corte, la caducidad y la evidencia. La cuarta revisión recibió una respuesta válida de Gemini en **19,900 segundos** desde el inicio del procesamiento; el proveedor informó **724 tokens de entrada y 447 de salida**. Se hizo una sola llamada real adicional, con el mismo modelo y perfil de QA, sin simulador ni cambios en `.env`.

La narrativa describe dos unidades resueltas, dos intentos correctos, tres incorrectos, un acierto inicial de dos y una pista. Cita `r1` en observaciones y sugerencias y limita sus conclusiones a una única ejecución. Se contrastaron sus afirmaciones con las métricas del servidor; no se introdujeron diagnósticos ni conclusiones de evolución longitudinal.

El trabajador dejó el informe en **`draft` / «Pendiente de revisión»**. La interfaz muestra la interpretación y la acción de revisión docente; no se confirmó automáticamente. Una segunda consulta de la solicitud terminada no llamó al proveedor. Los tres errores anteriores conservan sus estados, y las métricas, los seis eventos y la única práctica permanecen iguales.

Se verificaron cuatro respuestas HTTP sobre el informe generado: propietario 200, ambos alumnos 403 y otro docente 404. La revisión del esquema, las referencias y la proyección sin identidades fue correcta. No se reprodujo un nuevo defecto funcional de la aplicación; no fue necesario cambiar código de producción ni repetir la suite por este reintento de datos. Las 37 pruebas enfocadas y las 705 completas anteriores mantienen sus fechas y alcance.

Queda la revisión humana del contenido propuesto. Evidencia de esta continuación: [reintento del informe](evidencia-reintento-informe-pdf-resumen.json). La evidencia del primer cierre se conserva como resultado histórico.

## Permisos e integridad

Se comprobaron 40 respuestas HTTP sobre cuatro perfiles: alumno del curso, alumno ajeno, docente propietario y otro docente.

- El alumno del curso puede consultar contenido, portada y su progreso; las herramientas docentes y el informe le están vedados.
- El alumno ajeno recibe 404 para contenido y portada; puede abrir únicamente su propio progreso dentro de la matriz.
- El propietario puede consultar material, original, PDF, curso, portada e informe. El editor de una publicación devuelve 409, conforme a la inmutabilidad, y el endpoint estudiantil de contenido devuelve 403.
- El otro docente recibe 404 para material, PDF, curso, portada e informe ajenos.

La presentación estudiantil no expone `correct_option_id`. Las consultas de comprobación no crearon solicitudes, prácticas ni eventos. No se modificaron cuentas, grupos, contraseñas o actividades de la plataforma habitual, ni se enviaron correos.

## Pruebas y límites

Pasaron **37 pruebas Django/PostgreSQL enfocadas** de procesamiento de informes, transacciones, pistas y catálogo, en **42,550 segundos**, con Gemini deshabilitado y correo en memoria. La base automática se retiró al terminar. La última suite completa sigue siendo la pasada de **705 pruebas** del cierre anterior; no se atribuye una nueva ejecución completa a este recorrido.

No se reprodujo un nuevo defecto de la aplicación en el recorrido comprobado. La indisponibilidad del proveedor externo se registra por separado. No se modificó código de producción ni se añadieron migraciones o dependencias.

El servidor QA se inició de nuevo al encontrarlo detenido. Se conserva en `http://localhost:8001`, junto con el curso, las dos cuentas estudiantiles ficticias, la copia publicada, la práctica y el informe para inspección. No hubo commit ni push.

Este recorrido no sustituye las pruebas físicas de dispositivos, la revisión integral con lectores ni la validación pedagógica/usabilidad con la contraparte. Evidencia sin datos de cuenta ni credenciales: [resumen JSON](evidencia-recorrido-pdf-resumen.json).
