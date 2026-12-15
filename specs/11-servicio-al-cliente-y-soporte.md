# SPEC 11 — Servicio al cliente y formulario de soporte

> **Estado:** Implementado (validación local; configuración de despliegue pendiente)
>
> **Depende de:** SPEC 01 — Autenticación por invitación; SPEC 02 — Inicio por rol; SPEC 05 — Personalización; SPEC 06 — Interfaz y requisitos SENADIS; SPEC 07 — Tutorial; SPEC 08 — Integración de Resend
>
> **Fecha:** 2026-12-15
>
> **Objetivo:** Permitir que los usuarios verificados envíen una consulta categorizada con una imagen opcional al correo de soporte y reciban una confirmación emergente cuando el envío sea aceptado.

## Contexto y decisiones confirmadas

El usuario solicita un formulario con categorías, una caja de texto y un apartado para subir imágenes. Al enviarlo debe aparecer un pop up de confirmación. El mensaje debe llegar al correo de la empresa para su revisión.

El usuario confirmó:

- Acceso para alumnos, docentes y administradores con sesión verificada.
- Uso temporal del correo dueño de la cuenta Resend para las pruebas.
- Una imagen opcional PNG, JPG/JPEG o WebP de hasta **5 MiB**.
- Atención mediante el correo de la empresa. No se incorpora un sistema de tickets ni chat.

El usuario aprobó explícitamente esta SPEC el 15 de diciembre de 2026 y autorizó su implementación. La aprobación no acredita resultados de implementación o pruebas.

### Estado real del repositorio

- `/accounts/support/` corresponde al nombre de URL `accounts:support` y utiliza `accounts.views.tutorial_section`. Solo muestra una guía.
- La navegación identifica Soporte como «Solo tutorial». Actualmente la guía contempla alumnos y docentes, no un formulario operativo para administradores.
- `accounts/backends/resend.py` ya envía mensajes mediante la API HTTPS de Resend. Comprueba la respuesta y distingue rechazo, cuota y envío incierto. **Actualmente rechaza los adjuntos**.
- Django dispone de sesiones, correo verificado, permisos por rol, CSRF y protección de formularios al cambiar de cuenta. La corrección de páginas antiguas está documentada en `docs/correccion-cambio-cuenta-2026-12-15.md`.
- La arquitectura continúa siendo Django/PostgreSQL en N-capas. El navegador no enviará correo directamente ni recibirá la clave de Resend.

## Alcance

**Incluye**

- Sustituir la reserva de Soporte por un formulario funcional conservando `/accounts/support/` y el nombre de URL existente.
- Selector obligatorio de categoría, mensaje obligatorio e imagen opcional.
- Vista previa local de la imagen, retirada antes de enviar y errores comprensibles por campo.
- Envío al destinatario de soporte configurado en el servidor mediante el backend Resend existente.
- Imagen adjunta al correo; no un enlace público al archivo.
- Confirmación emergente accesible después de un envío aceptado.
- Estados de validación, envío, éxito, rechazo, límite e incertidumbre, sin borrar el texto ante un fallo.
- Protección contra doble envío y reenvíos del mismo formulario.
- Adaptación de navegación, mapa, ayuda y tutorial para alumnos, docentes y administradores.
- Regresiones de permisos y correo, prueba local con datos ficticios y documentación de configuración.

**Fuera de alcance**

- Tickets con historial visible, panel de atención, asignación de agentes, conversación interna o seguimiento de resolución.
- Chat en vivo, chatbot, respuestas automáticas con IA y envío de consultas o imágenes a Gemini.
- Acceso público sin iniciar sesión, múltiples imágenes, documentos, audio o vídeo.
- Correo automático de copia o acuse al solicitante. La confirmación solicitada ocurre dentro de la plataforma.
- Responder desde la aplicación, recibir correos entrantes, webhooks de entrega o confirmación de lectura.
- Nuevos proveedores, cambios de facturación, plazos de respuesta garantizados o promesas de recepción en la bandeja de entrada.

## Formulario y experiencia

### Campos

| Campo | Regla propuesta |
| --- | --- |
| Categoría | Obligatoria. Acceso a la cuenta, Problema técnico, Actividades y contenido, Sugerencia u Otro. La selección inicial pide elegir un tema. |
| Mensaje | Texto plano obligatorio de 10 a 3000 caracteres después de retirar espacios exteriores. No admite HTML ejecutable ni se interpreta como instrucciones de IA. |
| Imagen | Opcional. Un archivo PNG, JPG/JPEG o WebP de hasta 5 MiB, sujeto a las comprobaciones descritas abajo. |
| Clave de envío | Valor oculto emitido y firmado por el servidor, vinculado a la cuenta y con vigencia de una hora. No es un dato que el usuario tenga que escribir. |

No se pedirán nombre, correo, curso ni diagnóstico. El correo de respuesta se obtiene de la cuenta verificada. La ayuda pedirá describir la página, la acción y el problema, sin incluir contraseñas, informes clínicos ni datos de otros estudiantes.

El botón será **Enviar mensaje**. Durante el envío indicará **Enviando…**, con estado anunciado y protección contra otro envío. No se impondrá un cronómetro al usuario.

### Confirmación emergente

Después de confirmar un resultado aceptado se abrirá un diálogo con el título **Mensaje enviado** y el texto **Tu mensaje se envió correctamente al correo de soporte**. Incluirá **Cerrar** y devolverá el foco a un control útil del formulario.

El diálogo debe tener nombre accesible, gestionar el foco y cerrarse con Escape. No se usarán alertas repetidas ni apertura automática del cliente de correo. La aceptación del proveedor no acredita entrega final, lectura o resolución por parte de la empresa.

Al confirmar el éxito se limpia el formulario y se prepara una clave nueva. Consultar una confirmación ya existente no vuelve a enviar un correo. Sin JavaScript, el envío usa POST–redirección–GET y muestra una confirmación textual equivalente.

### Errores y conexión

- Una categoría inválida, un mensaje vacío o una imagen rechazada se señalan junto al campo y en el resumen de errores. No se llama a Resend.
- Un fallo de correo no muestra el pop up de éxito ni borra categoría o mensaje.
- Con JavaScript, se conserva la selección del archivo mientras permanezca en el formulario. Tras un POST nativo fallido, se explica si el navegador requiere seleccionarlo otra vez; no se promete reconstruir un selector de archivos.
- Un timeout o respuesta ambigua muestra **No se pudo confirmar el envío. El mensaje podría haber sido enviado**. No se reenvía automáticamente.
- Cuando exista un envío en curso, **Comprobar envío** consulta su estado sin crear otro mensaje.
- Se conservan las comprobaciones de identidad al enviar y el bloqueo de una pestaña que pertenece a otra cuenta.

## Validación y tratamiento de la imagen

- Validar en el servidor cantidad de archivos, tamaño y formato real mediante Pillow. La extensión y el MIME declarados por el navegador no bastan.
- Rechazar imágenes dañadas, archivos vacíos, ejecutables renombrados, formatos no admitidos, animaciones y recursos de más de 16 megapíxeles.
- Normalizar la orientación y recodificar la imagen en un formato permitido, retirando metadatos innecesarios. El resultado adjunto también debe caber en 5 MiB. Si no cumple, solicitar otra imagen con un error específico.
- Mantener una resolución legible para capturas de errores. No reutilizar sin cambios el recorte/redimensionado de portadas de actividades, que tiene otro propósito.
- Generar un nombre de adjunto seguro, como `captura-soporte.png`, acorde con el formato real. No trasladar rutas o nombres originales a cabeceras o registros.
- Enviar los bytes validados como contenido del adjunto. No admitir URL aportadas por el usuario ni solicitar a Resend que descargue archivos remotos.
- No crear recursos públicos, candidatos visuales de actividades ni archivos permanentes en `media/` o S3 por este flujo. Cerrar y retirar los temporales al terminar cada solicitud.
- La imagen se envía al correo de soporte y puede permanecer en ese buzón según su gestión. No se presenta la eliminación de temporales locales como eliminación del correo recibido.

La API de Resend admite adjuntos mediante contenido y nombre; para archivos locales documenta la codificación Base64. Se ampliará el backend existente para esa representación, manteniendo el rechazo de tipos no admitidos y de cabeceras arbitrarias. Referencias consultadas el 15 de diciembre: [API de envío](https://resend.com/docs/api-reference/emails/send-email) y [adjuntos locales](https://resend.com/docs/dashboard/emails/attachments#send-attachments-from-a-local-file).

## Correo e integración

| Dato | Procedencia |
| --- | --- |
| Destinatario | `SUPPORT_TO_EMAIL`, configurado exclusivamente en el servidor. En pruebas será el correo dueño de la cuenta Resend ya identificado durante la configuración anterior. |
| Remitente | `DEFAULT_FROM_EMAIL`, autorizado para el backend configurado. No usar el correo del usuario como remitente. |
| Respuesta | `Reply-To` con el correo principal verificado de quien envía. No aceptarlo desde el cuerpo de la petición. |
| Asunto | Prefijo fijo de soporte y nombre local de la categoría. Sin texto libre del usuario en cabeceras. |
| Cuerpo | Categoría, mensaje y correo de contacto de la cuenta. Solo los datos necesarios para revisar y responder. |
| Adjunto | Cero o una imagen normalizada. Nunca se omite silenciosamente si el usuario eligió adjuntarla. |

Se utilizará `django.core.mail.EmailMessage` con `fail_silently=False`. El backend debe seguir validando cabeceras, estado HTTP e identificador de aceptación de Resend. El éxito local requiere que el envío devuelva un mensaje aceptado, no solo ausencia de una excepción.

La prueba real empleará el destinatario permitido de la cuenta Resend. No se habilitará un plan de pago ni se dará por verificado un remitente nuevo. La dirección real y la clave no se escribirán en esta SPEC, fixtures ni `.env.example`.

La configuración propuesta añade `SUPPORT_TO_EMAIL`. Si falta o es inválida, Soporte informa que no puede enviar y no llama al proveedor. No se usará un destinatario alternativo silencioso. Se conservarán los valores actuales de correo para invitaciones y recuperación.

## Datos e idempotencia

No se almacenará una bandeja de consultas en PostgreSQL. Se propone una aplicación Django `support` con un registro técnico temporal `SupportSubmission`, únicamente para deduplicar, limitar envíos y confirmar su resultado.

| Campo | Definición propuesta |
| --- | --- |
| `request_key` | UUID como clave primaria, derivado del valor firmado emitido por el servidor. |
| `submitted_by` | FK a `accounts.User`, con cascada al eliminar la cuenta. Se obtiene de la sesión. |
| `payload_digest` | HMAC del contenido normalizado, categoría e imagen para detectar reutilización de la clave con datos distintos. No almacena el mensaje ni los bytes. |
| `category` | Código de una categoría permitida. |
| `status` | `processing`, `accepted`, `failed` o `unknown`. Son estados técnicos, no estados de atención al cliente. |
| `error_code` | Código local permitido, sin respuesta cruda del proveedor. |
| Fechas | `created_at`, `started_at`, `finished_at`, `lease_expires_at` y `expires_at`. |

No se persistirán el cuerpo del mensaje, el nombre original, la imagen, el token firmado ni un historial de respuestas. Se propone una retención técnica de siete días y limpieza mediante `purge_support_submissions`, con consulta previa `--dry-run` y aplicación explícita. Esto no establece la retención del buzón de la empresa.

### Flujo de envío

1. GET entrega el formulario con una clave firmada para la cuenta actual. No guarda una consulta ni envía correo.
2. POST comprueba sesión, verificación, rol, CSRF, vigencia, campos e imagen.
3. Una transacción breve bloquea al solicitante y reserva `request_key`. La misma clave y contenido devuelve el estado existente. Contenido o propietario distintos producen conflicto.
4. Se propone un límite configurable de tres intentos por hora y diez por día por cuenta. Cuenta las llamadas iniciadas, incluidos sus fallos; consultar estado o reenviar una clave existente no consume otra reserva.
5. La llamada al proveedor ocurre fuera de la transacción. Su resultado actualiza el registro técnico correspondiente.
6. Una reserva sin resultado confirmado al vencer su plazo pasa a `unknown`; nunca genera un reenvío por sí sola. El plazo de reserva debe superar `EMAIL_TIMEOUT` con margen y respetar el límite HTTP configurado.
7. La confirmación emergente solo se habilita para un registro `accepted` de esa cuenta. El estado de otro usuario no es consultable.

Un error definitivo permite que el usuario prepare explícitamente otro intento conservando su texto. Un resultado incierto no se presenta como fallo definitivo. Consultar un envío o volver atrás no dispara un correo. No se enviará el mensaje desde una transacción abierta mientras se espera la red.

## Permisos, seguridad y accesibilidad

- Exigir una cuenta activa, correo principal verificado y rol válido de estudiante, docente o administrador. Los roles educativos incompatibles siguen bloqueados según las reglas del proyecto.
- Autorizar en el backend cada POST y consulta de estado. El usuario no elige solicitante, destinatario, remitente ni estado.
- Dar acceso al formulario propio no habilita gestionar actividades, resultados, cuentas o solicitudes de otras personas.
- Proteger GET/estado con `no-store` y evitar mensajes, imágenes y correos en logs. Aplicar los filtros y decoradores para datos sensibles que correspondan.
- No usar datos reales de menores en las pruebas. El formulario no debe solicitar ni generar diagnósticos.
- Conservar tipografía, ampliación, contraste, foco visible y navegación por teclado. Comprobar el formulario y diálogo a 320/390 píxeles, texto ampliado y preferencias existentes.
- Validar por separado los límites de subida del servidor web para que una imagen permitida no sea rechazada por una configuración inferior, considerando el resto del formulario.
- No afirmar cumplimiento legal o accesibilidad integral a partir de estas pruebas técnicas.

## Archivos y rutas previstos

| Archivo o área | Cambio previsto |
| --- | --- |
| `support/apps.py`, `models.py`, `migrations/0001_initial.py` | Aplicación y metadatos temporales de envío. |
| `support/forms.py`, `images.py` | Campos, categoría y validación/normalización de la imagen. |
| `support/services.py`, `views.py` | Permisos, reserva, deduplicación, correo y consulta de estado. |
| `support/management/commands/purge_support_submissions.py` | Limpieza de metadatos vencidos. No crea un trabajador de envío. |
| `templates/support/contact.html`, `templates/support/email/message.txt`, `support/static/support/` | Formulario, correo, vista previa y diálogo accesible. |
| `accounts/urls.py` | Conservar `accounts:support` en `/accounts/support/` y añadir `accounts:support_status` para la consulta técnica autorizada. |
| `accounts/access.py`, `context_processors.py`, `tutorials.py` | Regla de acceso de soporte y guía real, incluida administración. |
| `templates/shared/site_header.html`, mapa, ayuda y enlaces de administración | Retirar «Solo tutorial» únicamente de Soporte y habilitar sus accesos correctos por rol. |
| `accounts/backends/resend.py`, `accounts/tests/test_resend.py` | Transporte de adjuntos permitido, validaciones y regresión de mensajes existentes. |
| `config/settings.py`, `.env.example`, `README.md` | Registrar la aplicación y documentar destinatario, límites y limpieza sin valores privados. |
| `support/tests/`, `docs/spec-11-validacion.md` | Pruebas y evidencia de los recorridos y límites efectivamente comprobados. |

Las capas se mantienen dentro del servidor Django. No se añaden microservicios, CRM, proveedor de IA ni dependencia nueva de infraestructura.

## Plan de implementación

1. Registrar la base real y preparar fixtures ficticias. Confirmar el destinatario local desde la configuración, sin mostrar credenciales ni hacer envíos todavía.
2. Añadir la aplicación, modelo técnico, migración, permisos y límites. Verificar replays, propietarios y caducidad con PostgreSQL.
3. Implementar el formulario y validación de imagen. Probar los tres formatos válidos y los archivos rechazados antes de integrar correo.
4. Ampliar Resend para adjuntos locales seguros. Comprobar con dobles HTTP que un adjunto se representa correctamente y que invitaciones y recuperación conservan su comportamiento.
5. Incorporar el servicio de envío con reserva breve, llamada externa fuera de transacción y estados definitivos/inciertos. Verificar doble POST, límites, fallos y rollback.
6. Conectar la ruta existente a la nueva pantalla y añadir la consulta técnica de estado, manteniendo protección por recurso y CSRF.
7. Añadir vista previa, envío progresivo y confirmación emergente. Verificar también el recorrido nativo sin JavaScript y la conservación del texto ante error.
8. Actualizar navegación, administración, mapa, tutorial y ayuda. Probar que el acceso al soporte no entrega funciones docentes a los alumnos.
9. Añadir la limpieza técnica y documentar su ejecución periódica. Revisar que no quedan imágenes públicas o permanentes por el envío.
10. Ejecutar el recorrido completo con los tres roles ficticios, errores de correo e imagen, teclado y móvil. Hacer una prueba real al destinatario Resend autorizado cuando esté configurado, identificándola separadamente de los mocks y comprobando su recepción.
11. Completar `docs/spec-11-validacion.md` y la guía de uso. Mantener la SPEC en revisión hasta registrar qué criterios pasan y cuáles dependen del entorno; no presentar una prueba con correo en memoria como entrega real.

## Criterios de aceptación

- [x] Un alumno, docente y administrador activos y verificados pueden abrir Soporte; un visitante o cuenta sin autorización no puede enviar.
- [x] El acceso de alumno a Soporte no habilita gestionar actividades, adaptaciones, informes o cuentas, tampoco usando URL directa.
- [x] El formulario presenta las categorías, mensaje obligatorio e imagen opcional, sin pedir nuevamente identidad o correo.
- [x] Categorías desconocidas, mensajes fuera del rango y cabeceras manipuladas se rechazan sin llamar a Resend.
- [x] PNG, JPG/JPEG y WebP válidos de hasta 5 MiB pasan la validación; múltiples archivos, exceso de tamaño/píxeles, archivos dañados y formatos no admitidos se rechazan con mensajes específicos.
- [x] La imagen adjunta corresponde a los bytes validados y a su tipo real. No se omite ni se convierte en un recurso público.
- [x] El correo usa el destinatario configurado, un remitente autorizado y el `Reply-To` derivado de la cuenta verificada. Ninguno puede sobrescribirse desde el navegador.
- [x] Una aceptación confirmada abre «Mensaje enviado», con foco, cierre por botón/Escape y un formulario preparado para otra consulta.
- [x] Sin JavaScript aparece una confirmación textual equivalente y la recarga no repite el envío.
- [x] Un fallo, timeout o límite no abre el pop up de éxito. Se conserva el texto y se explica la situación del archivo seleccionado.
- [x] Dos POST concurrentes con la misma clave realizan como máximo una llamada. Reutilizarla con contenido u otra cuenta produce conflicto.
- [x] Las consultas de estado, replays y aperturas de página no envían mensajes ni consumen otra reserva. Un envío incierto no se reintenta automáticamente.
- [x] El registro técnico no guarda mensaje, imagen ni nombre original. Su limpieza y la eliminación de cuenta respetan las cascadas previstas.
- [x] Ningún log ni mensaje de error revela claves, cuerpos, capturas, destinatarios privados o respuestas crudas del proveedor.
- [x] Invitaciones y recuperación siguen funcionando sin adjuntos; las cabeceras arbitrarias o adjuntos no admitidos no se aceptan como efecto colateral del cambio.
- [x] Soporte deja de anunciar «Solo tutorial» y su guía coincide con el formulario; Mi progreso y otras reservas conservan su estado real.
- [x] Formulario, errores, selección de imagen y confirmación se usan por teclado y sin desbordamiento horizontal a 320/390 píxeles con preferencias ampliadas.
- [x] Las pruebas automatizadas aplicables pasan y la evidencia distingue correo en memoria, HTTP sustituido y entrega real comprobada.

## Decisiones y riesgos

- **Formulario por correo:** responde al alcance elegido y permite a la empresa atender desde su buzón. Se descartan tickets y chat en este incremento.
- **Una imagen de 5 MiB:** decisión del usuario. La restricción se valida en el servidor y se explica antes de elegir el archivo.
- **Identidad de sesión:** evita correos de respuesta falsificados y campos personales innecesarios.
- **Metadatos técnicos temporales:** propuestos para evitar correos duplicados y reconocer resultados inciertos, sin crear un historial de atención al cliente.
- **Confirmación tras aceptación:** distingue un correo aceptado de uno cuyo resultado no se pudo confirmar. No garantiza entrega final ni una respuesta de la empresa.
- **Resend existente:** se amplía su capacidad de adjuntos sin sustituir proveedor ni cambiar el remitente de los flujos actuales.

| Riesgo | Tratamiento previsto |
| --- | --- |
| Remitente o destinatario de prueba no permitidos | Detectar configuración y mostrar el error seguro existente. No afirmar que se envió ni cambiar a otra dirección. |
| Timeout después de que el proveedor aceptó el mensaje | Estado incierto, comprobación de la reserva y ningún reenvío automático. |
| Captura con datos personales innecesarios | Ayuda breve, imagen opcional, validación, temporales locales y pruebas solo con datos ficticios. |
| Correo con adjunto rechazado o filtrado | Mantener estados de aceptación/indeterminación honestos y comprobar la recepción en la prueba real. |
| Pestaña abierta bajo otra cuenta | Reutilizar las comprobaciones de sesión existentes y autorizar nuevamente en el backend. |

## Trabajo posterior

Quedan fuera los tickets, historial de conversaciones, respuestas dentro de la plataforma, chat, IA de soporte, adjuntos múltiples y confirmaciones de lectura. La implementación y la prueba real autorizadas se limitan al alcance y destinatario de pruebas acordados.

## Evidencia de implementación

Implementación y validación local registradas en [docs/spec-11-validacion.md](../docs/spec-11-validacion.md). Incluye PostgreSQL, dobles HTTP, tres perfiles en navegador, móvil y una entrega real recibida en Gmail con imagen. Los límites del despliegue, la programación de limpieza y la retención del buzón requieren configurar el entorno de producción; no constituyen funciones faltantes del formulario. No se hizo commit, push ni merge.
