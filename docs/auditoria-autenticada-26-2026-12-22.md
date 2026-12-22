# Cierre de las 26 mediciones autenticadas

Las **26 rutas completaron la auditoría de accesibilidad de Lighthouse 13.6.0 con 100/100**, sin avisos de carga ni infracciones automáticas. Esta pasada sustituye, para esas rutas, los resultados parciales de la [auditoría anterior](auditoria-diseno-final-2026-12-22.md).

| Perfil | Rutas completas | Puntaje por ruta | Avisos de carga | Infracciones |
| --- | ---: | --- | ---: | ---: |
| Alumno | 8 | 100/100 | 0 | 0 |
| Docente | 15 | 100/100 | 0 | 0 |
| Administración | 3 | 100/100 | 0 | 0 |

Se incluyeron inicio, catálogo, progreso, soporte, los cuatro formatos HTML de actividad, materiales, carga, fuente, preparación, editor, publicación, resultados, informe, cursos y sus formularios, invitaciones, gestión de actividades y administración de usuarios.

## Causa y corrección

El problema estaba en la preparación de sesión del auditor. La cabecera `Cookie` permitía obtener el documento autenticado con HTTP 200, pero el navegador no tenía esas cookies en su almacén. La consulta posterior a `/accounts/session/status/` recibía **401**, y la aplicación ocultaba correctamente el contenido con «Esta sesión ya no está disponible».

Una medición de diagnóstico reprodujo simultáneamente el documento 200, la comprobación 401, cero áreas principales visibles y un puntaje reportado de 100. Ese puntaje correspondía a una superficie bloqueada y no se aceptó como resultado de la página solicitada.

Se corrigió el auditor para instalar las cookies de las cuentas ficticias en el perfil temporal de Edge mediante la fase de preparación de Lighthouse, antes de navegar. Después, las consultas de sesión respondieron **200** y el contenido real permaneció visible. No fue necesario modificar la aplicación, sus permisos ni los controles de sesión. Se mantuvieron las reglas estándar de accesibilidad de Lighthouse.

## Comprobación de cada resultado

Cada ruta utilizó un navegador de auditoría independiente y su rol correspondiente. Se registraron muestras DOM inmediatamente antes y después del análisis estándar de accesibilidad. El cierre exigió:

- Documento principal HTTP 200 y origen/ruta finales correctos.
- Coincidencia de la huella de identidad y permisos, además del rol visible esperado.
- Página visible y cargada, sin el escudo de sesión activo.
- Un `main` visible y un encabezado principal que coincide con el obtenido mediante una petición autenticada independiente al servidor.
- Todas las hojas de estilo cargadas, antes y después del análisis.
- Consultas de validación de sesión correctas, sin rechazos ni interrupciones.
- Ausencia de avisos de carga, errores del auditor e infracciones automáticas.

La revisión de red distingue expresamente la petición opcional a `/favicon.ico`, que devuelve 404, de los documentos, estilos, scripts y comprobaciones de sesión necesarios. Ese recurso opcional no impidió completar la carga ni se presentó como una infracción de accesibilidad.

Además de la pasada de 26 rutas, se contrastaron los informes guardados con las respuestas autenticadas del servidor. Las **26 coincidieron** con sus encabezados y estados esperados; no se aceptaron como equivalentes una redirección, un error con la misma URL o una pantalla de sesión bloqueada. No se detectaron nuevas infracciones de accesibilidad en las páginas examinadas.

## Regresiones e integridad

Pasaron **18 pruebas del criterio de aceptación del auditor**. Cubren contenido oculto aunque el HTTP sea 200, rol o identidad incorrectos, página oculta, estilos ausentes, encabezado vacío o distinto, avisos de carga, redirecciones, errores de ejecución, comprobaciones de sesión omitidas o rechazadas, recursos necesarios fallidos y bloqueo antes o después del análisis.

También pasaron la comprobación de sintaxis de los scripts y `git diff --check`. No se repitió la suite completa del backend: este seguimiento corrigió la instrumentación de auditoría y su evidencia, sin cambios en código productivo ni modelos.

La comparación con la línea de base conservó tres cuentas y sus roles, tres ejecuciones, tres eventos, cero mensajes de Soporte y las dos solicitudes de proveedor previas. Las revisiones y estados de los borradores e informes y los hashes de los originales permanecieron iguales. Se crearon sesiones técnicas para las cuentas ficticias; no se cambiaron sus contraseñas. No hubo correo externo, llamadas reales a Gemini, modificaciones de la base habitual o `.env`, commit ni push.

Los navegadores aislados de Lighthouse se cerraron al terminar. Se conservó la fixture privada y su servidor para reproducir los resultados, sin intervenir en las ventanas personales del usuario.

## Alcance

Queda resuelto el pendiente de carga de estas **26 mediciones del DOM en escritorio**. El puntaje no acredita certificación WCAG ni accesibilidad interna del Canvas/WASM, todas las interacciones posibles, otros lectores o dispositivos físicos. La escucha administrativa pendiente y la validación docente/PIE conservan su seguimiento separado.

Evidencia sin cookies ni credenciales: [resumen de las 26 mediciones completas](evidencia-auditoria-autenticada-26-resumen.json). Los informes detallados y diagnósticos se conservan en `private/a11y-auth26-reports/`. La comprobación independiente final puede repetirse localmente con `node private/a11y-closure19-tools/verify-auth26.mjs` mientras se conserve esa fixture.
