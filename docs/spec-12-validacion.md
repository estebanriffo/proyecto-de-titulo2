# SPEC 12 — Validación de cursos y alumnos

Fecha: 15 de diciembre de 2026. Rama local `codex/spec-12-cursos-y-gestion-de-alumnos`, desde `772d961`. El usuario aprobó la SPEC y autorizó su implementación. No se hizo commit, push ni merge. La configuración personal `.vscode/` se conservó fuera de los cambios.

## Resultado

El docente crea un curso vacío desde **Mis cursos**, busca cuentas estudiantiles por correo completo y confirma los accesos antes de incorporarlas. Puede asignar actividades publicadas del mismo responsable, retirar integrantes o actividades y archivar el curso. Administración supervisa todos los cursos existentes; alumnos y otros docentes no acceden al padrón o gestión ajenos.

Las actividades admiten destinatarios individuales y por curso. La unión determina el acceso sin copiar los integrantes a `Activity.students`. Incorporar o retirar alumnos actualiza esa vía; otras asignaciones siguen vigentes. La actividad aparece una sola vez y conserva las ejecuciones por alumno, actividad y revisión.

La carga Godot y la preparación adaptable muestran los cursos vacíos explícitamente. Una copia adaptable conserva la revisión de cada curso en su preparación. Cambiar un padrón obliga a revisar los destinatarios antes de publicar. La revisión de Godot usa una instantánea firmada del padrón, ligada a la actividad y con vigencia de una hora. Ninguno de estos flujos publica automáticamente.

## Datos, permisos y compatibilidad

- Aplicación `courses`, con `Course`, `CourseMembership` y `CourseActivityAssignment`. Propietario único, nombres activos únicos por docente sin distinguir mayúsculas, relaciones únicas y revisión positiva.
- Migración `courses.0001_initial` aplicada a desarrollo. Crea tablas vacías; los datos QA se crearon posteriormente y se retiraron al terminar. No se migraron alumnos, actividades ni resultados habituales.
- `courses/services.py` deriva al actor de la base, comprueba propietario/rol/correo y ejecuta cambios bajo revisión optimista. Las confirmaciones son POST con CSRF. Un formulario obsoleto no sobrescribe y recibe 409.
- La búsqueda es POST por correo exacto, sin directorio inicial, sin correo en la URL y con mensaje genérico para cuentas no elegibles. No envía invitaciones. Los datos visibles del alumno se reducen al correo necesario para seleccionarlo.
- `activities/assignments.py` centraliza la autorización individual o por curso mediante subconsultas `Exists`. La vía por curso exige relación y pertenencia activas, propietario coincidente y docente habilitado.
- Catálogo, recursos privados, inicio/reanudación, respuestas, pistas, finalización, informes y evidencia emplean esa autorización. Se sustituyeron también los filtros exclusivos sobre destinatarios individuales de `learning/access.py`, `learning/analysis.py` y `LearningAnalysis._eligible_evidence`.
- Se comprueba que el correo principal verificado corresponde al de la cuenta al registrar resultados. Revocar una pertenencia no borra resultados: los oculta cuando ya no existe autorización vigente, conforme a las reglas anteriores.
- Las publicaciones anteriores sin claves de cursos siguen siendo válidas. Los nuevos borradores admiten `course_ids` y `course_revisions`; los cambios invalidan su rúbrica. No se reescriben contenidos ni publicaciones históricas.
- Una publicación Godot heredada sin destinatarios conserva su comportamiento técnico anterior, sin conceder acceso estudiantil. Los formularios nuevos exigen alumnos o cursos. Si una carga con cursos pierde todos esos destinos antes de revisar, se rechaza su publicación hasta corregirlos.
- No se cambiaron métricas, revisión de contenido, umbral de pistas, periodos de retención, proveedor ni exportaciones Godot.

## Concurrencia

La puerta transaccional de asignación es un bloqueo asesor PostgreSQL con clave fija del módulo. Las operaciones estudiantiles toman el bloqueo compartido antes de bloquear ejecuciones/eventos. Las mutaciones de curso y preparación/publicación toman el exclusivo antes de modificar destinatarios. La puerta se libera al terminar la transacción; no es una cola, servicio nuevo ni una llamada externa.

Las pruebas con conexiones independientes verificaron:

1. Dos incorporaciones sobre la misma revisión guardan una relación y devuelven un conflicto para la versión obsoleta.
2. Si el retiro obtiene primero el bloqueo, una respuesta posterior espera al commit y se rechaza sin crear evento.
3. Si la respuesta ya está admitida, termina y guarda su evento antes de que se confirme el retiro.

El bloqueo es deliberadamente conservador: un cambio de curso puede hacer esperar brevemente otras operaciones de asignación de la instancia. Las transacciones ordinarias son breves; la publicación conserva su transacción de instalación de archivos. No se midió el objetivo de 100 usuarios simultáneos ni se afirma escalabilidad de producción con esta evidencia.

## Pruebas automatizadas

Se añadieron **26 pruebas Django** de cursos, publicación y concurrencia. Una pasada enfocada de **59 pruebas** cubrió cursos, actividades, publicación adaptable y runtime. La pasada posterior de **30 pruebas** de cursos y transacciones de adaptación pasó en **10,732 segundos**, tras corregir la compatibilidad de la publicación antigua.

La pasada completa final pasó **658 pruebas en PostgreSQL en 283,022 segundos**. `manage.py check` no informó problemas y `makemigrations --check --dry-run` no encontró cambios pendientes. `git diff --check` también fue correcto.

Cobertura comprobada:

| Área | Casos |
| --- | --- |
| Cursos y roles | Propietario de sesión, curso vacío, edición, no-op, nombres repetidos, texto inválido, revisión obsoleta, administración, otro docente, alumno, visitante y conflicto de roles. |
| Integrantes | Búsqueda exacta sin incorporación automática; cuentas inactivas/no verificadas/incompatibles; pertenencia múltiple; repetición y reincorporación; unicidad SQL y cascada al eliminar la cuenta ficticia. |
| Acceso | Solo curso, curso más asignación individual, varios cursos, retiro, archivo, responsable sin rol válido y catálogo sin padrones ajenos. |
| Publicación | Curso vacío, destinos mixtos, JSON histórico, cursos ajenos, ausencia de destinos, padrón obsoleto, revisión Godot y revocación de un enlace firmado anterior. |
| Práctica e informes | Inicio/reanudación de una única ejecución, respuesta, finalización, preparación de evidencias, visibilidad docente, revocación y conservación de eventos. |
| HTTP | CSRF activo, confirmación obligatoria, GET sin mutaciones, respuesta 409, paginación estable y HEAD con `no-store`. |

Pasaron **16 archivos JavaScript**, incluida la nueva prueba de cursos sobre aviso de cambios pendientes, bloqueo de envío duplicado y recuperación de controles desde caché. También se ejecutó la prueba existente del protocolo y `node --check` del archivo nuevo.

Durante la primera validación se iniciaron por error dos suites sobre `test_aprendo`; la primera quedó invalidada y la segunda terminó sus casos pero encontró conflicto al retirar la base. Se detuvieron esas ejecuciones y las siguientes se realizaron en secuencia. La base de desarrollo no se borró. La pasada completa posterior detectó además una incompatibilidad real en una prueba antigua de publicación concurrente; se corrigió antes de la pasada enfocada de 30 casos y la completa final. Las ejecuciones invalidadas no se cuentan como aprobadas.

## Recorrido en navegador

Servidor temporal `localhost:8001`, con cuatro cuentas ficticias, una actividad ficticia y una exportación controlada existente `1.1.4`. Gemini deshabilitado y correo en memoria; no se ejecutó el trabajador de IA.

- Docente: abrió **Mis cursos**, creó «Matemáticas de prueba SPEC12», asignó una actividad publicada, buscó el correo y confirmó la incorporación viendo las actividades afectadas.
- Alumno: vio una sola tarjeta con el nombre de su curso, sin gestión docente ni correos de compañeros. Abrió la actividad autorizada únicamente por ese curso.
- Respondió las dos unidades HTML por teclado, cargó el iframe del Godot real y volvió a HTML. Finalizó correctamente; la base registró **una ejecución finalizada, dos eventos y un informe pendiente**. No se afirma una respuesta realizada dentro del Canvas.
- Docente: vio esa práctica como finalizada, con dos unidades resueltas e informe pendiente. No se generó una interpretación nueva de IA.
- Tras retirar al alumno mediante la pantalla del curso, su catálogo dejó de mostrar la actividad. Sus resultados se conservaron hasta la limpieza explícita de la fixture.
- Alumno por URL directa a gestión: acceso denegado. Otro docente: curso no encontrado, sin padrón expuesto. Administración: pudo abrir y archivar el curso, que pasó a revisión 5 y quedó en consulta sin formularios de mutación.
- A 320 y 390 píxeles, el detalle mantuvo el ancho del documento igual al disponible, **305/305 y 375/375 píxeles**, incluso con texto al 300 % y alto contraste. El campo de búsqueda alcanzó 48 px. Preferencias y viewport se restauraron.
- Se conservaron foco, controles nativos y formularios completos sin JavaScript; los recorridos nativos se verificaron también por HTTP. No se usaron gestos de arrastrar como único control.

La captura visual mostró una pantalla docente continua, con bloques de integrantes, actividades y archivo, usando los colores y tipografía existentes. No se cambió la identidad visual de las demás secciones.

Estas comprobaciones no acreditan accesibilidad integral, uso con lector de pantalla, dispositivos físicos ni validación pedagógica con la contraparte.

## Limpieza y operación

Se retiraron únicamente las cuatro cuentas temporales, sus sesiones, el curso, la actividad, adaptación, fuente y archivos propios, y la ejecución/informe/solicitud ficticios. Antes de retirarlos se comprobó que **ninguna solicitud externa había comenzado**. Se conservaron las cuentas de demostración, actividades/publicaciones habituales y plantillas controladas compartidas. El servidor temporal se detuvo.

Al actualizar una instalación se debe ejecutar `python manage.py migrate` antes de servir el código nuevo. No hay dependencias ni variables nuevas. La autorización del curso se evalúa en cada solicitud; un retiro no puede borrar datos ya descargados por el navegador.

No se incorporaron invitaciones desde cursos, colaboradores, transferencias, restauración, filtros de informes por grupo, calificaciones ni separación multiinstitución. La SPEC no acredita cumplimiento legal ni metas de carga del informe académico.

La plataforma habitual quedó iniciada en `127.0.0.1:8000`. La consulta anónima a `/courses/` devolvió 302 hacia el inicio de sesión con `Cache-Control: no-store`; las cuentas autorizadas acceden desde Mis cursos. El servidor temporal y sus sesiones se retiraron.
