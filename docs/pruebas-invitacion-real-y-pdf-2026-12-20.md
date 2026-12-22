# Invitación real y generación desde PDF

Seguimiento posterior: la [continuación de generación desde PDF](generacion-desde-pdf-2026-12-21.md) obtuvo y verificó un borrador válido. Este documento conserva los resultados de la tanda anterior y del recorrido de invitación.

Fecha: 20 de diciembre de 2026. Continuación solicitada del cierre del prototipo. Pruebas locales con un docente ficticio y el correo adulto autorizado del usuario, sin alterar su cuenta de la plataforma habitual. Sin commit, push ni cambios en `.env`.

## Invitación: envío, recepción y bienvenida comprobados

Se preparó una base y almacenamiento separados, con origen `http://localhost:8001`. Desde el formulario docente se emitió una única invitación mediante el backend Resend configurado y el remitente de pruebas autorizado. La interfaz confirmó el envío.

El conector del correo del usuario encontró el mensaje en **INBOX**, con asunto «Invitación a Aprendo a mi Ritmo» y recepción a las **17:23:45 UTC**. Se comprobó que contenía el enlace de aceptación de esa copia local. No se guardaron el cuerpo, las cabeceras ni el enlace con token en este documento o en la evidencia pública, ni se alteraron etiquetas del buzón.

El enlace recibido abrió la bienvenida de la plataforma, identificó el correo invitado y presentó los dos campos de contraseña. La invitación siguió pendiente después de abrir y volver a cargar la página; continuaba existiendo solo el docente ficticio, sin crear anticipadamente la cuenta invitada.

**Aceptación e ingreso comprobados después de la intervención del usuario:** el usuario creó la contraseña y confirmó que pudo ingresar. La comprobación posterior encontró la invitación aceptada, la cuenta activa, el correo principal verificado y una sesión vigente del usuario invitado. La invitación usada dejó de estar disponible según su estado persistido. No se introdujo ni se consultó la contraseña mediante la automatización.

Al aceptar la invitación, la cuenta nueva tenía cero grupos y cero permisos directos, con `is_staff=False` e `is_superuser=False`. No podía publicar, invitar ni administrar cuentas. Su destino era `/accounts/pending/`, conforme al contrato de alta sin rol. En esa primera comprobación el usuario solo pidió revisar el estado; la habilitación solicitada posteriormente se registra a continuación. La cuenta habitual no cambió.

### Habilitación docente solicitada después

El usuario autorizó expresamente asignar el rol de profesor a esta cuenta temporal. Se añadió únicamente el grupo `docente`, conservando cero permisos directos, `is_staff=False` e `is_superuser=False`. La cuenta habitual no se modificó. El siguiente control con la misma sesión mostró correctamente el aviso de cambio de permisos; «Ir al inicio de la cuenta actual» abrió el panel docente sin pedir otra contraseña.

Se comprobaron en navegador Mis cursos, Adaptar actividades, Gestionar actividades, Revisar resultados y Enviar invitaciones; también los formularios de crear curso y subir actividad, sin enviarlos. El material y las propuestas del otro docente ficticio permanecen ocultos. Administración y Mi progreso estudiantil mostraron acceso denegado. Volver a la ruta de espera redirigió al inicio docente. El enlace de invitación usado mostró «Invitación no disponible».

Se conservan una invitación y tres solicitudes previas a Gemini, sin nuevos envíos, generaciones, cursos ni actividades. No se reprodujo un defecto nuevo en esta comprobación. El panel quedó abierto para el usuario y el servidor sigue en segundo plano. Esta habilitación completa el recorrido de invitación real hasta acceso docente en QA. No se cambió código de la aplicación ni se repitió la suite por la asignación; las 704 pruebas corresponden a la pasada técnica anterior.

## PDF real: conversión correcta, generación aún pendiente

Se cargó de nuevo el Word real `quema-de-secuencias-con-descripcion.docx`. El conversor aislado Docker/LibreOffice produjo un PDF privado de **15 páginas y 1.019.848 bytes**, con el mismo hash del derivado previamente revisado. Se renderizaron las páginas del tablero y las descripciones seleccionadas. Al cierre se confirmó el hash inalterado del Word y de su copia privada.

Se eligió PDF, con figuras, formato elegir y las seis ayudas. Se pidió trabajar dos secuencias del anexo, sin copiar sus cantidades al campo de texto del formulario: el documento adjunto debía aportar esos datos. Cada solicitud conservó en su instantánea la modalidad PDF, el identificador y el hash de la representación revisada. Se usó `gemini-3.5-flash` con perfil `minimal` únicamente en QA, un intento del SDK y sin simulador ni cambio de modelo.

| Intento real | Resultado | Tiempo del servicio |
| --- | --- | --- |
| 1 | `invalid_structure`: ocho diagnósticos de coherencia en figuras de ejercicios y ejemplo. Borrador en error, sin contenido utilizable. | 17,613 s |
| 2, explícito | `provider_unavailable`; sin propuesta. | 3,213 s |
| 3, explícito | `provider_unavailable`; sin propuesta. | 2,613 s |

Los diagnósticos del primer intento sitúan los errores dentro de las representaciones visuales, pero no identifican por sí solos cuál comprobación geométrica concreta se incumplió. No se conservó la respuesta cruda para reinterpretarla ni se inventó una corrección de cantidades. Los otros dos errores no conservaron un código HTTP específico; no se afirma que correspondan a cuota, sobrecarga u otra causa determinada.

Se detuvieron las llamadas tras tres intentos. Los reenvíos posteriores consultaron el resultado de la primera clave y **no generaron otra solicitud ni otro borrador**. No hubo propuestas aceptadas, actividades publicadas ni aprobación pedagógica. El original, su PDF y los tres estados de error se conservaron en QA. La generación satisfactoria desde el texto del Word, documentada en el recorrido anterior, no se presenta como éxito de esta prueba PDF.

## Corrección de la pantalla de errores

La pantalla mostraba rutas internas como `items.0.visual.sequence.frames.0.visual`, poco útiles para el docente. Se corrigieron:

- `adaptations/api.py`: añade mensajes del traductor seguro existente y un enlace de reintento generado por el servidor; conserva los diagnósticos técnicos de la API para compatibilidad.
- `adaptations/diagnostics.py`: distingue errores dentro de una figura de errores en el número de etapas e identifica el ejemplo por separado.
- `generation.js`: presenta una lista comprensible, sin copiar rutas ni contenido del proveedor, y «Preparar reintento explícito». El enlace no dispara generación.
- La región de estado usa un contenedor que admite listas. Se actualizó la versión del recurso para evitar caché antigua.

En navegador se consultó nuevamente el rechazo guardado. Aparecieron las indicaciones para «Ejercicio 1», «Ejercicio 2» y «El ejemplo», sobre cantidad, capacidad y posiciones. Se comprobó el enlace mediante Enter: abrió la preparación de otro intento, sin llamar a Gemini. No se relajaron esquemas, permisos, cuotas ni la revisión antes de publicar.

## Pruebas y estado final

La pasada final única sobre una base temporal limpia completó **704 pruebas Django/PostgreSQL correctas en 344,188 segundos**, incluida la nueva regresión del mensaje y el enlace. Las pruebas de correo usaron memoria y Gemini permaneció deshabilitado en ese ejecutor. Pasaron también los archivos JavaScript de generación, figuras y preparación; Django, dependencias, migraciones sin cambios y formato del diff.

Las primeras ejecuciones con la cuota QA de tres solicitudes y la ejecución interrumpida por solapamiento de dos ejecutores no se consideran aprobadas. Se corrigió la configuración exclusiva del ejecutor y se repitió una sola suite; no se cambiaron las cuotas de la aplicación para obtener el resultado. El entorno de la invitación no se afectó.

La base automática fue retirada al terminar. No quedaron contenedores temporales del conversor en la consulta final. Se conserva el servidor y la base QA para las pruebas manuales del usuario, con el rol docente ya habilitado. El servidor se reinició en segundo plano después de encontrarlo detenido al retomar la prueba. El cierre institucional, los dispositivos físicos y la validación PIE siguen separados de estas pruebas.

Evidencia saneada: `docs/evidencia-invitacion-y-pdf-resumen.json`. Los identificadores de trabajo permanecen en archivos privados ignorados por Git. El PDF sigue pendiente de obtener y revisar una propuesta válida. La invitación tiene comprobados envío, recepción, bienvenida, creación de cuenta, verificación de correo, ingreso y habilitación docente.
