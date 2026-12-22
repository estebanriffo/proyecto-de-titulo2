# Pruebas con Narrador en Windows

Registro de la revisión iniciada el 18 de diciembre de 2026 y continuada a petición del usuario. Complementa las [pruebas de lectura audible](pruebas-lectura-audible-2026-12-18.md). Sin commit ni push.

## Método y alcance

Se utilizó Narrador real con Edge, tres cuentas ficticias verificadas y la base independiente `qa_narrator18_20261218`. La captura de audio no estaba disponible para el asistente. Las confirmaciones de escucha indicadas abajo proceden del usuario en su PC; se contrastaron con foco, nombres accesibles, relaciones de ayuda/error y contenido de la página.

Se abrió también el Resumen de voz de Narrador. En una captura se observaron anuncios de la actividad: «Apoyos para la actividad región, Detener lectura, botón» y «Lectura detenida». Las capturas posteriores del resumen no permitieron comprobar inequívocamente todos los anuncios; no se usaron como sustituto de la confirmación del usuario.

Los comandos para consultar anuncios y salir del lector se contrastaron con la [guía oficial de Microsoft sobre Narrador](https://support.microsoft.com/en-us/accessibility/windows/narrator/chapter-2-narrator-basics) y su [lista de comandos](https://support.microsoft.com/en-gb/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures). No se cambiaron permisos de Windows para superar las limitaciones de automatización. Un intento de consultar la última frase mediante el portapapeles no proporcionó evidencia concluyente; se restauró el portapapeles sin conservar su contenido en el registro.

## Casos confirmados

| Caso | Comprobación de la interfaz | Confirmación de escucha del usuario |
| --- | --- | --- |
| Figuras | Foco por teclado en «Ampliar figura» dentro de la secuencia visual. | Narrador anunció también la figura o cantidad correspondiente. |
| Salida de Godot | En la actividad de elegir con secuencia: foco en Canvas, Escape, regreso a `show-html` y página desbloqueada tras comprobar la sesión. Se conservó `sandbox="allow-scripts allow-pointer-lock"`. | Anunció «Usar controles de la página». |
| Error de Soporte | Un mensaje compuesto por espacios se rechazó. El resumen recibió foco; Enter en su enlace enfocó `id_message`, con `aria-invalid="true"` y referencias a la ayuda y al error. | Anunció el error y permitió identificar el campo. No se envió correo. |
| Configuración | Diálogo con nombre, foco en cerrar, control de volumen 80→85→80 y Escape con regreso al botón de Configuración. | Identificó el diálogo y el control «Volumen de lectura». No se modificó el volumen del sistema. |
| Acción docente en curso | Foco, sin activar, en «Retirar alumno» cuyo nombre accesible identifica al alumno ficticio. | Anunció tanto la acción como al alumno. No se retiró a nadie. |
| Resultados docentes | Se desplegó «Ver intentos y apoyos» de la práctica finalizada. La lista expuso las etiquetas y valores de unidades, aciertos, intentos y pistas. | Leyó las etiquetas y los valores, incluido «Unidades respondidas: 1 de 2». |
| Informe | Se abrió el informe ficticio en borrador, con sus regiones y enlaces internos. No se marcó la casilla de revisión ni se confirmó la aprobación. | Se distinguieron «Pendiente de revisión», «Resultados registrados» e «Interpretación propuesta por IA». |
| Administración | Búsqueda de la cuenta ficticia por `student`, con un resultado; etiqueta «Buscar», columna «Activo» y valor «Sí». | El buscador y el estado se entendieron en español. No se cambiaron roles ni estado de cuentas. |

La práctica finalizada mostraba una unidad respondida de dos, una pendiente, cero aciertos iniciales, una unidad resuelta, un intento correcto, uno incorrecto y cero pistas. La práctica abierta conservaba cero respuestas. El informe utilizó exclusivamente la interpretación simulada de la preparación de QA, identificada como tal; esta prueba no llamó a Gemini.

## Resultado y límites

**No se reprodujo un error nuevo de la aplicación en estos ocho casos.** No se modificó código de producción ni se añadieron pruebas que pretendan sustituir la escucha de Narrador. Las correcciones previas de foco, lectura compartida y etiquetas permanecen conservadas.

Se cierra esta pasada representativa de anuncios, navegación, errores y controles en alumno, docente y administrador con Narrador/Edge en este equipo. No es una auditoría de todas las pantallas ni una certificación WCAG. La salida del Canvas quedó comprobada; no se acreditó la lectura de todos los controles y dibujos internos del motor. Quedan la evaluación integral del Canvas, otros paquetes, lectores/navegadores, dispositivos físicos y la usabilidad con la contraparte. Las confirmaciones del desarrollador no sustituyen la validación pedagógica del PIE ni una prueba con personas usuarias de lector de pantalla.

## Integridad y cierre

La verificación posterior conservó tres usuarios ficticios, los dos eventos de respuesta de la preparación inicial, cero pistas, cero mensajes de soporte, una pertenencia activa al curso y una asignación activa. El informe permaneció en `draft`. Los originales se comprobaron mediante sus hashes antes de retirar el entorno. No se modificaron cuentas, credenciales o materiales de la base habitual ni se enviaron correos.

Se restauró el volumen de lectura de la plataforma a su valor original del 80 %. Se detuvo Narrador y el inventario final no mostró sus ventanas. Se cerraron las pestañas temporales y el servidor de QA; la base y el directorio de la fixture se retiraron, conservando la evidencia en `private/qa-narrator18-20261218-evidence.json` sin cookies de sesión. No se cambió el zoom ni el volumen o silencio del sistema.

La comprobación de integridad y `git diff --check` terminaron correctamente. No se repitieron suites de backend o JavaScript para este incremento de verificación manual y documentación; los resultados automáticos anteriores están identificados en el informe de lectura audible.
