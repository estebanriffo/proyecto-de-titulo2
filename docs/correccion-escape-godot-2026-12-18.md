# Corrección del retorno con Escape desde Godot

Fecha: 18 de diciembre de 2026. Continuación de la [revisión de accesibilidad](seguimiento-accesibilidad-dispositivos-2026-12-18.md), solicitada expresamente por el usuario. Sin commit ni push.

## Fallo reproducido

En Edge, una pulsación de Escape con foco en el Canvas llegaba al puente del iframe y enviaba `aamr:leave-activity`. El receptor autorizado intentaba enfocar `show-html`, pero el foco terminaba en `BODY`.

Para distinguir el fallo de las limitaciones de observación anteriores, se utilizó instrumentación temporal en una configuración QA independiente. Registró el evento nativo de teclado (`isTrusted: true`), el foco en `CANVAS#canvas`, el mensaje de salida procedente de la ventana del iframe y el estado de la protección de sesión antes y después de `focus()`. No registró respuestas, credenciales ni tokens. La observación permitió reproducir esta secuencia:

1. Escape ocurre dentro del Canvas y el puente envía la salida.
2. El receptor llama a `show-html.focus()`.
3. El regreso desde el iframe dispara el evento `focus` de la ventana antes de completar el foco del botón.
4. El controlador de sesión inicia sincrónicamente su pantalla de comprobación. Su CSS oculta el contenido mientras el foco todavía está en el iframe; el destino queda sin enfocar y el foco cae al cuerpo de la página.

## Cambio

La comprobación asociada al foco de la ventana se programa para la siguiente tarea del navegador, mediante un temporizador de cero milisegundos. Así termina primero la operación de foco, y la protección de sesión conserva el botón correcto para restaurarlo después de consultar el servidor.

Se mantiene `check(true)`, con la pantalla de protección durante la consulta. Se conservan las verificaciones de identidad y permisos, expiración, pérdida de red, respuestas antiguas, cambio de pestaña y comprobación periódica. No se alteraron el mensaje de salida, el protocolo educativo, las exportaciones registradas, los permisos del servidor ni el aislamiento `sandbox="allow-scripts allow-pointer-lock"`.

Se incrementó la versión de `page-session.js` a `v=2` en la página base y en administración para evitar conservar el controlador anterior en caché.

## Verificación

La nueva regresión JavaScript falló con el controlador anterior y pasó después del cambio. Reproduce el regreso desde el iframe mientras la consulta de sesión está pendiente y exige conservar el botón de salida al recibir una respuesta válida. Las regresiones existentes siguen comprobando expiración, cambio de cuenta o permisos, red y respuestas antiguas descartadas.

La comprobación final utilizó **Godot real en Edge, sin la instrumentación de diagnóstico**, con cuatro actividades ficticias publicadas exclusivamente en QA:

| Formato | Escape desde Canvas, tras completar la comprobación de sesión | Enter en el botón recuperado |
| --- | --- | --- |
| Relacionar | Foco en `show-html`; página desbloqueada | Vuelve a HTML y retira el `src` del iframe |
| Clasificar | Foco en `show-html`; página desbloqueada | Vuelve a HTML y retira el `src` del iframe |
| Ordenar | Foco en `show-html`; página desbloqueada | Vuelve a HTML y retira el `src` del iframe |
| Elegir con secuencia visual | Foco en `show-html`; página desbloqueada | Vuelve a HTML y retira el `src` del iframe |

En cada recorrido se esperó «Actividad preparada», se entró por Tab, se pulsó Escape directamente en el Canvas y se comprobó el destino después de que el botón volviera a estar visible. Una segunda pasada confirmó que el foco permanecía estable después de finalizar la consulta de sesión. El aislamiento del iframe se conservó.

Pasaron **33 pruebas Django** enfocadas en accesibilidad, permisos y sesión, los **17 archivos de pruebas JavaScript** y las **23 comprobaciones del protocolo**. Django y `git diff --check` no detectaron errores. No hay cambios de modelos ni migraciones; no se repitió la suite completa de backend para este cambio de JavaScript.

## Datos y cierre

Se utilizó `qa_escape18_20261218`, con tres cuentas ficticias, Gemini deshabilitado y correo local. Después de las pruebas permanecieron los dos eventos de respuesta de la preparación inicial y cero eventos de pistas: Escape no registró respuestas ni pistas adicionales. No se modificaron cuentas habituales.

Se cerraron las pestañas temporales, se detuvo el servidor de QA del puerto 8001 y se retiraron la base y los archivos de la fixture. Antes de limpiar se comprobaron los hashes de los originales. La evidencia de preparación y limpieza se conserva en `private/qa-escape18-20261218-evidence.json`, sin cookies de sesión.

Se cierra la comprobación pendiente de Escape para **estas cuatro plantillas controladas en Edge**. Esto no acredita accesibilidad integral del Canvas, otros paquetes Godot, navegadores o dispositivos físicos, ni sustituye la validación con usuarios.
