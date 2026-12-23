# Pruebas funcionales de cursos, roles y publicación en AWS

Lote ficticio autorizado `aws-qa-cursos-20261222`, ejecutado el 22 y 23 de
diciembre de 2026 en la EC2 `i-0810eb01c17cda66c`, región `us-east-1`.
Resultado: **59 comprobaciones correctas**, publicación real de una copia de
prueba y dos defectos visuales corregidos y desplegados.

## Método y límites

El administrador asignó los roles y publicó la copia desde Edge, usando su
sesión real. Se prepararon cuatro cuentas ficticias: dos docentes y dos alumnos,
sin contraseña utilizable, sin permisos de personal ni de superusuario.

El recorrido repetitivo de cursos, preparación y permisos se ejecutó con
[`tools/qa_aws_course_publication.py`](../tools/qa_aws_course_publication.py).
Usa el origen HTTPS real de la instancia, validación TLS, Caddy, los procesos
web, PostgreSQL y CSRF activo. Crea sesiones temporales exclusivamente para esas
cuatro cuentas y las elimina al terminar cada fase. No añade una puerta de acceso
a la aplicación ni extrae la sesión del navegador.

Las direcciones ficticias se prepararon como verificadas para aislar esta prueba.
Esto **no prueba** su inicio de sesión con contraseña, recepción de correo o
aceptación de invitaciones. No se enviaron correos a esas direcciones.

Se cargó un Word ficticio por la vista HTTPS y se preparó una propuesta fija de
conteo de tres fichas, con dos opciones. El contenido inicial del borrador se
insertó como fixture validada para probar edición y publicación sin depender de
Gemini. **No se probó aquí la generación semántica por IA**, ni la finalización
de una práctica o la generación de su informe. La aprobación de esta copia es
una prueba técnica, no una validación pedagógica del equipo PIE.

## Resultados

| Fase | Comprobaciones | Evidencia principal |
| --- | ---: | --- |
| Cursos | 23 | Creación y edición, rechazo de nombres duplicados y revisiones obsoletas, búsqueda sin incorporación automática, confirmación de incorporación, rechazo de docentes como alumnos, CSRF e aislamiento entre roles y propietarios. |
| Preparación | 14 | Carga del Word, rechazo de portada inválida y curso ajeno, preparación sin publicar, rúbrica incompleta bloqueada, cambio de padrón que exige nueva revisión y preparación actualizada para un solo alumno. |
| Publicación y acceso | 22 | Copia publicada desde el navegador, asignación por curso, contenido y portada autorizados, alumno ajeno bloqueado, otro docente sin acceso al editor, reenvío idempotente, retirada y restitución de alumno y actividad, archivo del curso de comparación y contenido publicado inmutable. |
| **Total** | **59** | Todas correctas. |

Los rechazos esperados devolvieron 400, 403, 404 o 409 según el caso; algunos
formularios de publicación devolvieron 200 con errores sin persistir una
publicación. Esos rechazos son resultados correctos de la prueba.

En Edge se comprobó también el editor, las tres fichas y su descripción,
retroalimentación de respuesta correcta en HTML y Godot, revisión de seis
criterios y publicación. Los listados administrativos mostraron el curso activo
con un alumno y una actividad y el curso vacío de comparación como archivado.

## Defectos corregidos

1. **Error duplicado al rechazar roles incompatibles.** La plantilla del
   administrador renderizaba dos veces los errores de campos agrupados,
   duplicando también `id_groups_error`. `b8f9bb3` conserva una sola salida y
   mantiene las asociaciones del error y la ayuda. Se reprodujo el rechazo en
   AWS después del despliegue y se comprobó un solo identificador. Las cinco
   pruebas enfocadas de formularios pasaron en Windows y Linux.
2. **Respuesta seleccionada ilegible en Godot.** Bajo el puntero, el estado
   `hover_pressed` heredaba un fondo que hacía desaparecer el texto blanco.
   `900c287` define explícitamente fondo y texto para ese estado y registra
   **1.1.14**, conservando las versiones anteriores. La regresión del motor
   falló antes de la corrección y pasó después: consulta los estilos efectivos
   de un CheckBox y exige fondo opaco y contraste de texto de al menos 4,5:1 en
   los cuatro estados activos. Edge confirmó en AWS que la opción 3 permanece
   legible mientras está seleccionada bajo el puntero y se evalúa correctamente.

El build ejecutó las tres suites del motor (`test_scenes`, `test_visuals` y
`test_layout`) y exportó e importó los cuatro formatos. Pasaron además las
15 pruebas de instalación y configuración en Windows y Linux, las cinco de
formularios en Windows nuevamente y `git diff --check`. No se repitió en este
incremento la suite Django completa ni una auditoría WCAG integral.

El paquete de despliegue conserva 20 archivos de las versiones 1.0.2 y 1.1.14,
con hashes comprobados al instalar. AWS retiene también 1.1.13, ya instalada;
no se sobrescribieron sus archivos. La copia de prueba se actualizó mediante
guardado explícito en el editor antes de revisar y publicar la revisión 4.

## Estado conservado para revisión

- Curso activo: `4d393b0e-72dd-4329-b386-b2c6d2725d4f`,
  «PRUEBA AWS QA 20261222 - Matematica - Revisado»: un alumno habilitado y una
  actividad asignada. Curso de comparación archivado:
  `680a86e5-8947-4edb-8862-e3c235c336f8`.
- Word ficticio: `223f2b9d-d924-45ce-b511-717c02e0478a`.
- Propuesta: `c8be1405-9497-444f-9a0d-cb7459c05fe3`, estado `published`,
  revisión 4 y plantilla 1.1.14.
- Actividad activa: `8ba103da-ad55-4699-af0a-55366a9e72e5`,
  «PRUEBA AWS QA - Cuenta tres fichas». Sin asignaciones individuales.
- Cuatro cuentas ficticias conservadas; **cero sesiones temporales restantes**
  y **cero ejecuciones estudiantiles** de esas cuentas al cierre. No se
  modificaron registros ajenos al lote.

La evidencia por comprobación queda en la instancia en
`/var/lib/aprendo/qa-cursos-20261222-results.json`; el estado contiene únicamente
identificadores del lote, sin claves ni cookies.

Durante la continuación, la instancia estaba detenida y la sesión anterior de
AWS había terminado. Se renovó el acceso a la consola y se inició la misma EC2.
La dirección pasó de `44.214.143.135` a **`100.31.239.109`**. El ajuste automático
de dirección y HTTPS permitió abrir la página sin ignorar advertencias de TLS;
el usuario volvió a iniciar sesión por el cambio de origen. El 502 inicial fue
transitorio durante el arranque. Al cierre estaban activos Caddy, el servicio
de dirección, los dos procesos web y los dos trabajadores. Se cerró la sesión
temporal de mantenimiento y se conservó abierto el listado de actividades con
la sesión del administrador.

Acceso actual al [curso de prueba](https://100.31.239.109/courses/4d393b0e-72dd-4329-b386-b2c6d2725d4f/).
La IP puede volver a cambiar al reiniciar el laboratorio.

Siguen requiriendo sus propios recorridos en AWS: invitación real a otra
cuenta, generación educativa completa con Gemini, práctica estudiantil con
informe, respaldo/recuperación, alertas y carga. La validación pedagógica y de
usabilidad con la contraparte permanece independiente de estas comprobaciones.
