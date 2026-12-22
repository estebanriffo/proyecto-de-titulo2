# Reducción de espera con 100 alumnos simultáneos

Seguimiento del bloque 5, 17 de diciembre de 2026. Todas las cuentas y actividades son ficticias. No se llamó a Gemini ni se enviaron correos reales. Se conservaron los cambios anteriores del repositorio.

## Cambios

- La elegibilidad del alumno se consulta con sus roles y correo verificado en una sola consulta SQL. Se vuelve a consultar en cada operación, sin guardar permisos entre peticiones.
- La comprobación de la instantánea obtiene actividad y publicación mediante una lectura relacionada nueva. Se conserva la validación canónica, el hash, la revisión y la autorización vigente; no se reutilizan objetos de publicaciones de peticiones anteriores.
- Al cambiar solamente `last_event_sequence`, se valida su tipo, rango y monotonía y se escribe únicamente ese campo. Se mantienen los bloqueos, la vigencia y la comprobación final de permisos e instantánea. Creación, cierre y otros cambios mantienen la validación completa. Los eventos y su contador siguen siendo transaccionales y se conservan las señales de Django.
- La proyección de pistas lee una sola vez los eventos de esa respuesta para calcular disponibilidad y textos ya solicitados.
- Se incorporó un arranque local con procesos WSGI en puertos independientes y Caddy como entrada común. Las mismas 16 tareas se distribuyen en cuatro procesos de cuatro hilos. No cambia la arquitectura N-capas ni se añaden microservicios de negocio.

El registro de una respuesta pasó de **99 a 53 consultas**, una reducción del 46,5 %. No se retiraron las comprobaciones de caducidad, permisos revocados, idempotencia, publicación modificada o secuencias.

## Método y resultados

Mismo equipo Windows 11 con 16 procesadores lógicos, PostgreSQL 18 local, `DEBUG=False`, 100 sesiones distintas, 64 actividades y las mismas asignaciones. Cada ciclo consulta Inicio, catálogo y progreso y después inicia/reanuda una práctica y registra una respuesta. Pausa de 250 ms entre ciclos y ninguna pausa entre esas cinco solicitudes. Timeout de cliente de 30 segundos y sin reintentos. Todas las variantes usan conexiones de 60 segundos con comprobación de salud.

Las pruebas de carga se ejecutaron sin la suite simultánea. Se restablecieron únicamente las prácticas de los alumnos de carga antes de las series comparadas.

| Variante | Procesos × hilos | Solicitudes | p95, ms | Errores |
| --- | --- | --- | --- | --- |
| Referencia de esta sesión | 1 × 16 | 2.000 | 5.645,74 | 0 |
| Solo optimización de código | 1 × 16 | 2.000 | 4.514,21 | 0 |
| Código y entrada común con puertos independientes | 4 × 4 | 2.000 | 2.581,12 | 0 |

En la última variante, la mediana fue 1.376,37 ms, p99 2.940,07 ms y la duración total 33,488 segundos. El rendimiento observado fue 59,72 solicitudes/segundo frente a 33,16 de referencia. Los cuatro procesos atendieron respectivamente 502, 498, 492 y 508 solicitudes. El p95 global bajó un 54,3 % frente a la referencia de esta sesión; incluye la optimización del código y el cambio de ejecución, no solo las consultas.

La verificación ampliada, tras reiniciar y restablecer los mismos datos, completó **4.000 solicitudes** en ocho ciclos por alumno, **sin errores ni esperas agotadas**. Su p95 fue **2.748,72 ms**, mediana 1.572,09 ms y p99 3.222,44 ms; duró 72,001 segundos. El reparto fue 1.021 / 1.008 / 998 / 973 solicitudes. La base conservó exactamente **100 ejecuciones, 800 respuestas y 800 claves** para 100 alumnos. Son dos arranques independientes válidos, con 6.000 solicitudes en total; la pasada ampliada tiene más ciclos y no reemplaza la comparación de 2.000 solicitudes de la tabla.

Se probó y descartó una alternativa con el mismo socket compartido entre procesos: aunque algunas ráfagas completaron sin errores, otras produjeron 55 y 27 esperas agotadas. Esas pasadas no se consideran aprobadas y sus cifras más rápidas no se usan como resultado final. El código entregado usa puertos independientes y balanceo de solicitudes. Se conserva la evidencia de esos ensayos fuera de Git.

## Arranque local disponible

Waitress 3.0.2 está instalado en el entorno del proyecto. Caddy 2.11.9 se descargó de su [publicación oficial](https://github.com/caddyserver/caddy/releases/tag/v2.11.9) y se comprobó el SHA-512 del archivo contra su manifiesto. El binario se conserva en `private/tools/caddy/`, fuera de Git. El instalador explícito fija versión y huella; el arranque no descarga software automáticamente.

```powershell
# Preparación en una copia nueva del proyecto:
.venv/Scripts/python.exe -m pip install -r requirements-wsgi.txt
.venv/Scripts/python.exe tools/install_local_proxy.py

# Con el puerto 8000 libre, sin otra instancia de la plataforma en ese puerto:
.venv/Scripts/python.exe tools/serve_wsgi.py --workers 4 --threads 4 --connection-age 60
```

El acceso es `http://127.0.0.1:8000`; los procesos internos usan 8101–8104 y escuchan también solamente en loopback. `config.local_wsgi` incluye los estáticos de la app para estas pruebas locales. El parámetro de conexiones solo afecta al proceso iniciado y no edita `.env`; si se omite, conserva la configuración existente. Con un pool de base de datos se requiere duración cero. El modo de un solo proceso no necesita Caddy.

No se reemplazó ni reinició una instancia habitual del puerto 8000. Las pruebas usaron 8001 y la base aislada. Para aprovechar este modo hay que usar el nuevo comando; `runserver` sigue siendo el servidor de desarrollo.

El supervisor espera el inicio de todos sus procesos y detiene el conjunto si uno termina. Ctrl+C retira proxy y procesos; este arranque local no implementa despliegues graduales ni drenaje productivo de peticiones. Caddy tiene su administración deshabilitada, no escribe registros de acceso y sus avisos se muestran sin copiar URI, cabeceras ni cookies. Los avisos de cola se limitan para evitar inundar la salida, conservando errores y el registro de Django existente.

El mecanismo de balanceo está descrito en [la documentación de Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy). Esta configuración es local: no acredita TLS público, WAF, disponibilidad ni capacidad de una instancia AWS.

## Verificación y límites

Se añadieron cuatro regresiones: equivalencia de la consulta de elegibilidad ante cambios de rol, estado y correo; límites del contador; revocación después de insertar el evento con rollback de evento y contador; y presupuesto de consultas al aumentar el historial. Pasaron 86 pruebas enfocadas iniciales, 62 posteriores y **691 pruebas completas finales** en PostgreSQL, en 299,140 segundos. Django, sincronización de migraciones, dependencias y `git diff --check` terminaron correctamente. No hay migraciones nuevas.

Se retiraron la base `qa_block5_20261217`, su base de pruebas y la fixture con sus sesiones. Se verificó que 8001 y 8101–8104 ya no aceptan conexiones, y se comprobó el SHA-256 del original ficticio antes de retirarlo. Se conservaron las cuentas, base habitual y materiales del usuario. No se modificó `.env`, ni se hizo commit, push o merge. La evidencia sin cookies permanece en `private/qa-block5-20261217-evidence.json`.

El [resumen de evidencia](evidencia-mejora-rendimiento-100-resumen.json) conserva resultados sin credenciales. Las medidas detalladas están en `private/bloque5-load-followup-before-100.json`, `private/bloque5-load-followup-after-100.json`, `private/bloque5-load-followup-proxy-1-100.json` y `private/bloque5-load-followup-proxy-extended-100.json`. Los otros ensayos multiproceso con socket compartido quedan identificados como descartados y no forman parte de la configuración entregada.

La carga HTTP no descarga todas las imágenes, no ejecuta JavaScript ni inicia Godot. No se repitió FCP por este cambio de backend y ejecución; las mediciones del bloque 5 siguen identificadas como anteriores. Los cuatro procesos mantienen copias independientes de Django y requieren más memoria que uno; no se midió el pico de RAM ni se calculó un costo de nube a partir de este ensayo. Son ensayos breves en loopback con datos acotados: falta repetir con red y dispositivos representativos, conjuntos mayores y despliegue real antes de afirmar capacidad productiva sin degradación.
