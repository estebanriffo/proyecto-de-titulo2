# Procedimiento de operación y recuperación

Guía de preparación, basada en el ensayo ficticio del [bloque 7](bloque-7-operacion-y-recuperacion-2026-12-17.md). No hay un despliegue productivo ni una programación automática configurados.

## Antes de abrir un entorno

Registrar versión del código y dependencias, responsable, dominio, servidor de aplicación, presupuesto de conexiones y procedimiento de detención. Comprobar `DEBUG=False`, hosts autorizados, origen HTTPS, cookies seguras y secretos suministrados por el mecanismo elegido para despliegue. Ejecutar `manage.py check --deploy` con ese perfil real y resolver sus advertencias aplicables. Verificar TLS antes de acordar HSTS.

El arranque `tools/serve_wsgi.py` es para loopback; `config.local_wsgi` sirve estáticos para pruebas locales. No sustituye la configuración pública de HTTPS, WAF, CDN, red privada o supervisión. Su cierre retira procesos y puede interrumpir operaciones en curso; no implementa un despliegue gradual.

## Conjunto de recuperación

| Componente | Qué conservar y comprobar |
| --- | --- |
| PostgreSQL | Copia íntegra del esquema y datos, restricciones, migraciones y rol propietario o asignación equivalente de permisos. Definir frecuencia, retención y pérdida de datos tolerable (RPO). |
| Material y recursos privados | Todo `ADAPTATION_STORAGE_ROOT`: originales, representaciones y recursos visuales. Verificar tamaños y huellas del manifiesto. |
| Actividades publicadas | Todo `GODOT_ACTIVITIES_ROOT`, incluidas portadas y paquetes. Conservar identificadores y revisiones junto con la misma instantánea de la base. |
| Plantillas de confianza | `GODOT_TEMPLATE_ROOT`, registro `godot/adaptive-activities/templates.json` o la ruta configurada mediante `GODOT_TEMPLATE_REGISTRY`, y versiones/hashes usados. Necesarios para crear nuevas propuestas y publicar tras recuperar. |
| Código y herramientas | Versión exacta del repositorio, dependencias fijadas, runtime y artefacto del conversor fijado por digest. Reconstruir estáticos desde esa versión. |
| Secretos y configuración | Procedimiento separado y restringido para clave de aplicación, conexión, correo y proveedor; registrar quién puede recuperarlos. No copiar claves a Git, documentos compartidos ni registros del ensayo. |

`pg_dump` no respalda directorios del proyecto. Coordinar una pausa de escrituras y trabajadores o un mecanismo consistente de instantáneas de base y recursos. Mantener las copias productivas cifradas, con acceso restringido y una ubicación independiente; verificar que puedan leerse y restaurarse. Estos controles todavía deben configurarse y probarse en la infraestructura elegida.

No considerar un comando de copia exitoso como prueba de recuperación. El ensayo del bloque 7 solo incluyó los datos y archivos ficticios; el código y las plantillas ya estaban disponibles.

## Restaurar sin sobrescribir el entorno habitual

1. Contener el incidente y registrar el punto de copia elegido. Mantener el entorno recuperado sin acceso público ni envíos externos.
2. Preparar código, dependencias y plantillas correspondientes. Recuperar los secretos por el mecanismo acordado; decidir conscientemente si se conservan o rotan claves y sesiones.
3. Crear una base vacía separada. Restaurar con `pg_restore --exit-on-error`, usando el rol y permisos previstos. No usar una base habitual como destino de un ensayo.
4. Restaurar los recursos privados en sus ubicaciones separadas y comprobar todos los archivos contra el manifiesto. Aplicar permisos de servicio y verificar que originales o soluciones no queden expuestos por estáticos/medios públicos.
5. Comprobar migraciones, conteos, hashes, acceso docente/estudiante y aislamiento por curso. Probar catálogo, portadas, material, una práctica y un informe; validar por separado el motor si se utiliza.
6. Revisar roles, revocaciones, destinatarios e invitaciones que hayan cambiado después de la copia. Conciliar solicitudes pendientes o de resultado incierto antes de habilitar trabajadores o envíos, para evitar repeticiones tras volver a un estado antiguo.
7. Ejecutar primero consultas de retención. Confirmar la caducidad de los datos restaurados antes de permitir que se consulten. Aprobar la reapertura con el responsable; registrar tiempos de detección, provisión, restauración y verificación.

El objetivo académico es RTO máximo de 25 minutos. Medirlo de extremo a extremo en el entorno elegido; los 26,874 segundos del conjunto ficticio no acreditan ese objetivo en producción.

## Trabajadores, retención y avisos

Usar la misma versión y configuración que el servidor. Mantener separados el ensayo y los procesos con proveedor real.

| Tarea | Consulta o ejecución controlada |
| --- | --- |
| Informes | `manage.py process_learning_analyses --once --simulated` solo con simulador permitido y datos ficticios. Sin simulación puede llamar a Gemini y consumir cuota. Para operación continua requiere supervisión. |
| Conversión de Word | `manage.py process_document_preparations --once`; comprobar conversor aislado disponible, imagen fijada y caducidad de reservas. La operación continua requiere supervisión. |
| Resultados | `manage.py purge_learning_data --dry-run` consulta; **sin `--dry-run` borra vencidos**. El trabajador mantiene la limpieza al iniciar y periódicamente; programar y vigilar según la operación real. |
| Soporte | `manage.py purge_support_submissions` consulta; `--apply` elimina metadatos vencidos. La retención del buzón se administra aparte. |
| Candidatos visuales | `manage.py purge_visual_preparations` consulta; `--apply` retira los candidatos elegibles sin referencias. No debe reemplazar la revisión de originales/publicaciones. |

Asignar quién recibe alertas de caída del proceso, última ejecución satisfactoria, vencimiento de trabajos, errores de envío, cuota, espacio de disco y fallos de respaldo. Los registros deben contener códigos y conteos, sin mensajes, imágenes, claves ni tokens de enlaces. Definir umbrales con el establecimiento y comprobar la recepción de las alertas antes del lanzamiento. No hay alertas institucionales verificadas ni tareas del sistema instaladas por este ensayo.

## Registro de una recuperación institucional

| Dato | Completar por el responsable |
| --- | --- |
| Versión, fecha y manifiesto de la copia | Pendiente |
| Inicio del incidente y de recuperación | Pendiente |
| Infraestructura y destino separados | Pendiente |
| Fin de restauración / fin de validación / reapertura | Pendiente |
| Archivos, base, permisos y trabajos comprobados | Pendiente |
| RTO medido y pérdida de datos observada | Pendiente |
| Responsable y decisión | Pendiente |
