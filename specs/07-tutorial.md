# SPEC 07 · Tutorial contextual y bienvenida por cuenta

Revisión: 12 de diciembre de 2026. Rama `spec-07-tutorial`, desde SPEC 06, commit `951ed4c`.

## Alcance y evolución

La solicitud inicial habilitó Ver tutorial en el inicio y páginas de Mi progreso, Asistente de inteligencia artificial y Soporte limitadas a su tutorial. La actualización solicitada reemplaza la entrada por un sombrero de graduación junto al lector, explica la página actual y presenta un aviso inicial persistente por cuenta.

No se incorporan estadísticas de progreso, chat, solicitudes de soporte, envío de mensajes ni generación desde el tutorial. Solo el aviso añade persistencia: no se registran pasos completados, visitas ni tiempos.

## Botón y guías

El sombrero comparte la barra lateral con la bocina, con objetivos de 48 px y espacio reservado. La bocina queda encima del sombrero en una columna. Ambos globos (guía y aviso) flotan junto al sombrero con una punta que lo señala, sin desplazar la página al abrirse; se ajustan al alto disponible y permiten desplazamiento interno si el texto ampliado no cabe. El sombrero abre una explicación breve de la página actual: no hay preguntas, formularios, pasos, anterior/siguiente ni lista de secciones. La lectura de la guía no exige interacción. Cerrar tutorial o Escape la cierran y devuelven el foco al sombrero. Pulsar fuera o activar TTS no la cierra. El primer Escape termina el modo de lectura, y el siguiente cierra la guía o el aviso. Se conserva la guía textual sin JavaScript.

El aviso inicial usa un diálogo no modal: no vuelve inerte el resto de la página ni cubre los botones laterales. Su título y párrafos están disponibles para el selector de voz, sin habilitar la lectura de campos privados. Tiene cierre explícito y una opción para abrir la guía actual.

| Página | Explicación |
| --- | --- |
| Inicio | Un párrafo de orientación de los accesos por rol. |
| Actividades | Tarjetas asignadas, apertura y compatibilidad de resultados. |
| Actividad Godot convencional | Inicio, detención, Escape y ausencia de registro; revisión antes de publicar solo cuando corresponde. |
| Actividad adaptable | Respuestas, ejercicios, apoyos efectivamente habilitados, controles HTML/Godot y finalización. |
| Gestionar / Subir actividades | Consulta, datos, archivos, destinatarios y separación de carga/revisión. |
| Materiales / Preparar / Revisar material | Originales, borradores, validación, configuración y generación a petición. |
| Editor / Publicación / Previsualización | Edición y revisión, conflictos, portada/destinatarios, rúbrica y pruebas. |
| Resultados / Historial / Informe | Listas, paginación, evidencia, métricas, interpretación y revisión según el estado. |
| Invitaciones | Correo, comprobación y asignación posterior de rol por administración. |
| Ayuda / Mapa | Índice, orientación y destinos disponibles para la cuenta. |
| Mi progreso / Asistente / Soporte | Tutorial del espacio y de sus límites actuales; sin funciones futuras. |

Mi progreso sigue reservado a estudiantes; asistente/soporte a ambos roles educativos. Las guías docentes no se entregan a estudiantes. Cuentas no verificadas, sin rol o con roles educativos incompatibles no reciben el aviso. Las páginas de error no abren una guía de una función a la que no se accedió. La administración nativa queda fuera de esta guía educativa.

## Aviso inicial por cuenta

`User.tutorial_intro_seen` es una marca booleana no editable en formularios. La migración `accounts.0004_user_tutorial_intro_seen` está aplicada a la base local. Las cuentas existentes comienzan sin marca al incorporar esta función y reciben la introducción en su primera página educativa autorizada.

- GET de una página no consume la marca. Una vez cargados los controles, la página visible solicita mostrar el aviso mediante POST a `accounts:tutorial_intro`.
- El servidor comprueba sesión activa, rol educativo único, correo principal verificado, CSRF y el identificador firmado de la cuenta de la pestaña. No acepta otro usuario del cuerpo.
- Una actualización condicional de la fila concede una única autorización. Dos pestañas concurrentes reciben como máximo un permiso positivo. La marca no se reinicia al cerrar sesión, cambiar de navegador o de rol.
- Se espera a que la pestaña esté visible y a que otro diálogo se cierre. El aviso permite Entendido, Escape o abrir la guía actual. Al salir se cierra para no restaurarlo abierto desde caché.
- La marca representa la autorización de presentación, no una prueba de lectura humana. Ante una interrupción después de concederla no se garantiza que la persona haya alcanzado a ver el aviso. El sombrero y sus guías siguen disponibles.

Las cuentas de demostración recibieron el aviso durante la validación anterior. El 12 de diciembre el usuario solicitó reiniciar únicamente la marca de docente@aprendo.example para comprobar personalmente su próxima primera presentación. Esa operación puntual no cambia el comportamiento automático entre sesiones.

## Validación anterior al ajuste del 12 de diciembre

**517 pruebas Django completas correctas** con PostgreSQL 18 temporal en `127.0.0.1:55460`; 33 pruebas enfocadas de tutoriales, aviso y accesibilidad antes de la suite completa. Se comprobaron persistencia entre sesiones/clientes, separación de cuentas, concurrencia real, CSRF, rechazo de cuenta cambiada/rol inválido, GET sin escrituras, guías específicas y apoyos habilitados. La suite deshabilitó Gemini y usó correo en memoria.

Regresiones JavaScript correctas de guía y aviso: navegación/foco, cierres, autorización, cuenta/CSRF, error de red, pestaña oculta, otro diálogo y caché. Check, sincronización de migraciones y diff sin incidencias. La base habitual solo recibió la nueva columna y las marcas solicitadas al mostrar el aviso; no se modificó .env ni datos de actividades, contraseñas o roles.

En Chromium integrado se probaron ambos roles: aviso en ambas cuentas; apertura desde el aviso y cierre con Escape; no repetición tras recarga, navegación y nuevo inicio docente; guías distintas en gestión, subida, materiales, resultados, catálogo, contador y Mi progreso. El tutorial del contador no cargó su iframe. Ambos iconos permanecieron juntos a 320 px con fuente 300 %, espaciado y alto contraste, sin desbordamiento horizontal (scrollWidth 305); objetivos laterales de 48 px y controles de guía de al menos 44 px.

No se repitió una auditoría integral SENADIS: lector real, zoom real, dispositivos físicos y revisión del lenguaje por PIE mantienen sus pendientes. Se retiraron la instancia y registros temporales, conservando el servidor principal con PostgreSQL aprendo. Sin envíos reales de correo, llamadas a Gemini, commit ni push.

## Ajuste y validación del 12 de diciembre

Se reemplazó la navegación por pasos por párrafos concisos para cada página y rol. El aviso dejó de ser modal y sus textos se incorporaron al selector de voz; no hay cierre al pulsar fuera. La marca de primera presentación mantiene su protección y persistencia por cuenta.

Pasaron 26 pruebas enfocadas y **518 pruebas Django completas** en PostgreSQL 18 temporal (55470), sin correo real ni Gemini. Pasaron las regresiones JavaScript de guía/aviso, preferencias, accesibilidad y conservación de sesión. Check y migraciones sin cambios pendientes. El fixture DOM del lector pasó **31 pruebas** en el navegador integrado, incluyendo lectura del aviso no modal y permanencia al pulsar fuera, con plantilla y estilos reales. La voz del fixture es simulada; no certifica pronunciación ni lector de pantalla.

En la aplicación local se comprobaron los textos de inicio de estudiante/docente y Mi progreso, ausencia de controles de pasos y lectura del párrafo de la guía sin cerrarla. Ambas cuentas quedaron desconectadas antes de reiniciar, por solicitud explícita del usuario, únicamente `tutorial_intro_seen` del docente. La siguiente presentación se reserva para su comprobación personal: no volver a abrir una página educativa autenticada como docente después del reinicio. Se conserva la vista previa en la pantalla de acceso y se retiran el servidor del fixture y el PostgreSQL temporal. No se cambian contraseñas, roles ni actividades; no se hace commit ni push.

### Presentación en globo y botones verticales

La bocina queda encima del sombrero. La guía manual y el aviso usan un globo flotante con punta hacia ese botón; abrir no desplaza el documento. El anclaje sigue al botón cuando aparece Detener lectura o cambia el tamaño. A 320 px y fuente 100/300 % el documento mantuvo scrollWidth 305, con el globo dentro de la pantalla y desplazamiento interno. Se restauraron fuente y viewport después de comprobarlo. Pasaron las dos suites JS de tutorial/aviso, check/diff y las 31 pruebas DOM del lector. La suite Django completa anterior no se repitió para este ajuste visual. No se cambió la marca de aviso del docente.
