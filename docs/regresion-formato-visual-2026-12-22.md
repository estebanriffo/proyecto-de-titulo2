# Revisión funcional después del formato compartido

Fecha: 22 de diciembre de 2026 (UTC). Solicitada para comprobar errores después de unificar la presentación. Se reutilizó exclusivamente la base QA del diseño, con cuentas ficticias, Gemini deshabilitado y correo en memoria. La plataforma del usuario conservó sus datos y sesión.

## Error encontrado y corregido

Soporte mantenía un indicador de cambios desde la primera edición. Después de probar una validación, borrar el mensaje y devolver la categoría a su opción vacía, el aviso de salida seguía activo. Durante la comprobación, la navegación de cierre de sesión no avanzaba. El formulario del encabezado estaba habilitado y era válido; no se trataba de un botón oculto por el diseño.

`support/static/support/contact.js` comprueba ahora si queda contenido significativo: tema, texto distinto de espacios o una imagen. El formulario restablecido a vacío permite salir; los envíos en curso o sin confirmar mantienen la protección aunque se borren los campos. También se protege el contenido devuelto por una validación del servidor, y un envío aceptado deja de advertir. No se guarda texto en almacenamiento del navegador ni se elimina la advertencia para un borrador real.

La regresión de `support/tests/contact.test.cjs` **falló antes de modificar producción**, con «Volver a dejar el formulario vacío debe permitir salir o cerrar sesión», y pasó después. Cubre texto pendiente, categoría, espacios, imagen, retirada de la última imagen, procesamiento pendiente, estado sin confirmar, contenido devuelto por validación y aceptación. La versión del recurso pasó de 2 a 3 para cargar la corrección.

En navegador se repitió el caso: categoría técnica, mensaje de espacios, rechazo del formulario, vaciado de ambos campos y cierre de sesión. La versión corregida abrió el acceso y mostró «Ha cerrado sesión». No se envió ningún mensaje de soporte.

## Comprobaciones funcionales

| Perfil/área | Resultado observado |
| --- | --- |
| Administración | Búsqueda de una cuenta ficticia, filtro de activos conservando la búsqueda y cierre de sesión correctos. No se modificaron roles ni cuentas. |
| Cursos | Se rechazó un nombre de espacios. El enlace del resumen enfocó el campo inválido. Se creó un curso ficticio, se editó su descripción y se comprobó su persistencia al recargar, revisión 2. |
| Editor | Guardar sin cambios mostró confirmación y conservó la revisión 1 del borrador ficticio. No publicó contenido. |
| Soporte | Validación nativa y validación de servidor con texto de espacios; resumen y enlace de error identifican el campo. Cierre de sesión con formulario nuevamente vacío comprobado tras la corrección. |
| Alumno | Selección, evaluación correcta, cierre de práctica y progreso de una de una parte comprobados. La fixture terminó con dos prácticas finalizadas y ninguna en curso. |
| Figuras | Ampliación, Escape y retorno de foco al botón de ampliación correctos. |
| Godot | Cargó «Actividad preparada» dentro del contenedor y permitió recuperar los controles HTML. Esta pasada no se presenta como otra auditoría completa del motor. |
| Navegador | La consulta de errores capturados no mostró excepciones no controladas en las muestras consultadas. Los rechazos esperados de validación no se cuentan como fallos del producto. |

La base conservó tres usuarios con sus roles iniciales, el hash de la fuente, cuatro publicaciones previas y el borrador editable en revisión 1. Se añadió únicamente el curso ficticio y una práctica de la comprobación. Soporte conserva cero envíos registrados.

## Pruebas ejecutadas

- **705 pruebas Django/PostgreSQL correctas**, 371,217 s, sobre el diseño final.
- Tras corregir el controlador y su versión de recurso: **30 pruebas de Soporte correctas**, 4,759 s.
- **18 suites JavaScript correctas** después de la corrección. La suite de Soporte se repitió además al ampliar el caso de contenido devuelto por el servidor.
- Django y `git diff --check`: correctos. Sin migraciones ni dependencias nuevas.

La suite completa de backend comenzó antes de corregir el controlador JavaScript; la comprobación posterior de Soporte y las suites JavaScript cubren ese incremento. No se atribuye otra ejecución completa posterior al cambio.

Se cargó la corrección en los servidores locales, conservando la sesión del usuario. La pestaña y el servidor QA del puerto 8002 se cerraron al terminar. La base y sus archivos ficticios permanecen privados para reproducir la prueba; el puerto 8001 sigue disponible. No se cambió `.env`, no hubo llamadas reales a Gemini, correo externo, commit ni push.

**Resultado:** aviso incorrecto corregido; no se reprodujeron otros fallos en los casos comprobados. Esto no garantiza ausencia de cualquier error en escenarios no probados ni sustituye la validación física, de lectores o pedagógica pendiente.

Evidencia: [resumen de regresión](evidencia-regresion-formato-visual-resumen.json).
