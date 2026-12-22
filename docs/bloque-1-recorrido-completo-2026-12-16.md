# Bloque 1 — Recorrido completo del prototipo

Fecha: 16 de diciembre de 2026. Solicitud: probar el recorrido completo y corregir los errores encontrados. Se conservaron los cambios locales previos de cursos, progreso, permisos y documentación. Sin commit, push ni merge.

## Entorno y límites

Se creó una base PostgreSQL exclusiva, `qa_block1_20261216`, con cuatro cuentas ficticias: docente, alumno invitado, administrador y otro docente. El servidor de navegador usó `localhost:8001`, con almacenamiento de archivos separado dentro de `private/`. Las pruebas automatizadas usaron otra base, `test_qa_block1_20261216`, para evitar interferencia con el recorrido manual y los datos habituales.

El correo de invitación se capturó en memoria durante el recorrido HTTP. La configuración del servidor QA utilizó transporte local; no se enviaron correos a personas. Adaptaciones e interpretaciones utilizaron proveedores simulados explícitos. No se consumió Gemini, no se alteró `.env` ni se modificaron contraseñas, grupos, sesiones o actividades habituales. Esta pasada verifica la integración del producto; no acredita calidad semántica de Gemini ni entrega real de Resend.

## Recorrido observado

| Paso | Comprobación y resultado |
| --- | --- |
| Invitación | POST docente con CSRF; la invitación no creó anticipadamente una cuenta. Se obtuvo el enlace del correo de prueba. |
| Bienvenida | GET conservó la invitación. Una contraseña débil se rechazó; una válida creó la cuenta con correo principal verificado. Reutilizar el enlace devolvió 400. |
| Habilitación | La cuenta aceptada quedó sin grupos y sin acceso educativo, conforme al contrato actual. Un administrador asignó el rol estudiante mediante el formulario de Django Admin; la sesión del alumno obtuvo acceso después. No se concedieron permisos administrativos al docente. |
| Curso | El docente creó un curso, buscó al alumno por correo completo y confirmó su incorporación. |
| Material | Se cargó un Word ficticio válido, se revisó el texto y se guardó la configuración en el recorrido guiado. |
| Generación | El simulador generó un borrador sin actividad publicada. Repetir la misma solicitud no creó otra llamada ni otro borrador. |
| Edición | Se guardaron cambios por API y por el editor del navegador, conservando las revisiones. La vista previa mostró los textos guardados y evaluó correctamente las dos clasificaciones. |
| Portada y destinatarios | El navegador aceptó un PNG ficticio de 1.159 × 1.534 píxeles. La preparación guardó la portada y el curso como único destino; no se copiaron alumnos a la asignación individual. |
| Revisión y publicación | No se pudo publicar sin completar la rúbrica. La copia ficticia se publicó tras su revisión técnica y apareció en el catálogo del alumno, identificada con su curso. No constituye aprobación pedagógica del PIE. |
| Práctica | En el navegador se enviaron tres respuestas incorrectas para la misma unidad; después apareció la pista. Se solicitó una pista y se completaron las dos unidades. |
| Finalización | La ejecución quedó finalizada. Mi progreso mostró una práctica finalizada, ninguna en curso y 2 de 2 partes resueltas. |
| Resultados docentes | El detalle coincidió con PostgreSQL: 2 unidades resueltas, 1 correcta al primer intento, 5 intentos correctos, 3 incorrectos y 1 pista. Hubo 9 eventos. Los intentos correctos incluyen los reenvíos intencionados del formulario completo, que también evaluó el elemento ya correcto; no se confundieron con cinco unidades resueltas. |
| Informe | El trabajador simulado produjo una interpretación pendiente de revisión; el docente confirmó la revisión. La pantalla mostró las métricas, la advertencia de simulación, la evidencia y las limitaciones. |
| Aislamiento | El alumno recibió 403 al solicitar gestión docente. Otro docente no accedió al curso ni al informe ajenos. |
| Retiro | Retirar al alumno eliminó la actividad de su catálogo. El enlace directo devolvió 404 y el informe dejó de estar visible sin autorización. La ejecución y sus eventos permanecieron en la base QA. |
| Reincorporación y archivo | Reincorporar restableció el acceso y conservó el informe revisado. Archivar el curso volvió a revocar la actividad, sin borrar resultados. Un POST sin CSRF se rechazó con 403. |

La comprobación interactiva utilizó controles HTML. No se atribuye a esta pasada ejecución dentro de Canvas/Godot, lector de pantalla, móvil físico, rendimiento bajo carga ni validación con menores.

## Correcciones encontradas

No se reprodujo un fallo que bloqueara el recorrido principal. Se observaron y corrigieron errores de concordancia que aparecían con un único registro:

- Lista de cursos: `1 alumnos` y `1 actividades` pasan a `1 alumno` y `1 actividad`.
- Selección de destinatarios: `1 alumnos habilitados` pasa a `1 alumno habilitado`, conservando el estado explícito de curso vacío.
- Resumen docente de prácticas: `1 pistas` pasa a `1 pista`.

Se verificó la salida HTTP actualizada de la lista y las etiquetas de uno y varios alumnos. Las correcciones no cambian permisos, asignaciones, métricas ni persistencia.

## Pruebas integradas incorporadas

`courses/tests/test_journey.py` incorpora dos pruebas transaccionales con CSRF activo, correo de prueba e IA simulada:

1. Invitación, aceptación con contraseña, habilitación por administración, curso, carga de Word, generación guiada, edición, preparación, rúbrica, publicación, umbral de pistas, respuestas idempotentes, finalización, progreso, informe, revisión y revocación sin borrado.
2. El mismo recorrido de publicación por curso, resolución y revisión del informe en los cuatro formatos: relacionar, clasificar, elegir y ordenar.

La pasada enfocada final pasó las dos pruebas en 22,099 segundos. Los ajustes iniciales de preparación de estas pruebas (grupos eliminados por el vaciado transaccional y código HTTP esperado para una pista bloqueada) no fueron defectos del producto. No se cambió la implementación para adaptar esos resultados.

## Verificación final

La suite Django completa pasó **670 pruebas con PostgreSQL en 265,250 segundos**, incluidas las dos pruebas integradas nuevas. Pasaron los **16 archivos JavaScript** existentes (15 de cuentas, adaptación, aprendizaje y cursos, más el puente de audio), las **23 comprobaciones del protocolo**, `manage.py check`, `makemigrations --check --dry-run`, `pip check` y `git diff --check`. No se añadieron migraciones ni dependencias.

Se detuvo el servidor de `localhost:8001` y se cerraron las pestañas temporales. Antes de limpiar se verificaron las cuatro cuentas ficticias, una fuente, una actividad, una ejecución y sus nueve eventos. Se eliminó únicamente la base `qa_block1_20261216` y el directorio de fixtures cuyo destino absoluto se comprobó dentro de `private/`. La base automática `test_qa_block1_20261216` fue retirada por Django al terminar. Se conservó evidencia saneada en `private/qa-block1-20261216-evidence.json`, sin contraseña ni enlace de invitación. Las pruebas con Gemini real, diversidad de documentos y la validación externa de los otros bloques permanecen pendientes.
