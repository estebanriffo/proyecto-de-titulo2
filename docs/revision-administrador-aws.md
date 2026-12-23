# Revisión del administrador en AWS

## Resultado y alcance

Se recorrieron 24 rutas base con la sesión real del administrador en Edge,
en `https://44.214.143.135`. El usuario creó su contraseña, confirmó su correo
y completó el inicio de sesión. El panel mostró la cuenta autenticada; el
servidor confirmó cuenta activa, superusuario, correo principal verificado e
inicio de sesión registrado.

No se encontraron errores visibles de acceso, navegación o carga en este
recorrido. La consulta de errores de consola del navegador devolvió una lista
vacía. Esta revisión no acredita todas las operaciones de escritura ni sustituye
un recorrido con alumnos, cursos, actividades publicadas e informes reales.

## Pantallas revisadas

Las rutas de detalle utilizaron la cuenta existente. `<id>` indica su
identificador; no se creó otra cuenta para las comprobaciones.

| Sección | Rutas base | Resultado observado |
| --- | --- | --- |
| Panel e índices | `/admin/`, `/admin/account/`, `/admin/accounts/` | Cargan los índices de usuarios y correos y los enlaces a las demás secciones. |
| Usuarios | `/admin/accounts/user/`, `/admin/accounts/user/<id>/change/`, `/admin/accounts/user/<id>/history/` | Listado, búsqueda por correo, ficha e historial accesibles. El historial vacío corresponde a la creación por consola. |
| Correos | `/admin/account/emailaddress/`, `/admin/account/emailaddress/add/` | El listado muestra principal y verificado. El filtro de verificados mantiene la cuenta y el formulario de alta carga. No se guardó ni alteró la verificación. |
| Inicio por perfil | `/accounts/home/` | Identifica Administración y presenta sus accesos. |
| Cursos | `/courses/` | Supervisión accesible; activos y archivados muestran estados vacíos coherentes. |
| Invitaciones | `/accounts/invitations/` | Formulario accesible; una entrada vacía queda bloqueada en el campo obligatorio, sin enviar correo. |
| Actividades | `/activities/manage/`, `/activities/upload/` | Listado vacío y formulario con portada, paquete y destinatarios accesibles. No se cargaron archivos. |
| Resultados | `/activities/results/` | Prácticas e informes muestran cero registros. La ayuda desplegable de interpretación abre correctamente. |
| Materiales | `/activities/adaptations/`, `/activities/adaptations/new/` | Materiales, propuestas, formatos y preparación del documento accesibles. No se generó otro borrador. |
| Elegir | `/activities/adaptations/preview/elegir/` | Seleccionar Animales para la oveja y comprobar devuelve retroalimentación correcta. |
| Relacionar | `/activities/adaptations/preview/relacionar/` | Las dos correspondencias del ejemplo se evalúan correctamente. |
| Clasificar | `/activities/adaptations/preview/clasificar/` | Las dos clasificaciones del ejemplo se evalúan correctamente. |
| Ordenar | `/activities/adaptations/preview/ordenar/` | Los botones Subir actualizan posiciones y anuncian el cambio; la secuencia correcta recibe retroalimentación positiva. |
| Soporte | `/accounts/support/` | Categorías, mensaje e imagen opcional presentes. La validación exige categoría y mensaje; no se envió una consulta. |
| Ayuda y navegación | `/ayuda/`, `/mapa-del-sitio/` | Contenido y accesos correspondientes al administrador disponibles. |
| Contraseña | `/admin/password_change/` | El formulario solicita contraseña anterior, nueva y confirmación. No se introdujeron credenciales ni se cambió la contraseña. |

## Godot y controles compartidos

En el ejemplo Elegir se activó la vista Godot. El estado pasó de Preparando
Godot a Actividad preparada y el Canvas mostró la consigna del ejemplo. Volver
a los controles de la página descargó esa vista y conservó la selección y su
retroalimentación en HTML. Esta observación acredita carga y alternancia, no
una auditoría completa del interior de Godot.

El panel Configuración abrió con sus campos y Escape lo cerró, devolviendo el
foco al botón que lo abrió. No se modificaron preferencias ni se reprodujo voz.

## Estado final y pendientes

La consulta final encontró una cuenta, cero invitaciones, actividades, fuentes,
borradores, ejecuciones estudiantiles, eventos, informes y cursos. Las respuestas
se realizaron exclusivamente en previsualizaciones ficticias, que no registran
resultados de estudiantes. No se guardaron roles, correos, cuentas ni contenido.
Caddy, ambos procesos web y ambos trabajadores seguían activos. Se dejó abierto
el índice administrativo con la sesión del usuario.

Quedan para pruebas funcionales con datos ficticios: asignar roles a otras
cuentas, crear y gestionar cursos, subir y adaptar un documento en el recorrido
web de AWS, aprobar y publicar, asignar la actividad, completarla como alumno
y revisar su informe. El envío y aceptación de una invitación a otra cuenta
también requiere ese recorrido; el remitente Resend actual es de pruebas.

La continuación con escrituras ficticias ya comprobó roles, cursos y publicación:
[59 comprobaciones y correcciones desplegadas](pruebas-cursos-publicacion-aws.md).
El estado vacío anterior corresponde exclusivamente a esta revisión inicial.
