# SPEC 11 — Servicio al cliente y soporte

Fecha: 15 de diciembre de 2026. Rama local: `codex/spec-11-servicio-al-cliente-y-soporte`, desde `ea48d87`. Se conservaron los cambios locales anteriores de actividades, sesiones y resultados. Sin commit, push ni merge.

## Resultado y uso

En **Soporte**, una cuenta activa y verificada de alumno, docente o administrador puede elegir un tema, escribir de 10 a 3000 caracteres y adjuntar una imagen opcional. El correo se dirige al destinatario configurado en el servidor. **Mensaje enviado** aparece después de la aceptación del transporte. No representa lectura ni resolución de la consulta.

La captura admite PNG, JPEG o WebP estáticos de hasta 5 MiB y 16 megapíxeles. Se comprueba el contenido real, se normaliza la orientación y se recodifica sin metadatos ni nombre de origen. No se recorta como una portada. El resultado también debe caber en 5 MiB; un archivo inválido no se omite para enviar el resto.

**Comprobar envío** consulta el resultado de una solicitud pendiente o incierta sin crear otro correo. No hay reenvíos automáticos. Los errores definitivos preparan una clave nueva para un intento manual; un resultado incierto conserva la clave original. Los errores mantienen categoría y texto. Con JavaScript también permanece la selección del archivo; después de un error en un POST nativo debe seleccionarse nuevamente.

## Implementación

- Aplicación `support`, migración `0001_initial` aplicada y rutas `accounts:support` y `accounts:support_status` bajo `/accounts/support/`.
- Presentación mediante formulario, vista previa local y diálogo nativo. Lógica de autorización, reservas y envío en el servicio; persistencia únicamente de metadatos técnicos en PostgreSQL.
- Clave firmada de una hora, vinculada a la cuenta. Una transacción breve bloquea al solicitante, comprueba límites y reserva el UUID. El proveedor se llama fuera de esa transacción. La misma clave y contenido devuelve el registro existente; contenido o dueño distintos se rechazan.
- Límites predeterminados: tres llamadas iniciadas por hora y diez por día. Incluyen rechazos; abrir páginas, repetir una clave y consultar estado no cuentan como otra llamada.
- Estados `processing`, `accepted`, `failed` y `unknown`. La reserva supera `EMAIL_TIMEOUT` con margen. Una reserva vencida queda incierta y no se revive con una respuesta tardía.
- Resend recibe cero o un adjunto local codificado en Base64 con nombre genérico. Se conservan validación de cabeceras, estados HTTP e identificador de aceptación. No se admiten cabeceras arbitrarias ni URL remotas de adjuntos.
- `Reply-To` proviene de la cuenta cuyo correo principal coincide y está verificado. El navegador no elige destinatario, remitente, solicitante ni estado. Los permisos docentes siguen independientes del acceso a Soporte.
- Navegación, administración, mapa, ayuda y tutorial actualizados. Solo se retiró la etiqueta «Solo tutorial» de Soporte; Mi progreso conserva su estado anterior.

## Pruebas automatizadas

La suite completa inicial pasó **629 pruebas en PostgreSQL, en 160,790 segundos**. Después se añadieron tres casos para el límite inclusivo de 5 MiB, caducidad de metadatos y cabeceras manipuladas; la pasada enfocada final pasó **65 pruebas, en 13,553 segundos**. La pasada completa final pasó **632 pruebas en PostgreSQL, en 175,958 segundos**, sin errores.

Comandos ejecutados:

```powershell
.\.venv\Scripts\python.exe manage.py test --noinput
.\.venv\Scripts\python.exe manage.py test support accounts.tests.test_resend accounts.tests.test_tutorials accounts.tests.test_tutorial_intro --noinput
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Se verificaron:

| Área | Evidencia |
| --- | --- |
| Identidad y permisos | Tres perfiles válidos, visitante, correo no verificado, rol pendiente/conflictivo, revocación, desactivación y principal que no coincide. Alumno sin acceso a adaptaciones, informes, gestión ni invitaciones. CSRF activo. |
| Formulario | Categoría y rango de mensaje; contenido de texto conservado sin interpretar HTML. Datos de destinatario/identidad enviados por el cliente no sustituyen la configuración. |
| Imagen | PNG/JPEG/WebP reales, orientación EXIF, metadatos eliminados, disco temporal, archivo dañado/vacío/ejecutable/SVG/GIF, animación, múltiples archivos, otro campo de archivo, tamaño y píxeles. |
| Transporte sustituido | Base64 coincide con los bytes de cada formato; nombre genérico y Reply-To. Rechazos de formato/MIME/cabeceras, cuota, credenciales, remitente, destinatario de pruebas, respuesta sin identificador y timeout. Ninguna llamada para entradas rechazadas. |
| Envío y estado | POST nativo con redirección, JSON, recarga, propietario, caducidad, rechazo definitivo, incertidumbre, respuesta tardía y consulta sin otro envío. Errores seguros sin respuesta cruda del proveedor. |
| Duplicados | Dos llamadas concurrentes reales sobre PostgreSQL: una entra al proveedor sin transacción abierta; la otra devuelve `processing`. Solo una llamada externa y una reserva. |
| Retención | Sin cuerpo, imagen, token ni nombre original en el registro. Limpieza en consulta/aplicación y cascada de la cuenta. |

La primera repetición con `--keepdb` encontró la base de pruebas vaciada por `TransactionTestCase`; se recreó exclusivamente `test_aprendo` con `--noinput`. No se vació la base de desarrollo. Las pasadas finales usaron base de pruebas nueva.

También pasaron **15 archivos de pruebas JavaScript** de preferencias, sesiones, tutorial, editor, generación, figuras, puentes y ejecución. `node --check support/static/support/contact.js` fue correcto. La revisión de Django, migraciones pendientes y `git diff --check` no indicó problemas.

## Navegador y accesibilidad local

Se utilizó un servidor aislado en `localhost:8001`, con Gemini deshabilitado, correo en memoria y tres cuentas ficticias temporales. El envío real se realizó por separado, con la configuración Resend habitual.

- Alumno: navegación a Soporte, vista previa y envío con PNG, confirmación, formulario vacío, rechazo de correo con texto e imagen conservados.
- Docente y administrador: apertura y envío aceptado; administrador con guía de Soporte aunque no tenga un rol educativo.
- Incertidumbre simulada: explicación explícita y **Comprobar envío**, sin ventana de éxito ni otra llamada de correo.
- Teclado: envío con Enter, foco inicial en Cerrar, cierre con botón/Escape y retorno del foco a **Enviar mensaje**. Se corrigió la devolución de foco al escuchar el evento `close` del diálogo.
- A 320 y 390 píxeles, con texto al 300 %, el ancho del documento coincidió con el área disponible, sin desbordamiento horizontal. El texto del formulario alcanzó 48 px. Alto contraste mostró tarjetas negras y texto blanco. Se restauraron preferencias y viewport al terminar.
- Sin JavaScript: el cliente HTTP comprueba POST–redirección–GET, confirmación textual, ausencia de otro envío al recargar y conservación del texto ante error.

Una interrupción de la conexión de automatización impidió completar un intento de seleccionar un archivo inválido; los rechazos de archivos se verificaron mediante pruebas de formulario y HTTP. La revisión visual se retomó y completó para los demás recorridos. No se declara auditoría WCAG integral ni prueba con lectores de pantalla o usuarios de la contraparte.

## Envío real y recepción

Se hizo **un envío real** con el identificador de texto ficticio `SPEC11_VALIDACION_20261215`, categoría Problema técnico y una figura PNG sin datos personales. Se usaron el remitente autorizado de pruebas `onboarding@resend.dev` y el correo dueño de Resend configurado en `.env`; no se cambió el proveedor ni su facturación.

Resend respondió **HTTP 200 con identificador** y el registro terminó `accepted`. Mediante el conector Gmail se comprobó la recepción en **INBOX**, a las **20:45:28 UTC** del 15 de diciembre, con asunto `[Soporte Aprendo a mi Ritmo] Problema técnico`, el texto ficticio completo, `Reply-To` de la cuenta docente ficticia y **`captura-soporte.png`, image/png, 1488 bytes**. No se envió una copia al solicitante ni se respondió al correo recibido. Esta comprobación acredita esa entrega de prueba, no la entrega garantizada de correos futuros.

Los identificadores técnicos de la prueba permanecen en un archivo privado ignorado por Git; no se incorporan la dirección personal, credenciales ni cabeceras del buzón a este informe. El correo recibido se conservó.

## Configuración y operación

Variables: `SUPPORT_TO_EMAIL`, `SUPPORT_REQUESTS_PER_HOUR`, `SUPPORT_REQUESTS_PER_DAY`, `SUPPORT_METADATA_RETENTION_DAYS` y la configuración de correo existente. `.env.example` solo contiene nombres y valores predeterminados. No hay dependencia nueva.

El backend de consola se rechaza para Soporte, evitando volcar la consulta en logs; el backend dummy tampoco puede confirmar un envío. Los errores se convierten en códigos locales y textos seguros. Los argumentos/campos sensibles se marcan para los informes de error de Django. En producción sigue siendo necesario configurar el registro y los límites de infraestructura; `DEBUG=True` no es un modo de producción.

`SupportSubmission` vence a los siete días por defecto. Programar diariamente `python manage.py purge_support_submissions --apply` en el entorno de despliegue. `--dry-run`, o sin opciones, solo consulta. El comando no manda correos. El vencimiento impide consultar los registros aunque la limpieza física todavía no se haya ejecutado. La retención del buzón es independiente.

La captura no crea un recurso en medios, candidatos visuales ni S3; los archivos de subida son temporales de la solicitud. Se retiraron las tres cuentas QA, sus sesiones, las ocho reservas de sus recorridos y los archivos de prueba. Las cuentas de demostración, actividades y publicaciones existentes se conservaron. El servidor aislado se detuvo y la plataforma habitual se reinició en `127.0.0.1:8000`; su acceso anónimo a Soporte redirige al login con `no-store`. El trabajador de preparación de documentos se mantuvo.

Para desplegar, configurar el destinatario institucional/remitente autorizado, programar la limpieza y permitir al menos 8 MiB de cuerpo multipart en proxy/WAF. La validación de imagen permanece en 5 MiB. No se probó infraestructura de producción, no se creó una tarea programada en el equipo personal y no se añadieron tickets, chat ni IA al soporte.
