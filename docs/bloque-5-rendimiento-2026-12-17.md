# Bloque 5 — Rendimiento

Fecha: 17 de diciembre de 2026. Este bloque corresponde a carga inicial y al objetivo de 100 usuarios simultáneos. Las mediciones son locales y no acreditan capacidad de AWS ni de dispositivos físicos de gama media-baja.

## Entorno y método

- Windows 11, 16 procesadores lógicos; aplicación, cliente de carga y PostgreSQL 18 en el mismo equipo.
- Base independiente `qa_block5_20261217`, 103 cuentas ficticias, 64 actividades y 6.400 asignaciones para los 100 estudiantes de carga. Cuatro actividades usan el contrato adaptable; las otras 60 sirven para medir el catálogo. Un curso y un informe simulado completan la fixture.
- Servidor WSGI Waitress 3.0.2: 16 hilos, solo `127.0.0.1:8001`, `DEBUG=False`; recursos estáticos servidos localmente. No se usa `runserver` como referencia de capacidad productiva. Waitress está instalado solo en `private/performance-tools`, sin añadir dependencias productivas.
- HTTPX2: 10, 50 y 100 sesiones distintas, salida conjunta, cuatro ciclos por sesión. Cada ciclo consulta inicio, catálogo y progreso; después inicia/reanuda una práctica y registra una respuesta correcta. Pausa de 250 ms entre ciclos, sin pausas entre esas cinco solicitudes. Son 200, 1.000 y 2.000 solicitudes, respectivamente, sin reintentos.
- La carga HTTP no ejecuta JavaScript ni descarga portadas, Godot o WASM. La primera aparición de contenido se comprueba por separado en el navegador.
- Gemini deshabilitado, correo dirigido a archivos de QA y ninguna llamada al trabajador real. Se conserva la autorización actual en cada petición y no se reutilizan permisos entre peticiones.

Se informa p95: el 95 % de las respuestas tardó ese tiempo o menos. No se había definido un umbral de latencia para concurrencia en el informe; por eso no se inventa un criterio de aprobación después de medir. El objetivo de FCP sí es de hasta tres segundos.

## Hallazgos y correcciones

1. **Catálogo sin límite de tarjetas.** Se renderizaban todas las actividades autorizadas. Ahora alumno y gestión docente muestran 12 por página, con orden estable y navegación accesible. Se filtran permisos antes de paginar y se conservan los borradores del docente. Con 64 actividades, la primera página pasó de 60.315 a 23.309 bytes de HTML, una reducción del 61,4 %. La paginación añadió una consulta de conteo; después de optimizar las lecturas de roles, el total pasó de 19 a 16 consultas. No se afirma una reducción del tiempo de consulta por la paginación por sí sola.
2. **Inicio de prácticas serializado para toda la clase.** El bloqueo exclusivo de la fila de actividad hacía esperar a alumnos distintos. Se reemplazó por lectura compartida `FOR SHARE` y exclusión transaccional por pareja estudiante/actividad. Se mantiene la puerta de asignaciones, la instantánea autorizada, los bloqueos de ejecución y las restricciones de unicidad de PostgreSQL. Una prueba fuerza dos lecturas simultáneas de alumnos distintos y otra comprueba que desactivar la publicación sigue esperando hasta liberar la lectura.
3. **Apertura de conexión por petición.** Se compara por separado la configuración inicial (`CONN_MAX_AGE=0`) con reutilización WSGI durante 60 segundos y comprobación de salud. Este ajuste de QA usa opciones que ya admite `DATABASE_URL`; no modifica `.env`, los privilegios de PostgreSQL ni la configuración habitual.
4. **Lecturas repetidas de roles dentro de una decisión de autorización.** `visible_activities` y `can_record_results` ahora consultan los roles una vez por decisión y los pasan a los predicados internos, como ya hacían otros permisos. No hay caché en el usuario, en la sesión ni entre peticiones. El registro de una respuesta ficticia pasó de 129 a 99 consultas (23,3 % menos), conservando las comprobaciones sucesivas del modelo. La regresión cambia roles, verificación y asignación usando la misma instancia de usuario para comprobar que una decisión posterior detecta la revocación.

La paginación reduce el volumen de HTML y las tarjetas que debe procesar el navegador. El bloqueo compartido elimina una exclusión innecesaria; las cifras de carga se presentan completas para no atribuirle por sí solo una aceleración que la medición no demuestre.

## Carga HTTP

| Sesiones | Solicitudes | p95 inicial, ms | p95 final, ms | Errores iniciales / finales |
| --- | --- | --- | --- | --- |
| 10 | 200 | 764,31 | 601,55 | 0 / 0 |
| 50 | 1.000 | 3.705,78 | 2.704,71 | 0 / 0 |
| 100 | 2.000 | 7.509,21 | 5.358,14 | 0 / 0 |

La columna final combina las correcciones de aplicación con conexiones WSGI reutilizadas durante 60 segundos y comprobación de salud. La inicial cerraba la conexión al terminar cada petición. No se atribuye toda la diferencia a un solo cambio. Antes de cada serie se retiraron únicamente las ejecuciones de los 100 estudiantes de carga; se repitió el orden 10 → 50 → 100, conservando la misma aplicación base, hilos, actividades y sesiones.

Con 100 sesiones, la duración bajó de 82,360 a 57,758 segundos y el rendimiento observado pasó de 24,28 a 34,63 solicitudes/segundo. La mediana final fue 2.250,51 ms y p99, 6.154,35 ms. El p95 final del catálogo fue 2.078,76 ms; el de registro de respuesta, 6.154,35 ms. **La espera sigue creciendo con la carga: no se declara cumplido el objetivo de 100 usuarios sin degradación relevante.**

La suma de las tres cargas finales dejó exactamente 100 ejecuciones para 100 estudiantes, 640 respuestas y 640 claves de inicio/reanudación. Se comprobaron esos conteos antes de las visitas posteriores del navegador. La generación de los informes permaneció sin ejecutar durante la carga. Al terminar se observaron 16 conexiones ociosas del servidor WSGI; el servidor se detuvo al cerrar las mediciones.

Hubo ensayos exploratorios intermedios: uno se descartó porque el cambio de contraseña de un alumno ficticio había invalidado su sesión anterior de carga; se renovó esa sesión y se reinició la serie. Otra pasada intermedia coincidió al final con el comienzo de la suite y no se utiliza para la comparación final. Las series inicial y final de la tabla se ejecutaron sin suite concurrente ni reintentos de solicitudes.

## Primera aparición de contenido (FCP)

Se midió con `PerformanceObserver` de Paint Timing, mediante un recurso exclusivo del servidor de QA solicitado con `measure_paint=1`. La instrumentación observa las entradas ya registradas y muestra el resultado después del primer contenido. No se incorporó a las plantillas ni al cliente productivo. La lectura directa de esa API no estaba expuesta por el control de navegador utilizado.

Navegador Chromium integrado, sesión autenticada, 1280 px de ancho para tres rondas por pantalla y 390 × 844 px para una muestra por pantalla. Red loopback, sin limitación artificial de CPU ni de red y caché parcialmente caliente; **no es una carga con caché vacía ni una medición en teléfono físico**. No había prueba de carga ni suite ejecutándose durante estas 28 muestras.

| Pantalla | FCP escritorio, tres muestras en ms | FCP ancho móvil, ms |
| --- | --- | --- |
| Inicio | 132 / 64 / 68 | 68 |
| Catálogo | 304 / 152 / 136 | 128 |
| Mi progreso | 228 / 156 / 148 | 148 |
| Relacionar | 132 / 116 / 116 | 100 |
| Clasificar | 108 / 116 / 120 | 108 |
| Elegir, con figuras | 132 / 104 / 104 | 108 |
| Ordenar | 108 / 120 / 112 | 108 |

Las 28 muestras quedaron por debajo de tres segundos en este entorno; el máximo fue 304 ms. FCP representa el primer contenido visible, no el fin de carga de todas las imágenes ni la disponibilidad completa del motor. No se observaron solicitudes WASM/PCK al producirse ese primer contenido. No se solicitó iniciar Godot; estas cifras corresponden al recorrido HTML inicial.

La navegación Siguiente mediante Enter mostró la página 2 de 6 y su enlace Anterior. En la muestra móvil, el texto largo del medidor de QA produjo desbordamiento; se comprobó por separado Ordenar sin ese medidor: ancho interior 390 px y ancho de documento 375 px. No se atribuye ese efecto del instrumento a la interfaz productiva. Se restableció el viewport y se cerraron las pestañas temporales.

## Regresiones y evidencia

Se añadieron seis regresiones: catálogo limitado y completo entre páginas; borradores y aislamiento docente; consultas que no crecen con el total de tarjetas; revocación de permisos sobre la misma instancia; lectura simultánea de una publicación por alumnos distintos; y bloqueo de desactivación mientras se fija la publicación. La prueba previa de inicios distintos ahora usa también la representación textual del UUID en mayúsculas para comprobar que se normaliza la clave del bloqueo.

Antes de la última optimización pasaron 50 pruebas enfocadas, 686 completas y seis comprobaciones finales de concurrencia. La versión final, incluida la optimización de roles y la nueva regresión de revocación, pasó **687 pruebas completas** en PostgreSQL, en 267,142 segundos. Django, sincronización de migraciones y `git diff --check` no detectaron problemas; no hay cambios de esquema. No se modificó JavaScript productivo.

El [resumen estructurado de evidencia](evidencia-bloque5-resumen.json) conserva métricas y límites sin credenciales ni identificadores de cuentas. Los instrumentos y resultados locales se conservan fuera de Git: `private/qa_block5.py`, `private/qa_block5_settings.py`, `private/perf_server.py`, `private/perf_load.py`, `private/perf_paint.py`, `private/bloque5-load-baseline-*.json`, `private/bloque5-load-optimized-*.json`, `private/bloque5-profile-*.json` y `private/bloque5-paint-summary.json`.

Se detuvo el servidor de QA, se retiraron `qa_block5_20261217`, `test_qa_block5_20261217` y el directorio de fixture con sus sesiones, y se verificó su ausencia. Antes de retirar el original ficticio se comprobó su SHA-256. La evidencia de cierre se conserva en `private/qa-block5-20261217-evidence.json`, excluyendo las cookies de carga. Se conservaron la base habitual, sus cuentas y materiales, `.env` y los cambios locales anteriores. Sin commit, push ni merge.

## Configuración de despliegue a verificar

La conexión persistente es una opción de WSGI. Django documenta que cada hilo conserva su conexión, que el servidor de desarrollo no obtiene ese beneficio y que en ASGI debe deshabilitarse; el despliegue debe reservar conexiones para trabajadores, administración y mantenimiento. Véase [Django 5.2: conexiones persistentes](https://docs.djangoproject.com/en/5.2/ref/databases/#persistent-connections).

Ejemplo ficticio para un futuro entorno WSGI, conservando también los parámetros de cifrado que requiera su servidor:

```dotenv
DATABASE_URL=postgresql://USUARIO:CLAVE@HOST:5432/BASE?conn_max_age=60&conn_health_checks=True
```

Esto no instala un servidor de producción ni autoriza cambiar la configuración del colegio. El presupuesto de conexiones debe considerar procesos × hilos más servicios auxiliares; aumentar `max_connections` sin medir no resuelve por sí solo la capacidad.

## Límites

Los ensayos son ráfagas breves, con sesiones ya autenticadas y un conjunto acotado de datos. No incluyen generación con IA, correo externo, autenticación masiva, duración prolongada, cargas de Word/PDF concurrentes, red inestable ni distribución CDN. Tampoco miden disponibilidad, recuperación o el tiempo hasta que Godot queda completamente interactivo. Antes de afirmar 100 usuarios sin degradación relevante, se necesita acordar la latencia aceptable y repetir en infraestructura y dispositivos representativos.
