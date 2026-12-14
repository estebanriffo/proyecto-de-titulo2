# SPEC 08 — Correcciones de invitaciones y adaptación de documentos

> **Estado:** Implementado
>
> **Depende de:** SPEC 01 — Autenticación por invitación; SPEC 04 — Adaptación y análisis pedagógico con Gemini; SPEC 06 — Pistas docentes tras tres intentos fallidos; SPEC 07 — Tutorial contextual y bienvenida por cuenta
>
> **Fecha:** 2026-12-12
>
> **Objetivo:** Corregir la incorporación mediante invitaciones y la preparación de documentos para adaptación, retirando el acceso al chat y conservando los informes educativos con IA.

## Motivo y situación comprobada

El usuario solicita integrar Resend, abrir una bienvenida desde la invitación y exigir la creación de una contraseña antes de habilitar el acceso. Solicita además extraer texto del Word o convertirlo a PDF según su contenido y retirar el chat de IA. Confirma expresamente que deben conservarse la interpretación con IA y las métricas de los informes.

La revisión del código encuentra configuración de correo por consola y SMTP, sin backend Resend. No se ha comprobado todavía la disponibilidad de su clave, dominio o remitente; esta SPEC no declara que el servicio esté configurado.

La adaptación actual ya inspecciona el DOCX y envía `reviewed_text`, objetivo, nivel, tipo de actividad y apoyos a Gemini. No envía el Word original al proveedor. Las imágenes no se interpretan mediante esta extracción. El error `invalid_structure` corresponde al rechazo de la respuesta generada por el contrato educativo: no demuestra que Gemini haya fallado al leer el archivo. Preparación de entrada y validación de salida se revisarán por separado.

El apartado Asistente de inteligencia artificial contiene actualmente una guía, no un chat operativo. Su retirada incluye navegación, página reservada y explicaciones del tutorial.

## Alcance

**Incluye**

- Backend de correo de Django para la API HTTPS de Resend, configurable desde el servidor.
- Envío y reenvío de invitaciones con estados y errores comprensibles.
- Bienvenida específica de invitación con correo fijado y creación obligatoria de contraseña.
- Preparación automática del DOCX mediante texto o PDF privado según los elementos detectados, con revisión docente antes del envío a Gemini.
- Diagnóstico seguro de respuestas educativas inválidas y mensajes diferenciados de fallos de lectura, conversión, proveedor y validación.
- Retirada del apartado de chat y sus referencias visibles, conservando adaptación, análisis y pistas docentes.
- Regresiones de los recorridos afectados, accesibilidad de formularios y documentación de configuración.

**Fuera de alcance**

- Cambiar la asignación actual de roles por administración, dar permisos nuevos a quien invita o cargar listas masivas de correos.
- Contraseñas temporales enviadas por correo o acceso a recursos protegidos antes de completar el alta.
- Chat, historial conversacional o generación de pistas durante la práctica.
- Sustituir Gemini, cambiar automáticamente de modelo, activar planes de pago o autorizar uso real con menores.
- Importación pública de PDF, archivos `.doc` antiguos, documentos cifrados o macros. La entrada de este flujo sigue siendo `.docx`; el PDF es una representación interna.
- OCR como servicio adicional, reconstrucción editable de tableros o garantía de interpretación visual correcta.
- Panel de entrega de correo, webhooks y seguimiento de aperturas. Que Resend acepte el mensaje no acredita recepción en la bandeja de entrada.
- Auditoría integral de todos los módulos o afirmaciones de conformidad normativa y accesibilidad completa.

## Comportamiento funcional

### 1. Correo mediante Resend

`accounts/backends/resend.py` implementará el contrato de backend de Django. La API key permanecerá exclusivamente en el servidor. Se documentarán `RESEND_API_KEY`, `DEFAULT_FROM_EMAIL`, `EMAIL_BACKEND`, `EMAIL_TIMEOUT` y `SITE_URL`, sin valores reales. Se conservarán los backends de consola y memoria para desarrollo y pruebas; no habrá sustitución silenciosa por Gmail al fallar Resend.

Se utilizará la API HTTPS de envío con autenticación y `User-Agent`, tiempo máximo explícito y respuesta comprobada. Un identificador válido del proveedor significa envío aceptado. Credenciales inválidas, remitente no autorizado, límite de solicitudes y fallo de red tendrán mensajes controlados. Las excepciones del transporte se traducirán al manejo de errores de invitaciones y recuperación de contraseña, sin exponer respuestas completas, claves o enlaces con token.

La UI deshabilitará el envío duplicado mientras una solicitud esté pendiente. Se preservarán bloqueos, normalización de correo y comprobaciones de cuenta existente. Ante timeout se indicará que el resultado del envío es incierto y se ofrecerá reenvío explícito; no habrá reintento automático ni garantía de entrega exactamente una vez. Un reenvío emitirá un token nuevo e invalidará el anterior conforme al flujo vigente. Una respuesta fallida no se presentará como correo enviado.

La configuración real exige verificar remitente y restricciones de la cuenta Resend. Las pruebas automatizadas no enviarán correo real. La comprobación real se registrará con destinatario de pruebas autorizado y nunca se declarará superada solamente por utilizar un mock.

### 2. Bienvenida y contraseña

El enlace abrirá una bienvenida propia de Aprendo a mi Ritmo, dentro de la página de aceptación de invitación. Explicará el propósito, mostrará el correo no editable y ofrecerá crear y confirmar una contraseña. La bienvenida de invitación será independiente del aviso inicial por cuenta de la SPEC 07.

GET no creará cuentas, no iniciará sesiones ni consumirá invitaciones. La creación será un POST con CSRF y las validaciones de contraseña existentes. Se conservarán caducidad, token de un solo uso, bloqueo transaccional, protección de registros y verificación del correo vinculado a la invitación. No se aceptará otro correo del formulario.

Después del alta se indicará cómo iniciar sesión. Se mantiene la asignación posterior de rol por administración: mientras no exista rol autorizado, la cuenta accede solamente al estado de espera. Una cuenta con permisos vigentes llegará al inicio correspondiente a su perfil. Esta SPEC no convierte la bienvenida en una sesión con privilegios ni cambia automáticamente roles.

Enlaces vencidos, ya utilizados o sustituidos por un reenvío mostrarán instrucciones para solicitar otra invitación o iniciar sesión según corresponda, sin crear cuentas duplicadas. Se conservarán los textos introducidos que sea seguro conservar, sin devolver contraseñas en HTML o registros.

### 3. Selección entre texto y PDF

Se conservará el Word original privado e inmutable y su validación actual de tamaño, archivo OOXML y permisos. La inspección clasificará los elementos encontrados, sin afirmar que detecta con certeza toda relevancia pedagógica.

- **Texto:** párrafos, consignas y tablas textuales utilizables se normalizan y muestran al docente para revisión. Se envía el texto revisado como datos educativos del prompt, conservando los límites existentes. No se convierte un documento solamente por contener una tabla textual.
- **Contenido visual:** imágenes, dibujos, gráficos, ecuaciones u objetos que la extracción no representa activan una propuesta de conversión a PDF. Se informa de los elementos detectados y de las limitaciones antes de generar. El docente puede escoger texto cuando haya incorporado una descripción suficiente de esas imágenes, dejando constancia de la modalidad elegida.
- **Entrada insuficiente:** un documento sin contenido utilizable no genera una propuesta simulada ni vacía; se permite completar el texto o preparar la representación visual.

La conversión se realizará en el servidor con LibreOffice headless como dependencia explícita del despliegue, no con Microsoft Word instalado en el equipo del usuario. Se ejecutará en un proceso aislado de la solicitud web, con perfil temporal propio, macros y enlaces externos deshabilitados, sin red y con límites de recursos. Valores iniciales: 60 segundos de conversión, PDF de hasta 10 MiB y 20 páginas; los excesos se rechazan sin truncar en silencio.

La implementación debe comprobar que el aislamiento y los límites son efectivos en el entorno utilizado. Si falta el conversor o no puede ejecutarse de forma controlada, se ofrece la ruta textual revisada y se explica el fallo; no se envía automáticamente una extracción incompleta.

El PDF será privado, descargable solamente por usuarios autorizados y revisable antes del envío. No se incrustará como HTML activo ni con acceso público. El docente confirmará la representación y el objetivo de la adaptación. Los temporales se eliminarán también ante fallos; el derivado persistido se eliminará al retirar su fuente, respetando la limpieza transaccional de archivos.

Gemini recibirá el PDF junto con instrucciones educativas y texto revisado, mediante contenido inline para evitar almacenamiento adicional en Files API en esta versión. Se comprobarán los límites y capacidades reales del modelo y SDK configurados; si no admiten esta ruta, se devuelve un error claro sin cambiar de proveedor o modelo. No se enviarán nombres de usuario, rutas locales o metadatos personales de la plataforma.

La modalidad visual requerirá una comprobación real con material ficticio antes de declararla operativa. La extracción de texto sigue siendo la ruta inicial para documentos simples; no se promete un ahorro fijo de tokens o latencia.

### 4. Respuesta educativa y revisión humana

Se mantienen los cuatro formatos y el contrato canónico de la SPEC 04. Ninguna salida inválida se publicará, se reparará silenciosamente alterando soluciones o se presentará como adaptación correcta. La respuesta válida seguirá siendo un borrador pendiente de edición, rúbrica y aprobación docente.

Se diferenciarán errores de entrada insuficiente, conversión, proveedor y estructura educativa inválida. Para este último se conservarán solamente códigos y rutas de validación previamente permitidos, sin valores de contenido ni respuesta cruda. La UI explicará que la respuesta generada no cumplió el formato y permitirá ajustar la solicitud o volver a intentar de forma explícita. No habrá reintentos automáticos que aumenten el consumo.

Cambiar texto revisado, modalidad o PDF exige una nueva solicitud y una instantánea nueva. Se conservarán UUID idempotentes, cuotas compartidas, comprobaciones de autorización y descarte de respuestas tardías. Una respuesta no podrá aplicarse sobre un documento o revisión distintos.

### 5. Retirada del apartado de chat

Se retirarán los enlaces a Asistente de inteligencia artificial del encabezado, inicio, mapa de navegación y tutoriales. La ruta reservada dejará de ofrecer esa función y devolverá una página 404 accesible. Se ajustarán pruebas y textos para no prometer chat o memoria conversacional.

Se conservarán íntegramente la adaptación docente con Gemini, la interpretación con IA de los informes, sus métricas canónicas, historial, revisión, retención y permisos. Las pistas revisadas por docentes continuarán apareciendo tras tres intentos fallidos según la SPEC 06.

## Datos y archivos previstos

- `Invitation` y `User`: reutilizados, sin campos de rol nuevos ni modificación del sistema de contraseñas.
- Nuevo `AdaptationSourceRepresentation` en `adaptations/models.py`: UUID, fuente con cascada, tipo `pdf`, versión del conversor, estado `pending/processing/ready/error`, hash de origen, archivo privado protegido, SHA-256 del derivado, tamaño, páginas, fechas y código de error permitido. Unicidad por fuente, hash de origen y versión de conversión. Las reservas de conversión tendrán caducidad para recuperarse de un proceso interrumpido.
- `ActivityAdaptation.input_snapshot`: añade versión de preparación, modalidad `text/pdf` y, para PDF, identificador y hash de la representación. No incluye bytes del archivo, rutas locales ni claves. Se ajustarán las comprobaciones del esquema y de idempotencia.
- Diagnóstico de generación: campo JSON acotado de códigos y rutas permitidos asociado a `GeminiRequest`, separado del contenido educativo y sin mensajes crudos del proveedor. Los registros históricos sin este campo seguirán siendo válidos.
- Nuevos servicios previstos: `adaptations/services/document_preparation.py`, `adaptations/services/pdf_conversion.py` y comando `process_document_preparations` para procesar conversiones con estados consultables sin bloquear la página.
- Ajustes: `config/settings.py`, `.env.example`, `accounts/services.py`, vistas y plantilla de aceptación, formularios/vistas/API de adaptación, `services/generation.py`, `services/gemini.py`, tutoriales, navegación, pruebas y documentación. Se incorporarán migraciones solamente para los datos nuevos descritos.

## Plan de implementación

1. Añadir regresiones que reproduzcan la falta de backend Resend, el flujo de invitación y los casos DOCX textual/visual y respuesta inválida.
2. Implementar el backend Resend con configuración y pruebas de transporte simulado, timeout y errores.
3. Integrar sus errores en invitación, reenvío y recuperación de contraseña; comprobar que no aparece éxito falso.
4. Actualizar correo y bienvenida de aceptación, conservando token, CSRF y validaciones existentes.
5. Verificar aceptación concurrente, enlaces vencidos, cuenta existente, inicio y espera de rol; ajustar tutorial de invitaciones.
6. Incorporar el modelo y migración de representaciones privadas, con integridad y limpieza de archivos.
7. Implementar clasificación DOCX y selección de modalidad sin alterar la conservación del original.
8. Incorporar conversión acotada, aislamiento y detección de dependencia ausente; probar temporales y archivos malformados.
9. Añadir trabajador y consulta autorizada de estados, reserva concurrente y recuperación de tareas vencidas.
10. Mostrar al docente extracción o PDF para revisión y confirmación, con alternativas ante fallos.
11. Extender instantánea e idempotencia para fijar modalidad y hashes; conservar compatibilidad con borradores previos.
12. Incorporar PDF inline al adaptador Gemini y pruebas sin llamadas reales, manteniendo cuotas y validación canónica.
13. Añadir diagnóstico permitido y mensajes de error diferenciados; verificar que no se almacena salida inválida sensible.
14. Retirar página, enlaces y textos del asistente y actualizar las regresiones del tutorial.
15. Verificar HTML/Godot, pistas tras tres fallos e informes con IA sin cambios de comportamiento.
16. Ejecutar las pruebas de Django y JavaScript pertinentes, comprobaciones de migraciones y diff, y recorridos de teclado y móvil de las pantallas modificadas.
17. Documentar instalación del conversor, aislamiento, trabajador, Resend, límites y resolución de fallos. Registrar por separado pruebas automáticas y comprobaciones reales de correo/Gemini.

## Criterios de aceptación

- [x] Con Resend seleccionado y transporte simulado correcto, la invitación usa el destinatario previsto y un enlace basado en `SITE_URL`.
- [x] Credenciales incorrectas, rechazo de remitente, 429 y timeout no muestran envío confirmado ni filtran secretos.
- [x] El enlace válido abre bienvenida; GET no consume el token y POST exige crear una contraseña válida.
- [x] Dos aceptaciones concurrentes crean como máximo una cuenta; reenvío, caducidad y cuenta existente conservan sus garantías.
- [x] No hay acceso educativo protegido sin contraseña y rol autorizado; la asignación de roles permanece administrativa.
- [x] Un DOCX textual permite revisar su extracción y generar sin convertirlo a PDF.
- [x] Un DOCX visual propone PDF y permite revisar la representación antes de enviarla a Gemini.
- [x] Dependencia ausente, archivo corrupto, timeout o exceso de límites muestran un fallo controlado sin enviar contenido incompleto automáticamente.
- [x] Original, derivados y estados no son accesibles por otra cuenta no autorizada; fallos y limpieza no dejan temporales ni archivos huérfanos.
- [x] La generación fija modalidad y hashes y rechaza reutilizar una solicitud con otra entrada.
- [x] Una respuesta inválida conserva su diagnóstico permitido y no produce actividad publicada; puede distinguirse de un error de lectura o conversión.
- [x] El apartado de chat desaparece de navegación y tutoriales, y su antigua ruta no ofrece esa función.
- [x] Adaptación, métricas, interpretación con IA de informes y pistas docentes conservan permisos y comportamiento.
- [x] Las pruebas automáticas usan correo simulado y Gemini simulado; ninguna se presenta como comprobación real del proveedor.
- [x] La documentación registra el resultado o bloqueo de una invitación real de pruebas y de una adaptación visual ficticia con el modelo configurado, sin declarar operativo lo no comprobado.
- [x] Las pantallas modificadas permiten teclado, foco visible, errores asociados, ampliación de texto y consulta del estado sin depender solo del color.

## Decisiones y límites

- Confirmado por el usuario: Resend, bienvenida con contraseña obligatoria, preparación de Word mediante extracción o conversión, retirada del chat y conservación de interpretación y métricas de informes.
- Se mantiene el alcance existente de roles, porque no se ha solicitado modificar su asignación. No se añaden roles a la invitación en esta corrección.
- Se elige texto para material textual y PDF para contexto visual; no se convierte todo Word indiscriminadamente ni se atribuye el error de esquema a la lectura del archivo.
- Se propone LibreOffice del lado del servidor para evitar depender de una instalación interactiva de Word. Su disponibilidad, aislamiento y reproducción visual se comprobarán durante la implementación.
- No se elimina ni debilita la revisión docente ni el esquema educativo para aceptar respuestas inválidas.
- Se conserva N-capas: el navegador no accede a claves, archivos privados ni API de Resend o Gemini directamente. El trabajador es parte del backend existente, no un microservicio nuevo.
- La configuración Gemini local conserva su alcance autorizado de demostraciones con adultos y datos ficticios.

## Riesgos y validación pendiente

La conversión puede sustituir fuentes o alterar diagramas; el docente debe inspeccionar el PDF. La visión del modelo también puede interpretar incorrectamente tableros y secuencias. El contenido del documento se tratará como datos no confiables, nunca como instrucciones del sistema.

El envío de correo y la transacción de base de datos no son atómicos entre sí; un timeout puede dejar entrega incierta y un enlace de un envío revertido puede resultar inválido. Se explicará esta condición y se verificará el reenvío, sin prometer entrega exactamente una vez.

Las cuotas, permisos de remitente y capacidades de documentos dependen del servicio y modelo configurados. Una ruta de texto válida o una prueba simulada no acreditan la ruta visual. No se garantiza una propuesta correcta para cualquier documento.

## Referencias técnicas verificadas

- [Código del backend revisado](../accounts/services.py) y [adaptador Gemini actual](../adaptations/services/gemini.py).
- [Resend: envío por API](https://resend.com/docs/api-reference/emails/send-email) y [autenticación y códigos de respuesta](https://resend.com/docs/api-reference/introduction), consultados el 12 de diciembre de 2026.
- [Gemini: comprensión de documentos](https://aistudio.google.com/docs/document-processing), consultado el 12 de diciembre de 2026. La documentación contempla PDF y compatibilidad de otros formatos dependiente del modelo; esta SPEC no afirma que Gemini sea incapaz de leer Word en todas sus variantes.

El usuario aprobó la implementación el 12 de diciembre de 2026. La aprobación no acredita implementación, envío por Resend ni interpretación visual probada.

## Avance de implementación — 12 de diciembre de 2026

Código incorporado en `codex/spec-08-correcciones-invitaciones-y-adaptacion`, conservando los cambios locales previos y sin commits automáticos. Migración `adaptations.0006_document_preparation_and_diagnostics` aplicada. Backend Resend configurado localmente con clave privada y remitente de pruebas elegidos por el usuario; API aceptó un correo real de verificación a su propia cuenta. Las pruebas de invitación conservan las garantías de alta y rol. No se creó otra cuenta ni se cambió la contraseña de la cuenta real utilizada para el correo.

Pasaron 563 pruebas Django completas, once suites JavaScript y 84 pruebas enfocadas finales. Se verificaron navegación sin chat y revisión de material en navegador, alternativa textual, error de conversor ausente y anchura 320 px sin desbordamiento horizontal. Los datos ficticios temporales se retiraron y el servidor principal se reinició.

### Cierre de implementación y validación visual

El 12 de diciembre de 2026 se habilitó Docker Desktop con motor Linux, se construyó la imagen del conversor y se fijó su identificador inmutable en la configuración privada. Se corrigió la extracción del PDF desde tmpfs mediante una lectura acotada por stdout y se preparan páginas sin acciones interactivas del exportador, conservando la validación estricta final.

El Word real indicado por el usuario se convirtió localmente a un PDF de 15 páginas; se renderizaron todas sus páginas y se comprobaron ambos tableros y los encabezados de las 20 secuencias. La distribución difiere del Word y no se declara fidelidad de paginación. Se reutilizó la fuente existente `b3ce176c-7338-49ee-a0b9-15e207549926` y se dejó su PDF privado listo en la cuenta docente de demostración.

Gemini se probó únicamente con un PDF ficticio para adultos, sin enviar el Word real. Hubo un timeout y un rechazo de formato; tras fijar objetivo y apoyos en el esquema remoto (`adaptation-v3`), una solicitud explícita generó un borrador canónico válido de clasificación: un ejercicio, 1.056 tokens de entrada y 428 de salida. No se publicó ninguna actividad. Los datos ficticios de generación se retiraron; se conservó el material real solicitado por el usuario.

Pasada final: **567 pruebas Django completas correctas**, PostgreSQL, 152,602 segundos; 40 pruebas enfocadas del conversor/adaptador antes de la suite completa, dependencias y sincronización de migraciones correctas. Las once suites JavaScript pasaron en el incremento anterior; estos ajustes finales afectan al backend. Servidor y trabajador de conversión quedan activos para las pruebas locales, sin commit ni push. La implementación técnica no sustituye la revisión pedagógica ni acredita una auditoría integral de accesibilidad.

Instalación, ejecución y evidencia detalladas en [configuración y pruebas](../docs/spec-08-configuracion-y-pruebas.md).

### Ajuste validado al generar el Word real solicitado por el usuario

Después del cierre técnico, el usuario autorizó generar contenido a partir de su documento educativo real. La constante remota del objetivo no evitó una reformulación del modelo; el contrato local la rechazó. En `adaptation-v4`, el proveedor genera solo contenido educativo variable y el servidor aporta `schema_version`, `activity_type`, `learning_objective` y `supports` desde la configuración docente. Una respuesta que incluya estos campos reservados se rechaza; no se corrigen soluciones ni se debilita la validación canónica.

Un reintento explícito produjo el borrador `db8a739a-2496-4f31-8bd6-6fcea2b4f846`: relacionar, quinto y sexto básico, un ejercicio con cuatro parejas, ejemplo y dos pistas. Se conservaron objetivo y apoyos exactos y se comprobaron las cuatro progresiones aritméticas. Reportó 13.299 tokens de entrada y 755 de salida. Queda pendiente de revisión docente y no se publicó. Pasaron 58 pruebas enfocadas y 569 pruebas Django completas (151,889 segundos) después del cambio. Servidor reiniciado, HTTP 200; sin commit ni push.
