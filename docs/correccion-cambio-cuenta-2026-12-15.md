# Cambio de cuenta y páginas docentes abiertas

Fecha: 15 de diciembre de 2026. Corrección sobre la rama de SPEC 10, sin commit ni subida automática.

## Fallo reproducido

El usuario observó secciones docentes desde la prueba de alumno. En el navegador había dos pestañas del mismo origen con una sesión compartida. Una conservaba el HTML de **Adaptar actividades**, abierto previamente como docente, aunque la sesión efectiva ya correspondía a `alumno.pruebas@aprendo.example`. Al navegar a Inicio mostró Estudiante; al solicitar nuevamente Adaptar actividades apareció **No tienes acceso a esta página**.

Se verificaron los indicadores de la cuenta ficticia: únicamente grupo estudiante, activa, correo verificado y sin `is_staff` ni `is_superuser`. Con esa identidad, invitaciones, gestionar/subir actividades, adaptaciones, resultados y administración devolvieron **403**. No se reprodujo autorización docente en el backend para ese alumno. El defecto comprobado fue la permanencia visual de contenido recibido en la sesión anterior.

El guardado de formularios ya comprobaba la identidad y renovaba CSRF antes de enviar. Sin embargo, esa protección no actualizaba las páginas abiertas al cambiar de cuenta en otra pestaña. `Cache-Control: no-store` tampoco elimina un DOM ya recibido.

## Corrección

- El estado de sesión incorpora `page_scope`, una huella HMAC opaca de usuario, grupos educativos/administrativos y condición de superusuario. El identificador de formularios sigue siendo estable al volver a autenticar la misma cuenta.
- Las páginas de la aplicación y de administración incorporan la misma comprobación de sesión. La vista previa se oculta al abandonar la pestaña; al volver, recuperar foco o restaurar una página se comprueba la identidad actual.
- Un aviso entre pestañas mediante `localStorage` acelera la comprobación. Solo almacena la huella opaca o `signed_out`, sin correo, credenciales ni CSRF. Ese aviso nunca autoriza: el desbloqueo depende de la respuesta del servidor.
- Cada 15 segundos se vuelve a consultar únicamente en pestañas visibles. Esto cubre cambios de permisos y navegadores sin almacenamiento disponible. La petición tiene un límite de 8 segundos.
- Si cambió la cuenta o el rol, expiró la sesión o no se puede verificar el acceso, el contenido anterior y sus controles quedan ocultos. Se puede ir al inicio de la cuenta actual o volver a autenticar la original y comprobar de nuevo.
- Los formularios y archivos seleccionados permanecen en memoria. No se fuerza una recarga ni se envía el trabajo bajo otra identidad. Las respuestas antiguas o abortadas no pueden desbloquear una comprobación posterior.
- La autorización de cada vista/API y la validación de sesión/CSRF de los formularios permanecen en el servidor. La protección visual no sustituye esos controles.

No hay nuevas tablas, migraciones, dependencias, claves ni llamadas al proveedor de IA. No se cambiaron roles, contraseñas, asignaciones o actividades del usuario.

## Validación

Pruebas enfocadas: **28 correctas** en PostgreSQL para identidad de páginas, sesión, accesibilidad y permisos. Las seis nuevas regresiones comprueban cambio de usuario/rol/superusuario, reautenticación, configuración de administración, acceso GET/POST restringido y cuentas sin verificación o inactivas.

La prueba JavaScript nueva comprueba ocultación de pestañas, cambio de cuenta/permisos, expiración, fallo de red, almacenamiento no disponible, restauración de página, conservación de texto/archivos y una carrera de respuestas tardías. Se conserva también la prueba anterior de formularios y renovación de CSRF.

En navegador real, con un servidor temporal en `localhost:8001`, Gemini deshabilitado y correo en memoria:

1. Se abrió un formulario docente y escribió un título ficticio sin enviarlo.
2. En otra pestaña se cerró la sesión y se inició como alumno de pruebas.
3. La pestaña original mostró **La cuenta o sus permisos cambiaron**. El encabezado docente estaba oculto y solo se podían usar las acciones de recuperación.
4. El alumno abrió directamente Gestionar actividades y recibió la página de denegación.
5. Se volvió a autenticar al docente en la segunda pestaña. **Volver a comprobar** recuperó el formulario y el título intacto, sin publicación ni envío de correos.
6. Se cerraron las sesiones y pestañas temporales. Las pestañas del usuario en `127.0.0.1` conservaron su sesión independiente.

Validación final: **596 pruebas Django correctas** con PostgreSQL (194,241 s),
**14 archivos de pruebas JavaScript correctos** y **23 comprobaciones del protocolo**.
`manage.py check`, `makemigrations --check --dry-run` y `git diff --check` correctos.
Se detuvo el servidor temporal y se reinició la plataforma en `127.0.0.1:8000`
para aplicar las plantillas y el estado de sesión nuevos. El trabajador de PDF
permanece activo. Los cambios quedan locales, sin commit, push ni merge.

## Uso y límites

Las pestañas normales de un mismo navegador y origen comparten la sesión. Para probar dos perfiles a la vez, usar ventanas/perfiles de navegador separados, por ejemplo docente en ventana normal y alumno en incógnito. Iniciar al docente en otra pestaña del mismo perfil cambia la sesión efectiva para todas ellas.

Las páginas cargadas antes de esta corrección deben actualizarse para incorporar el nuevo script. Sin JavaScript no hay bloqueo visual automático entre pestañas; los accesos y acciones siguen sujetos a permisos del backend. Ocultar el DOM conserva trabajo recuperable y no borra retroactivamente contenido que el navegador recibió legítimamente. No se presenta como aislamiento de usuarios del sistema operativo ni como una auditoría integral de seguridad o accesibilidad.
