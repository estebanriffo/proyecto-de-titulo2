# Mi progreso del alumno — Corrección de pantalla reservada

Fecha: 15 de diciembre de 2026. Cambio solicitado después de implementar la SPEC 12, al observar que el apartado estudiantil no mostraba contenido. Los cambios de cursos se conservaron; no se hizo commit ni push.

## Causa y cambio

`accounts:progress` continuaba apuntando a `accounts.views.tutorial_section`, que mostraba únicamente «Por ahora, esta sección solo contiene su tutorial». Era una reserva explícita de la SPEC 07, no un fallo al calcular los resultados. Los registros y métricas ya existían en `learning`.

La ruta ahora usa `learning.views.student_progress` y `templates/learning/student_progress.html`. Se retiró «Solo tutorial» de su acceso y se actualizaron su guía, inicio y ayuda. El resumen conserva la identidad visual y emplea una barra nativa con etiqueta y valor textual.

Se muestran:

- Cantidad de prácticas finalizadas y prácticas en curso, calculadas sobre todos los registros autorizados, no solo la página actual.
- Diez prácticas por página, de la más reciente a la más antigua, con actividad, fecha, estado y partes resueltas sobre las esperadas.
- Enlace a la actividad para continuar o volver a practicar. Abrir Mi progreso no inicia, completa ni modifica una ejecución.
- Explicación de prácticas finalizadas con partes pendientes y de prácticas resueltas que todavía requieren el botón Finalizar actividad.
- Un estado vacío con acceso al catálogo y explicación de que solo las actividades compatibles registran resultados.

Los reintentos de respuesta dentro de una misma ejecución siguen siendo parte de esa práctica. Volver a practicar después de finalizar puede crear otra ejecución mediante el controlador existente. No se inventan tiempos activos, notas, porcentajes globales ni diagnósticos.

## Acceso y datos

`learning.access.own_visible_runs` obtiene la identidad de la sesión y exige alumno activo con correo principal verificado, sin privilegios docentes/administrativos incompatibles. No utiliza `student_id` ni `run_id` de parámetros para seleccionar otra persona.

Solo aparecen ejecuciones no vencidas de actividades que continúan autorizadas para ese alumno. La asignación por cursos usa la misma regla que la individual. Retirar la única autorización oculta el registro en esta pantalla, sin borrarlo antes de su retención. Esto conserva la política de permisos vigentes del resto del sistema; no pretende ser un expediente histórico permanente.

Las métricas se obtienen de `run_metrics`, con eventos precargados por página. No se entregan soluciones, selecciones de respuesta, padrones, informes narrativos de IA ni datos de otras cuentas. GET/HEAD son de lectura, usan `no-store` y POST devuelve 405. No se modifica la ventana de hasta 90 días ni se añaden migraciones o dependencias.

## Validación

Se añadieron diez pruebas de `learning.tests.test_student_progress` y se actualizaron las comprobaciones que esperaban una pantalla limitada al tutorial. Pasaron **37 pruebas enfocadas en PostgreSQL en 14,934 segundos**, con:

- Resumen vacío sin escrituras; progreso real; práctica finalizada que no resolvió todas las unidades; continuación de una práctica abierta.
- Aislamiento entre dos alumnos incluso al manipular parámetros; rechazo de docente, administrador, visitante y conflicto de roles.
- Verificación revocada, caducidad y pérdida de asignación sin borrado; acceso por curso y posterior retiro.
- Paginación, totales de todas las páginas y prácticas repetidas de una misma actividad.
- Lectura GET/HEAD, rechazo de POST, `no-store` y ausencia de llamada al proveedor.

La primera ejecución detectó una diferencia de microsegundos entre las dos fechas de una fixture, que excedía el límite SQL de retención. Se corrigió usando un mismo instante de referencia para ambas fechas. No se relajó la restricción ni se cambiaron datos de desarrollo.

La pasada completa también detectó expectativas anteriores de «solo tutorial» en las pruebas de integración del catálogo y del inicio por rol. Se actualizaron para exigir el resumen actual y se retiró la explicación obsoleta del inicio. La pasada completa final pasó **668 pruebas en PostgreSQL en 303,168 segundos**. También pasaron los **16 archivos JavaScript** existentes, incluidos cursos, sesiones, tutoriales y reproductores. Django no informó problemas, no hay migraciones pendientes y `git diff --check` fue correcto.

En la pestaña de alumno ya abierta se recargó Mi progreso y se comprobó una práctica existente en curso, con una parte resuelta de una esperada, barra de avance y enlace para continuar. Se distinguió el estado registrado de la resolución de sus partes. La lectura no creó respuestas, ejecuciones ni informes, y no se cambiaron preferencias, sesión, contraseña o asignaciones de esa cuenta. La vista actualizada se dejó abierta. A 320 y 390 píxeles se midieron respectivamente anchos disponibles/documento de 305/305 y 375/375, sin desbordamiento horizontal; el viewport se restauró y no se cambiaron las preferencias de la cuenta.

No se declara auditoría integral de accesibilidad ni validación pedagógica. La pantalla usa texto, controles nativos y estilos responsivos, conservando las preferencias existentes.
