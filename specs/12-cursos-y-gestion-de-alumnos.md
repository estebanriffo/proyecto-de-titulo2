# SPEC 12 — Cursos y gestión de alumnos

> **Estado:** Implementado (validación local)
>
> **Depende de:** SPEC 01 — Autenticación por invitación; SPEC 02 — Inicio por rol; SPEC 03 — Actividades de Godot; SPEC 04 — Adaptación y resultados; SPEC 07 — Tutorial; SPEC 09 — Actividades visuales y creación guiada
>
> **Fecha:** 2026-12-15
>
> **Objetivo:** Permitir que un docente organice alumnos registrados en cursos y asigne actividades al curso sin perder la asignación individual.

## Contexto y decisiones confirmadas

El usuario solicita que el profesor pueda crear cursos e incorporar determinados alumnos. Confirmó estas cuatro decisiones:

- Incorporar alumnos ya registrados, buscándolos por correo y seleccionándolos.
- Permitir que un alumno pertenezca a varios cursos.
- Asignar actividades al curso completo y conservar la asignación individual.
- Mantener un profesor responsable por curso y supervisión de administradores.

El usuario aprobó esta SPEC y autorizó su implementación el 15 de diciembre de 2026. Las reglas de acceso dinámico, archivo, publicación y presentación que siguen integran el alcance aprobado. La aprobación del documento comprende esas reglas y conserva las cuatro decisiones iniciales.

### Estado inicial comprobado antes de implementar

- No existe un modelo de curso. `activities.models.Activity.students` es una relación directa de alumnos autorizados.
- `activities/access.py:visible_activities` distingue administración, propietario docente y estudiante asignado a una actividad activa.
- Los formularios de carga y publicación ofrecen selección individual. La publicación adaptable guarda `student_ids` en `ActivityAdaptation.publication_settings` y exige una rúbrica humana sobre una revisión.
- Las comprobaciones de resultados no se limitan al catálogo. `learning/access.py`, `learning/analysis.py` y `LearningAnalysis._eligible_evidence` también consultan directamente `activity.students`.
- El inicio, los intentos, las pistas y la finalización vuelven a comprobar permisos. Las ejecuciones fijan actividad, alumno y revisión; no tienen un curso asociado.
- La publicación es inmutable en cuanto a contenido y revisión pedagógica. Los cursos no deben convertirse en una vía para modificarla sin revisión.
- No existe un modelo de institución que permita prometer aislamiento entre colegios. Este incremento organiza cursos dentro de la instancia actual; no implementa un sistema multiinstitución.

## Alcance

**Incluye**

- Sección docente **Mis cursos**, con listado, creación, edición del nombre y descripción, detalle y archivo.
- Incorporación y retiro de alumnos habilitados mediante búsqueda por correo exacto, sin un directorio general de cuentas.
- Pertenencia a varios cursos y prevención de incorporaciones duplicadas.
- Un propietario docente por curso, obtenido de la sesión al crear. Administración puede consultar y gestionar los cursos existentes.
- Asignación y retirada de actividades publicadas del mismo docente en sus cursos.
- Selección de cursos como destinatarios en la carga de Godot y en la preparación de una publicación adaptable.
- Conservación de los destinatarios individuales existentes, con acceso efectivo por cualquiera de las dos vías.
- Actualización coherente de permisos de catálogo, portada, archivos privados, ejecución y resultados.
- Identificación de los cursos propios en las tarjetas de actividades del alumno, sin mostrar compañeros ni crear otro panel estudiantil.
- Actualización de navegación, tutorial, ayuda y mapa del sitio.
- Migraciones compatibles, pruebas de aislamiento y concurrencia, y documentación de la validación realizada.

**Fuera de alcance**

- Invitar o crear cuentas desde el curso, inscripción pública, códigos para unirse y envío de correos por incorporación.
- Varios profesores responsables, profesores colaboradores, transferencia de propiedad o sustituciones docentes.
- Importación masiva, matrículas institucionales, apoderados, asistencia, calificaciones, calendario y cierre de año académico.
- Paneles nuevos de resultados, filtros por curso, promedios del grupo o atribución histórica de una ejecución a un curso.
- Cambios en métricas, retención, pistas, mecánicas educativas, Gemini o revisión pedagógica.
- Modificar datos reales de alumnos, migrarlos automáticamente a cursos o alterar las asignaciones actuales durante el despliegue.

## Reglas propuestas de funcionamiento

### Cursos

El docente abre **Mis cursos → Crear curso**. Escribe un nombre de 1–100 caracteres y una descripción opcional de hasta 300 caracteres, ambos de texto plano. El servidor asigna el propietario. No se solicitan diagnósticos, edades ni información familiar.

Un curso puede crearse sin alumnos ni actividades. Un nombre activo no se repite para el mismo propietario, ignorando mayúsculas y espacios exteriores. Otro docente puede usar el mismo nombre. Editar conserva el identificador.

**Archivar curso** requiere POST y confirmación. Conserva sus relaciones, pero deja de conceder acceso por ese curso. No borra cuentas, actividades ni resultados. En este incremento no hay borrado físico ni restauración desde la interfaz; si se necesita un grupo nuevo, se crea otro curso.

Un docente solo consulta y modifica sus cursos. El administrador puede supervisar todos y gestionar sus alumnos, actividades y archivo. La supervisión no cambia el propietario ni convierte un curso en contenido compartido entre docentes.

### Incorporación y retiro

La búsqueda pide el correo completo. Se normaliza como en las cuentas y se compara sin distinguir mayúsculas. Se realiza por POST con CSRF para evitar direcciones personales en la URL y en los registros de acceso habituales.

Solo se ofrecen cuentas activas con correo principal verificado, rol estudiante y sin roles docente/administrador ni privilegio de superusuario. Una búsqueda vacía no lista usuarios. La respuesta muestra únicamente el correo necesario para confirmar la selección. No expone invitaciones, cursos ajenos ni resultados.

Buscar no incorpora al alumno. **Añadir al curso** requiere una segunda acción explícita y vuelve a comprobar la elegibilidad en el servidor. Si la dirección no es elegible, se muestra un mensaje genérico sin revelar si la cuenta está pendiente, desactivada o tiene otro perfil. No se manda una invitación como alternativa silenciosa.

Una incorporación repetida conserva una sola pertenencia. **Retirar del curso** requiere confirmación e indica qué acceso se retirará. Reincorporar al mismo alumno reactiva la relación existente, sin duplicarla.

### Acceso dinámico y asignación individual

La propuesta utiliza el padrón vigente del curso, sin copiar sus integrantes a `Activity.students`:

| Situación | Resultado propuesto |
| --- | --- |
| Se incorpora un alumno a un curso activo | Obtiene acceso a las actividades activas asignadas a ese curso. La confirmación enumera las actividades afectadas. |
| Se retira un alumno | Pierde esa vía de acceso. Conserva una asignación individual o la pertenencia a otro curso que también autorice la actividad. |
| Se retira una actividad del curso | Se elimina únicamente el permiso otorgado por esa relación. |
| Se archiva el curso | Sus relaciones dejan de conceder acceso a todos los integrantes. |
| Una actividad se asigna por varias vías | Aparece una sola vez en el catálogo. |
| El curso no tiene alumnos | Puede conservar asignaciones, pero no concede acceso a nadie hasta una incorporación válida. |
| Un alumno se desactiva, pierde verificación o cambia a un perfil incompatible | Su pertenencia no le permite abrir ni responder actividades. |
| El propietario deja de ser un docente activo y verificado | El curso deja de conceder nuevos accesos mientras no cumpla esa condición. Administración conserva la supervisión. |

La fórmula de autorización estudiantil será: cuenta habilitada y actividad publicada/activa, junto con **asignación individual o pertenencia vigente a un curso habilitado con esa actividad asignada**. El curso, su propietario, la pertenencia y la relación con la actividad deben seguir habilitados al comprobar el permiso.

El retiro se aplica desde la siguiente solicitud al servidor. No se promete borrar contenido que el navegador ya descargó. Un alumno sin otra autorización no podrá continuar enviando respuestas, pedir pistas, consultar contenido privado ni finalizar mediante una URL antigua. El intento de retirar un permiso no borra sus resultados.

### Actividades y publicación

Un curso solo recibe actividades cuyo propietario coincide con su docente responsable. El administrador respeta esta relación al supervisar. No se asignan actividades de otro profesor ni se transfiere su propiedad.

En el detalle de un curso se eligen actividades ya publicadas y visibles para su responsable. Vincular o retirar una actividad requiere POST, confirmación y revisión vigente. No se duplican paquetes ni propuestas.

En **Subir actividad Godot** y **Revisar publicación**, los destinos se dividen en **Alumnos individuales** y **Cursos**. Debe existir al menos un destino válido. Se permite un curso activo vacío, mostrando que todavía no tiene destinatarios efectivos. La publicación sigue requiriendo revisión humana y no se activa por añadir un curso.

Cambiar destinatarios de un borrador aumenta su revisión e invalida la rúbrica, como ocurre actualmente. La preparación guarda también las revisiones de los cursos seleccionados. Si cambia un padrón antes de confirmar la publicación, se pide actualizar y revisar sus destinatarios; no se publica silenciosamente con una lista distinta.

Después de publicar, la administración de destinatarios por curso es un permiso externo sobre el contenido revisado. No modifica el JSON educativo, las soluciones, los apoyos, la revisión publicada ni los archivos. Añadir alumnos a un curso muestra los accesos que recibirán y pide confirmación adulta.

Los borradores y publicaciones anteriores sin cursos conservan su comportamiento. No se eliminan ni reinterpretan sus destinatarios individuales. No se reconstruye Godot por este incremento.

### Resultados y evidencias

Se sustituirán las comprobaciones que exigen exclusivamente `activity.students` por la autorización efectiva compartida. Esto incluye el catálogo y las comprobaciones internas de ejecuciones, informes, evidencias y trabajador de análisis.

Una pertenencia no permite consultar resultados de actividades de otro propietario. Los docentes conservan su ámbito actual y administración sus permisos existentes. La pérdida de autorización se comprueba también antes de generar o materializar un análisis, sin reintentar llamadas externas como efecto de este cambio.

Las ejecuciones siguen identificadas por alumno, actividad y revisión. Abrir la misma actividad desde dos cursos no crea dos ejecuciones abiertas ni duplica eventos. Las métricas, fechas de corte, referencias y caducidades no cambian. No se añade una etiqueta histórica de curso a datos anteriores ni se promete un informe por curso.

## Modelo de datos propuesto

Nueva aplicación Django `courses`, dentro de las capas existentes de presentación, negocio y persistencia. Los nombres de esta sección son propuestas de implementación del borrador.

| Modelo | Campos principales | Reglas |
| --- | --- | --- |
| `Course` | UUID `id`; FK `owner` a usuario; `name`; `description`; `is_active`; `revision`; `created_at`; `updated_at` | Propietario protegido, revisión positiva y nombre activo único por propietario sin distinguir mayúsculas. |
| `CourseMembership` | FK `course`; FK `student`; `is_active`; fechas de creación/actualización | Unicidad `(course, student)`. La baja desactiva; la reincorporación reactiva. Eliminar una cuenta elimina sus pertenencias por cascada. |
| `CourseActivityAssignment` | FK `course`; FK `activity`; `is_active`; fechas de creación/actualización | Unicidad `(course, activity)`. La retirada desactiva. El servicio comprueba propietario coincidente y publicación válida. |

No se añade una copia de correos ni datos personales a estas tablas. Las relaciones apuntan a cuentas y actividades existentes. Las validaciones que requieren consultar roles o propietarios se ejecutan en los servicios; no se presentan como restricciones SQL que puedan consultar otras tablas.

Crear, editar, archivar, cambiar integrantes o asignar/retirar actividades incrementa `Course.revision`. Un no-op no la incrementa. Los POST llevan la revisión mostrada. Un conflicto devuelve 409 y no sobrescribe cambios de otra pestaña. Las restricciones únicas resuelven duplicados incluso con solicitudes concurrentes.

`Activity.students` permanece como **asignación individual**. No se materializa en esa relación la unión de todos los cursos, porque perdería la procedencia y dificultaría retirar un permiso correctamente.

`ActivityAdaptation.publication_settings` admite las nuevas preparaciones con `student_ids`, `course_ids` y un mapa `course_revisions`, además de los campos existentes de portada. Los registros anteriores sin claves de cursos equivalen a listas vacías; no se reescribe el contenido de publicaciones históricas. La validación del destino pasa de «lista individual obligatoria» a «algún destino individual o curso válido».

La migración crea tablas vacías y restricciones. No agrega integrantes, propietarios ni cursos de demostración a datos existentes.

## Permisos y presentación

- Todas las pantallas requieren sesión, cuenta activa, correo principal verificado y perfil autorizado. Los conflictos entre roles educativos siguen bloqueados.
- El propietario siempre se deriva del servidor al crear un curso. Un campo manipulado no permite apropiarse de cursos o actividades.
- El alumno no accede a gestión de cursos, búsquedas de cuentas ni padrones, tampoco por URL directa. Solo ve las actividades autorizadas y los nombres de los cursos propios asociados a ellas.
- Los listados docentes se paginan de 25 en 25 y se separan activos/archivados. Los estados vacíos explican la siguiente acción.
- Un curso muestra nombre, descripción, responsable, cantidad de integrantes y actividades, con formularios de acciones separados y confirmaciones comprensibles.
- Los errores conservan el texto y la selección enviada cuando sea posible. Un conflicto muestra cómo recargar la versión vigente sin sobrescribir.
- Conservar navegación por teclado, foco visible, etiquetas, preferencias y diseño a 320/390 píxeles con texto ampliado. No depender exclusivamente de colores o arrastrar elementos.
- Respetar los controles existentes de sesión y cambio de cuenta. Las vistas autorizadas usan `no-store`; la búsqueda no expone correos en URLs ni mensajes de error.
- No se añaden llamadas a Gemini o Resend para crear cursos o cambiar integrantes.

## Archivos y rutas previstos

| Área | Cambio previsto |
| --- | --- |
| `courses/apps.py`, `models.py`, `migrations/0001_initial.py` | Aplicación, relaciones y restricciones. |
| `courses/access.py`, `services.py`, `forms.py`, `views.py`, `urls.py` | Propiedad, elegibilidad, revisión, búsqueda exacta, incorporación/retiro y asignaciones. |
| `courses/static/courses/courses.css`, `courses.js`; `templates/courses/` | Listado, detalle y edición accesibles, con alternativa sin JavaScript. |
| `config/settings.py`, `config/urls.py` | Registro de aplicación y rutas bajo `/courses/`. |
| `activities/access.py` y nuevo `activities/assignments.py` | Funciones compartidas para destinatarios efectivos y consultas de autorización, sin duplicación de resultados. |
| `activities/forms.py`, `packages.py`, `views.py`; plantillas de carga/catálogo | Cursos como destinos de Godot, publicación revisada y etiquetas de cursos propios. |
| `adaptations/forms.py`, `models.py`, `views.py`, `services/publishing.py`; plantillas de publicación | Destinos por curso, compatibilidad del JSON, revisiones y rúbrica. |
| `learning/access.py`, `models.py`, `services.py`, `analysis.py` | Sustituir condiciones exclusivas sobre `students`, conservar aislamiento y autorizar cada operación. Revisar también sus llamadores en API, runtime y trabajador. |
| `accounts/context_processors.py`, `tutorials.py`; cabecera, mapa, ayuda y administración | Acceso docente **Mis cursos**, supervisión administrativa y guía coherente. |
| `courses/tests/` y regresiones de `activities`, `adaptations`, `learning`, `accounts` | Pruebas de permisos, publicación, compatibilidad y carreras sobre PostgreSQL. |
| `README.md`, `docs/spec-12-validacion.md` | Uso, migración y evidencia efectiva, sin datos reales de alumnos. |

Rutas propuestas: `courses:list`, `courses:create`, `courses:detail`, `courses:edit`, `courses:archive`, `courses:student_search`, `courses:add_student`, `courses:remove_student`, `courses:assign_activity` y `courses:unassign_activity`. Las acciones reciben el UUID del curso y resuelven su propietario en el servidor. Consultar nunca ejecuta una mutación por GET.

## Plan de implementación

1. Registrar el estado inicial, localizar todos los controles directos de `Activity.students` y preparar pruebas ficticias de dos docentes, un administrador y varios alumnos. Mantener los datos existentes sin cambios.
2. Crear `courses`, sus modelos y migración con tablas vacías. Probar restricciones, pertenencia múltiple, cascadas y conservación de identificadores.
3. Incorporar los servicios de cursos con propietario de sesión, elegibilidad, revisión optimista, edición y archivo. Verificar aislamiento y POST concurrentes.
4. Construir listado, creación y edición. Añadir **Mis cursos** a la navegación autorizada y comprobar que las cuentas de alumno no pueden abrirlo.
5. Añadir búsqueda exacta por correo y alta/baja confirmadas. Probar entradas inválidas, duplicados, cambios de rol y conservación de formularios.
6. Introducir la consulta común de destinatarios efectivos y migrar todos sus consumidores, incluidos resultados/evidencias. Inicialmente no hay asignaciones por curso, de modo que el comportamiento individual se conserva. Probar permisos y órdenes de bloqueo antes de habilitar la nueva asignación.
7. Habilitar asignación/retirada de actividades ya publicadas desde el curso. Usar transacciones y un orden de bloqueo consistente para que las operaciones concurrentes de retiro y respuesta respeten el punto de autorización, sin interbloqueos. Verificar la pérdida de acceso y las vías alternativas.
8. Incorporar cursos a la carga/publicación de Godot. Mantener revisión humana, actividad inactiva durante preparación y selección individual opcional cuando exista un curso válido.
9. Incorporar cursos al borrador adaptable, su preparación y rúbrica. Probar JSON histórico, cambios de padrón entre preparación y publicación, y conservación del contenido inmutable.
10. Añadir etiquetas de cursos propios al catálogo estudiantil. Comprobar HTML y Godot con la misma actividad autorizada por varias vías, sin duplicar ejecuciones, respuestas ni informes.
11. Completar regresiones, teclado, tamaños móviles y cambio de cuenta. Registrar los resultados y límites efectivos en `docs/spec-12-validacion.md`, sin afirmar validación pedagógica ni accesibilidad integral.
12. Actualizar tutorial, ayuda, mapa y README para explicar incorporación, retiro, archivo y asignación individual frente a curso. Dejar la SPEC lista para revisión de sus criterios y documentar la migración sin altas automáticas.

## Criterios de aceptación

- [x] Un docente activo y verificado crea un curso con su propia identidad; no puede enviar otro propietario desde el navegador.
- [x] El curso vacío se guarda y puede completarse después. Nombre y descripción se validan sin ejecutar HTML.
- [x] Editar conserva el UUID; nombres activos repetidos del mismo propietario se rechazan sin afectar cursos de otros docentes.
- [x] Otro docente no puede consultar, modificar, archivar ni incorporar alumnos a un curso ajeno. Administración puede supervisar y gestionar todos los existentes.
- [x] Visitantes, alumnos, cuentas sin verificación y roles incompatibles no acceden a gestión, búsqueda ni padrones, incluso por URL directa.
- [x] La búsqueda exige el correo completo y no lista cuentas al abrirse o recibir un valor vacío. Las búsquedas no guardan correos en la URL.
- [x] Solo se incorpora una cuenta estudiantil activa, verificada y sin privilegios incompatibles. Buscar no incorpora ni envía correo.
- [x] Un alumno pertenece a varios cursos. La repetición o concurrencia de una incorporación no duplica la relación.
- [x] Un cambio sobre una revisión obsoleta devuelve 409 sin sobrescribir ni retirar permisos de otra versión.
- [x] Solo se asignan actividades publicadas del mismo propietario que el curso. Manipular IDs no permite compartir actividades ajenas.
- [x] Incorporar a un alumno habilita las actividades vigentes del curso, con confirmación previa de los accesos afectados.
- [x] Retirar alumno, actividad o archivar curso revoca esa vía de acceso. La asignación individual u otro curso válido siguen funcionando.
- [x] Sin otra autorización, el alumno retirado no consulta contenido/archivos/portada, envía respuestas, pide pistas ni finaliza desde rutas antiguas.
- [x] Una carrera entre retiro y respuesta tiene un orden de autorización verificable: una operación autorizada antes del retiro puede completarse; una admitida después no guarda un evento nuevo.
- [x] Una actividad concedida por varias vías aparece una sola vez y utiliza la ejecución abierta correspondiente a su alumno y revisión.
- [x] La carga/publicación admite individuos, cursos o ambos. Sin destinos se rechaza; un curso vacío se identifica explícitamente.
- [x] Cambiar destinos invalida la rúbrica del borrador. Un padrón modificado después de prepararlo exige revisar antes de publicar.
- [x] Publicaciones y JSON anteriores funcionan sin crear cursos ni cambiar asignaciones individuales. No se modifica contenido publicado al administrar el curso.
- [x] Una ejecución autorizada solo por curso puede producir sus resultados e informe bajo las reglas actuales; no se rechaza por faltar en `Activity.students`.
- [x] Membresías y retiros no exponen resultados de otro docente, borran eventos ni alteran métricas, caducidades o evidencias históricas.
- [x] El alumno solo ve nombres de sus cursos asociados a actividades, sin correos ni padrones de compañeros.
- [x] GET no crea cursos, incorpora alumnos, asigna actividades ni archiva. Los POST requieren CSRF y autorización vigente.
- [x] Las pantallas conservan teclado, foco, preferencias, alternativa sin JavaScript y ausencia de desbordamiento a 320/390 píxeles con texto ampliado.
- [x] Pasan las pruebas aplicables en PostgreSQL y JavaScript. La evidencia distingue comprobaciones automáticas, navegador y validaciones pendientes.
- [x] La migración no cambia el progreso ni incorpora usuarios a cursos. La configuración y los datos de prueba no incluyen identidades reales de menores.

## Decisiones tomadas y alternativas descartadas

- **Alumnos registrados y búsqueda por correo:** confirmado por el usuario. Se descarta ampliar invitaciones en este incremento.
- **Pertenencia múltiple y propietario único:** confirmado por el usuario. Colaboradores y transferencias quedan fuera.
- **Asignación por curso junto a la individual:** confirmado por el usuario. No se reemplaza la relación individual existente.
- **Permiso dinámico mediante relaciones separadas:** propuesta del borrador. Copiar integrantes a `Activity.students` impediría saber qué retirar sin dañar una asignación individual.
- **Archivo sin borrado físico:** propuesta que conserva referencias y resultados. No se elimina un alumno por retirarlo de un curso.
- **Misma actividad y misma ejecución:** evita inventar resultados por curso. Si se necesitan evaluaciones separadas por grupo, requieren definir otro alcance.
- **Sin filtros nuevos de informes:** la corrección del permiso es necesaria para que los alumnos de cursos funcionen; el análisis por grupo queda para otra SPEC.
- **Instancia actual, sin multiinstitución:** no existe la estructura necesaria para afirmar aislamiento entre colegios. Los cursos tampoco equivalen a los grupos de roles de Django.

## Riesgos y tratamiento

| Riesgo | Tratamiento propuesto |
| --- | --- |
| Actualizar solo el catálogo y dejar bloqueados intentos o informes | Inventariar y sustituir todas las comprobaciones directas del destinatario, con pruebas completas del recorrido. |
| Un retiro elimina también una asignación individual válida | Mantener relaciones y procedencia separadas; autorizar por la unión de las vías vigentes. |
| Una incorporación amplía acceso sin que el adulto lo advierta | Mostrar actividades afectadas y exigir confirmación; no añadir ni publicar mediante búsqueda. |
| El padrón cambia mientras se prepara una publicación | Revisión de curso vinculada a la preparación y comprobación bajo transacción al publicar. |
| Dos pestañas sobrescriben integrantes o bloquean la aplicación | Revisión optimista, restricciones únicas, bloqueos consistentes y pruebas de concurrencia real. |
| Búsqueda usada como directorio de cuentas | Correo exacto, acceso docente/administrativo, respuesta mínima y errores genéricos. |
| Confundir miembros actuales con un historial por curso | No atribuir resultados anteriores a un curso ni añadir filtros/promedios sin definir su semántica. |
| Registro de datos personales o uso de menores en pruebas | Sin correos en URLs, informes técnicos sin padrones y fixtures ficticias retiradas tras la validación. |

## Trabajo posterior

No se incluyen invitaciones desde cursos, inscripción por código, varios profesores responsables, transferencias, datos de apoderados, importaciones, calificaciones ni informes por grupo. Cualquiera de esas ampliaciones requiere su definición correspondiente. La implementación está autorizada. No se autorizan envíos, commit ni publicación automática de la rama.

## Evidencia de implementación

Se completaron los doce pasos: migración `courses.0001_initial` aplicada sin altas automáticas, cursos y destinatarios efectivos, controles de publicación y documentación. Pasaron 658 pruebas Django PostgreSQL, 16 archivos de pruebas JavaScript y las comprobaciones de Django, migraciones y diff. Se verificó el recorrido real con cuatro perfiles ficticios, respuesta HTML, carga Godot, resultados, retiro y archivo. Los datos QA fueron retirados y las cuentas habituales se conservaron. El alcance y las limitaciones están en [docs/spec-12-validacion.md](../docs/spec-12-validacion.md). No se hizo commit, push ni merge.
