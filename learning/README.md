# Resultados e informes pedagógicos

Módulo de negocio dentro de Django, con PostgreSQL y DRF con sesión/CSRF.
El navegador y el iframe no acceden directamente a la base de datos ni a Gemini.

La interfaz docente presenta prácticas con desglose de intentos, historial e
informes separados en métricas, interpretación, evidencias y revisión. Los estados
en curso, pendiente, error y sin datos explican qué está disponible; los detalles
técnicos permanecen desplegables. La ayuda aclara que no se conservan las opciones
elegidas ni el texto de respuestas. Ver la
[validación de interfaz del 15 de diciembre](../docs/interfaz-resultados-2026-12-15.md).

## Registro y contratos

`StudentActivityRun` fija estudiante de sesión, revisión, hash y manifiesto de
unidades de una publicación adaptable. Una clave UUID permite iniciar o reanudar
sin duplicar la ejecución. Reenviar esa clave después del cierre conserva la
ejecución original; una nueva práctica requiere otra clave.

`StudentInteractionEvent` acepta únicamente unidad, tipo, resultado booleano
calculado por el evaluador del servidor o índice de pista, secuencia y recepción
técnica. No conserva las selecciones recibidas, texto libre ni tiempo activo.
El UUID de evento deduplica reenvíos; reutilizarlo para otro evento produce conflicto.
Las API y el controlador compartido se documentan en el [README general](../README.md).

## Pistas docentes y umbral

La SPEC 06 reutiliza el contenido publicado y revisado. `learning/hints.py` deriva
el número de errores por `(run_id, unit_key)` de eventos `answer` incorrectos;
el umbral es tres. No añade tablas ni contadores persistidos. El manifiesto fija
cero pistas cuando el apoyo está deshabilitado.

`request_hint` autoriza y bloquea la ejecución, exige el umbral para consultas
nuevas y entrega el siguiente índice disponible. Un salto o una segunda clave
para una pista ya consultada produce conflicto sin crear otro evento. Un UUID
ya aceptado devuelve la pista original, también tras el cierre, mientras exista
autorización y vigencia. El cierre impide nuevas pistas.

`get_hint_state` recupera estado bajo el mismo bloqueo sin escribir. La API GET
`activities:hint_state` devuelve `run_id`, `status`, `sequence` y `units`. Cada
unidad incluye contador, disponibilidad, siguiente índice, agotamiento y textos
ya solicitados; nunca soluciones ni pistas todavía privadas. Inicio/reanudación,
respuesta y consulta de pista incorporan la misma proyección en `hint_state`.

El cliente descarta estados con secuencia antigua y respuestas de una práctica
anterior. Recupera el estado al recargar, retomar foco o alternar de modo. Los
UUID pendientes se conservan ante fallos de red. El texto de las pistas no se
guarda en almacenamiento del navegador. HTML y Godot comparten los eventos y
la ayuda se presenta fuera del iframe, sin cambiar su aislamiento.

Comprobaciones enfocadas:

```powershell
.\.venv\Scripts\python.exe manage.py test learning.tests.test_hints learning.tests.test_hint_api learning.tests.test_hint_transactions learning.tests.test_runtime
node learning/tests/hints-player.test.cjs
node learning/tests/player.test.cjs
node adaptations/tests/supports.test.cjs
```

El 2026-12-12 pasaron 36 pruebas enfocadas y 500 completas en PostgreSQL, además
de las comprobaciones JavaScript. La revisión en navegador utilizó únicamente
cuentas y actividades ficticias temporales, posteriormente retiradas.

## Cierre y análisis

`finish_run` cierra la ejecución y prepara una única solicitud persistente de
análisis en la misma transacción. No espera al proveedor. Si el destinatario
perdió autorización, conserva el cierre sin encolar sus datos.

`LearningAnalysis` conserva el corte, la referencia y hasta 19 ejecuciones previas
autorizadas, de un máximo de 10 actividades. La proyección usa referencias locales,
objetivos, formatos, apoyos y métricas calculadas en el servidor. Excluye identidades
de cuentas, UUID internos y fechas exactas. Esto no demuestra anonimización de
los textos educativos ni habilita su uso con datos reales de menores.

`aprendo.learning-analysis.v1` exige narrativa limitada, texto plano y referencias
conocidas. Una interpretación generada permanece pendiente de revisión humana.
Revisarla no cambia actividades ni permisos. El reintento explícito incrementa la
revisión y crea otra solicitud, conservando evidencia, corte y caducidad.

## Trabajador y cuotas

Desde la raíz del repositorio, con PostgreSQL y las migraciones aplicadas:

```powershell
.\.venv\Scripts\python.exe manage.py process_learning_analyses --once --limit 10
.\.venv\Scripts\python.exe manage.py process_learning_analyses
```

El primer comando procesa un lote; el segundo permanece en primer plano. No
instala un servicio ni una tarea del sistema. Para el simulador explícito, añadir
`--simulated` con `ADAPTATION_ALLOW_SIMULATED_PROVIDER=True`, usando datos ficticios.
Sin esa opción y con Gemini habilitado, el trabajador puede realizar llamadas
reales y consumir cuota. La configuración real local está autorizada solamente
para pruebas con adultos y material ficticio.

Adaptación y análisis comparten una llamada simultánea por destinatario y cuotas
móviles de 60 segundos y 24 horas: por defecto 3/minuto y 20/día. Las llamadas
iniciadas fallidas o desconocidas cuentan. Esperar cuota conserva la solicitud
pendiente; no se reintentan automáticamente llamadas ya iniciadas. La reserva
de análisis es de 120 segundos por defecto, superior al timeout de 45 segundos.

Las variables y sus valores predeterminados están en [`.env.example`](../.env.example).
Las claves permanecen en el servidor, fuera del repositorio y de los registros.

## Retención y limpieza

La retención se fija al crear: máximo 90 días y caducidad anterior si alguna
evidencia vence antes. Reanudar, finalizar, regenerar o revisar no renueva plazos.
Las consultas y el trabajador excluyen inmediatamente lo vencido.

```powershell
# Solo contar; no modifica la base de datos.
.\.venv\Scripts\python.exe manage.py purge_learning_data --dry-run
# Eliminar los registros vencidos en lotes transaccionales.
.\.venv\Scripts\python.exe manage.py purge_learning_data --batch-size 200
```

El comando elimina primero los informes vencidos y los dependientes de evidencia
vencida, incluso si el informe es más reciente. Después elimina ejecuciones,
eventos y claves de inicio; las solicitudes de análisis de todas las revisiones
se eliminan en cascada. Conserva cuentas, asignaciones, fuentes y actividades.
El lote admite 1 a 1000 ejecuciones; un informe dependiente nunca se conserva
parcialmente. Una transacción revierte el lote completo ante un fallo.

El trabajador limpia al iniciar y cada hora, comprobando también el plazo entre
solicitudes del lote. Una llamada en curso puede retrasar esa comprobación hasta
que termine o venza su timeout. Un bloqueo asesor PostgreSQL evita limpiezas
simultáneas; la que no consigue el bloqueo se aplaza al siguiente ciclo. Si la
limpieza elimina un análisis en curso, su respuesta se descarta.

Para operar sin depender de visitas a la página, el responsable del despliegue
debe mantener el trabajador bajo un supervisor con reinicio ante fallo, o
programar adicionalmente el comando de limpieza cada hora. Capturar la salida
de limpieza (fecha técnica y conteos, sin contenido ni identidades) y alertar si
no hay una limpieza completada durante más de una hora más el timeout y el
intervalo de consulta, o si el proceso termina con error. `--dry-run` permite
contrastar que no se acumulan datos vencidos. No se instaló un supervisor local
ni se verificó una instalación productiva en este incremento.

## Acceso desde la plataforma

Inicio docente → Adaptar actividades / Gestionar actividades / Revisar resultados.
El catálogo identifica publicaciones con registro y enlaza sus resultados mediante
`?activity=<uuid>`. El backend vuelve a autorizar ese filtro. Los paquetes habituales
sin instrumentación se muestran como no compatibles y no producen métricas.
El módulo general «Mi progreso» no formaba parte de la SPEC 04. La corrección
posterior lo conecta al historial propio vigente, con progreso por práctica,
resumen y enlaces para continuar, sin mostrar narrativas docentes ni otros alumnos.
Consultar [validación de Mi progreso](../docs/mi-progreso-del-alumno.md).

Ver [validación técnica y límites de accesibilidad](../docs/validacion-spec04.md).

## Concurrencia al iniciar una práctica

El inicio toma primero la puerta compartida de asignaciones, después un bloqueo
transaccional por estudiante/actividad y una lectura `FOR SHARE` de la publicación.
Así alumnos distintos pueden leer la misma actividad al mismo tiempo, mientras
sus cambios y su eliminación esperan. Los inicios del mismo alumno conservan una
única ejecución abierta y sus claves idempotentes. La creación directa del modelo
también fija la publicación con lectura compartida; PostgreSQL conserva el índice
único por estudiante, actividad y revisión. No se mantienen estos bloqueos durante
llamadas a IA. Consultar [pruebas de rendimiento](../docs/bloque-5-rendimiento-2026-12-17.md).

La [optimización posterior con 100 alumnos](../docs/mejora-rendimiento-100-usuarios-2026-12-17.md)
consulta la elegibilidad vigente mediante SQL y relaciona actividad/publicación en
una lectura nueva. Actualizar únicamente el cursor conserva permisos, instantánea,
caducidad, tipo, rango y monotonía; escribe solo el contador de la fila bloqueada.
La creación y otros cambios mantienen la validación completa. Las señales y el
rollback del evento junto con su cursor siguen activos; no hay caché de permisos.
