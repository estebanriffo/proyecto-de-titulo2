# Bloque 7 — Operación y preparación del despliegue

Fecha: 17 de diciembre de 2026. Se comprobaron operación local, respaldo/restauración, retención, fallos de servicios y arranque del servidor. No se desplegó AWS ni se modificaron la base habitual, `.env`, credenciales, cuentas o materiales del usuario. Gemini permaneció deshabilitado en QA y no se enviaron correos reales.

## Defecto reproducido y corrección

El arranque multiproceso podía imprimir **WSGI local** con el puerto de entrada ya ocupado por otro servicio: la comprobación TCP alcanzaba ese servicio mientras Caddy todavía intentaba iniciarse. Se reprodujo con un socket ficticio en 8027: el proceso terminó con error, pero había anunciado disponibilidad.

`tools/serve_wsgi.py` ahora comprueba la disponibilidad de entrada y puertos internos antes de crear hijos. La misma reproducción termina con código 2 y **no anuncia disponibilidad**. También se mejoraron el error de inicio cuando se cierra el canal de un hijo y la retirada de procesos: un timeout al terminar el proxy ya no impide limpiar los hijos; se fuerza el cierre si no terminan dentro del plazo.

Se añadieron tres regresiones para puerto ocupado sin crear hijos, fallo de un hijo durante el inicio y proxy que no termina dentro de su plazo. Las tres pasaron. Un arranque real con dos procesos y una aplicación ficticia devolvió HTTP 200 por la entrada común; al detenerlo, 8027, 8127 y 8128 dejaron de aceptar conexiones. No se tocó el servicio habitual de 8000.

## Ensayo real de respaldo y restauración

Se creó `qa_block7_20261217`: tres cuentas ficticias verificadas, cuatro actividades publicadas para pruebas, un curso, un original Word ficticio, una práctica con dos respuestas y un informe generado con simulador explícito. No había escrituras concurrentes sobre ese conjunto durante el respaldo.

Se usaron `pg_dump` y `pg_restore` de PostgreSQL 18, formato personalizado y salida de error controlada. Las credenciales se pasaron al proceso sin imprimirlas ni incluirlas en argumentos. La restauración se hizo exclusivamente sobre una base **nueva**, `qa_block7_restore_20261217`, con `--exit-on-error`, sin limpiar ni sobrescribir una base existente.

| Comprobación | Resultado |
| --- | --- |
| Respaldo de base y archivos privados de QA | Correcto; 1,730 s |
| Archivos de originales, portadas y paquetes publicados | 49; SHA-256 de todos coincidente al restaurar |
| Restauración de PostgreSQL y archivos | 22,729 s |
| Comprobaciones posteriores | 1,800 s |
| Restaurar y verificar, incluidos nuevos procesos de comprobación | **26,874 s** |
| Cuentas / actividades recuperadas | 3 / 4 |
| Original Word | SHA-256 recuperado coincide con el guardado |
| Catálogo y Mi progreso del alumno | HTTP 200 |
| Resultados docentes consultados como alumno | HTTP 403 |
| Cuatro jugadores y portadas con autorización | HTTP 200 |
| Resultados docentes con cuenta docente | HTTP 200 |

El ensayo recupera los datos y archivos ficticios bajo el código, dependencias y plantillas controladas ya instalados. **No es una recuperación desde un equipo vacío ni acredita el RTO productivo de 25 minutos.** No se levantó infraestructura, DNS, secretos, un proveedor externo ni una ejecución real de Godot desde la copia restaurada.

El volcado proporciona una instantánea de PostgreSQL, pero no incluye por sí solo archivos externos. En producción se necesita coordinar las escrituras y la copia de esos recursos. La restauración de formato personalizado corresponde a `pg_restore`, según la [documentación de PostgreSQL 18](https://www.postgresql.org/docs/18/backup-dump.html).

## Limpieza y trabajadores

Se introdujeron caducidades ficticias solo en QA después del respaldo y se ejecutaron los comandos reales:

- La consulta previa contó una ejecución caducada, dos eventos, un informe dependiente, una solicitud y una clave. No borró nada.
- La limpieza retiró exactamente esos registros. Conservó una ejecución nueva, los tres usuarios, las cuatro actividades y el original con su huella intacta.
- Una segunda limpieza no repitió borrados.
- Soporte conservó dos registros al consultar; `--apply` retiró únicamente el vencido y conservó el vigente. Repetirlo no produjo otro borrado.
- El comando de consulta visual y los trabajadores de documentos e informes completaron un ciclo sin trabajos pendientes. El trabajador de informes utilizó `--simulated`; no hubo llamadas al proveedor.

La suite también comprueba limpieza concurrente, conservación de datos vigentes, rollback y respuestas tardías. Los fallos de correo e IA se probaron mediante dobles de transporte: límites, rechazo, timeout, estado desconocido, cuotas e idempotencia. **No se acredita disponibilidad ni entrega actual de los servicios externos.** No se instaló una tarea del sistema ni un supervisor productivo en el equipo personal.

## Configuración de despliegue

`check --deploy` en el perfil HTTP local señaló `security.W004`, `W008`, `W012` y `W016`: HSTS sin configurar, redirección HTTPS y cookies seguras desactivadas deliberadamente para loopback. No se ocultaron esas advertencias ni se forzó HTTPS sobre el servidor local.

En un perfil de auditoría aislado con origen HTTPS ficticio, redirección y cookies seguras, quedó únicamente **W004**. No se decidió una política HSTS ni se probó un certificado o proxy público. Ese perfil no constituye configuración desplegada. La comprobación debe repetirse con las opciones reales del entorno, como indica la [lista de despliegue de Django](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

## Evidencia y cierre

Pasaron **700 pruebas completas** en PostgreSQL, en 301,353 segundos, incluidas las tres nuevas regresiones. Django, sincronización de migraciones, dependencias y formato del diff terminaron correctamente. No se añadieron migraciones ni se repitió una auditoría de interfaz por este cambio operativo.

Se retiraron las bases original y restaurada de QA, su base de pruebas y el directorio de datos temporales, conservando los respaldos ficticios y la evidencia. Los instrumentos y evidencia local están en `private/ops_recovery.py`, `private/qa_block7*.py`, `private/probe_busy_port.py`, `private/probe_runtime_ports.py` y `private/qa-block7-recovery/`. El respaldo contiene solo cuentas y materiales ficticios; no se incorpora a Git. Sin commit, push ni cambios en el entorno habitual.

El [resumen estructurado](evidencia-bloque7-resumen.json) conserva los resultados sin credenciales ni contenido de usuarios.

El [procedimiento de operación y recuperación](procedimiento-operacion-y-recuperacion.md) recoge qué debe respaldarse, cómo separar los secretos y qué falta verificar antes de reabrir un entorno recuperado.

## Pendientes reales

Faltan elección y despliegue de infraestructura, dominio y TLS, política HSTS, permisos/red privada/almacenamiento de producción, respaldo cifrado y externo automatizado, periodicidad y RPO acordados, alertas y supervisión efectiva de trabajadores, y un ensayo completo de recuperación en ese entorno. También siguen pendientes la aceptación del equipo PIE y los acuerdos institucionales de identidad y uso. Este bloque no autoriza el lanzamiento con menores ni certifica cumplimiento normativo, disponibilidad o recuperación productiva.
