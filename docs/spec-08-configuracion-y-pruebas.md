# SPEC 08 — Configuración y comprobaciones

## Correo

En el `.env` de la raíz del proyecto:

```dotenv
EMAIL_BACKEND=accounts.backends.resend.EmailBackend
RESEND_API_KEY=CLAVE_GUARDADA_SOLO_EN_EL_SERVIDOR
DEFAULT_FROM_EMAIL=Aprendo a mi Ritmo <remitente@dominio-autorizado.example>
EMAIL_TIMEOUT=10
SITE_URL=http://127.0.0.1:8000
```

Los valores son ejemplos. El remitente debe estar autorizado en Resend y los destinatarios deben cumplir las restricciones de esa cuenta. Usar el correo Gmail del destinatario como remitente no verifica un dominio en Resend. Reiniciar Django para leer cambios del archivo. No pegar claves en el chat ni incorporarlas a Git.

Las invitaciones usan el backend de correo de Django, al igual que recuperación de contraseña. Los mensajes incluyen el enlace de bienvenida con vigencia de 48 horas. La persona crea su contraseña y después inicia sesión; la asignación de rol sigue siendo administrativa. El aviso inicial del tutorial es independiente de esta bienvenida.

Una respuesta aceptada por la API no acredita entrega en la bandeja de entrada. No hay seguimiento de aperturas ni webhooks en esta SPEC. Un timeout puede dejar entrega incierta: se permite reenvío explícito, que invalida el enlace anterior, sin reintento automático.

Referencias: [envío de Resend](https://resend.com/docs/api-reference/emails/send-email), [autenticación y respuestas](https://resend.com/docs/api-reference/introduction).

## Preparación de Word

El original `.docx` permanece privado e inmutable. Se conserva la validación de 10 MiB y OOXML. Los documentos textuales siguen la ruta de extracción revisada y no necesitan LibreOffice. Los que contienen imágenes, dibujos u objetos proponen PDF. También es posible describir esos elementos en texto y confirmar que la descripción es suficiente.

Un Word compuesto solo de imágenes puede cargarse; no se permite generar con texto vacío en modalidad textual. La detección es orientativa y la revisión humana sigue siendo obligatoria. La modalidad PDF requiere descargar la representación preparada y confirmar su revisión. El backend fija su identificador y SHA-256 en la instantánea de la solicitud.

La conversión utiliza LibreOffice dentro de Docker, con red deshabilitada, usuario sin privilegios, sistema de archivos de solo lectura, directorios temporales acotados y límites de CPU, memoria, procesos y tamaño. No se ejecuta la instalación interactiva de LibreOffice del host. Esto evita que un documento subido disponga de acceso a la red y archivos del servidor. Los resultados contienen como máximo 20 páginas y 10 MiB; no se truncan automáticamente.

Se ofrece un Dockerfile en `deploy/document-converter/`. El administrador debe construir y revisar la imagen en un equipo con Docker, instalar las fuentes apropiadas y registrar el digest de la imagen resultante. La aplicación nunca descarga imágenes automáticamente. Puede configurarse un digest de registro o un ID local inmutable:

```dotenv
DOCUMENT_CONVERTER_IMAGE=sha256:DIGEST_REAL_DE_64_CARACTERES
DOCUMENT_DOCKER_EXECUTABLE=docker
```

Los comandos de construcción se ejecutan desde la raíz del repositorio, cuando Docker esté instalado:

```powershell
docker build -t aprendo-document-converter:local deploy/document-converter
docker image inspect aprendo-document-converter:local --format '{{.Id}}'
```

El valor devuelto por el segundo comando se guarda en `.env`. Si el proceso de Django no recibió el PATH actualizado al instalar Docker Desktop, `DOCUMENT_DOCKER_EXECUTABLE` permite indicar su ruta absoluta. La app añade el directorio del ejecutable al entorno de sus procesos Docker, para encontrar también el ayudante de credenciales. La conversión debe validarse en el sistema operativo de destino. El montaje de solo lectura de los dos archivos debe estar disponible para Docker. El contenedor no recibe claves ni directorios del proyecto.

Aplicar las migraciones y ejecutar el trabajador del backend, en otra terminal:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py process_document_preparations
```

Para procesar una sola tanda: `process_document_preparations --once --limit 10`. Los procesos interrumpidos quedan en error al vencer la reserva de dos minutos y se pueden solicitar nuevamente. El token de reserva impide que una respuesta antigua se aplique a una preparación posterior. La web permite actualizar el estado manualmente y conserva la extracción textual si el conversor falla.

Las representaciones terminadas son inmutables; una versión nueva del conversor crea otra representación. Las descargas exigen sesión, correo verificado y permisos de la fuente. No hay URL pública. El PDF se descarga como adjunto con CSP restrictiva, sin incrustarlo como contenido activo. El borrado de la fuente elimina su derivado después del commit; un rollback conserva el archivo.

## Generación e informes

El adaptador envía el PDF inline junto al contexto educativo; no utiliza Files API. La capacidad efectiva depende del modelo y SDK configurados. No cambia de modelo ni activa pagos al fallar. La prueba visual real requiere conversor operativo y datos ficticios. Referencia: [comprensión de documentos de Gemini](https://aistudio.google.com/docs/document-processing).

El prompt `adaptation-v4` explica los límites locales de los cuatro formatos además del esquema estructurado. La respuesta remota excluye versión, formato, objetivo y apoyos: el servidor aporta estos campos desde la configuración docente antes de validar el contenido completo. Si el proveedor intenta incluirlos, se rechaza la salida. No se reparan soluciones ni se omiten controles canónicos. Se distinguen fallos de preparación y del proveedor; `invalid_structure` conserva como máximo ocho códigos y rutas permitidos, sin texto generado ni valores de entrada, y diferencia JSON inválido de cambios en la configuración.

Las solicitudes textuales históricas conservan su idempotencia al no exigirles retrospectivamente metadatos de preparación. Las nuevas fijan versión y modalidad. Cambiar contenido o modalidad exige una clave nueva. Los reintentos siguen siendo explícitos y sujetos a cuotas.

Se retira el apartado Asistente y su ruta, enlaces y tutoriales. Se conservan la adaptación, la interpretación de informes con IA, sus métricas, la revisión y las pistas docentes tras tres intentos fallidos.

## Registro de validación

Fecha: 12 de diciembre de 2026. Esta sección se completa con resultados observados; no debe interpretarse una simulación como entrega de correo ni lectura real de un PDF por Gemini.

- Primera pasada enfocada: 51 pruebas Django correctas en PostgreSQL, con Resend y generación simulados.
- Once suites JavaScript existentes correctas tras añadir la modalidad documental y retirar referencias de navegación.
- LibreOffice detectado en `C:\Program Files\LibreOffice\program\soffice.exe`.
- Docker y conversor aislado no detectados inicialmente: conversión real y adaptación visual real pendientes.
- Suite completa: **563 pruebas correctas**, PostgreSQL local, 156,877 segundos. Django, sincronización de migraciones y dependencias correctos; `adaptations.0006_document_preparation_and_diagnostics` aplicada. Tras los últimos ajustes pasaron **84 pruebas enfocadas** adicionales.
- Pruebas del transporte PDF inline y flags del conversor: correctas sin invocar proveedores ni Docker. Los resultados simulados no acreditan conversión real.
- Navegador con cuenta ficticia temporal: inicio docente sin asistente, aviso de conversor no disponible, selección de texto y confirmación, revisión de configuración por teclado y anchura 320 px sin desbordamiento horizontal (scrollWidth/clientWidth 305). Cuenta y Word temporales retirados; no se consumió el aviso inicial del docente de demostración.
- La clave Resend fue guardada por el usuario y se normalizó el nombre a `RESEND_API_KEY` para Linux. `.env` quedó con backend Resend y remitente `onboarding@resend.dev`, por elección del usuario.
- El primer destinatario fue rechazado por la restricción de remitentes de prueba; se añadió un mensaje distinto al de clave inválida, sin revelar datos del proveedor.
- Resend aceptó un correo real de verificación a la dirección de su cuenta indicada por el usuario. Esa dirección ya existía en la plataforma: no se emitió una nueva invitación ni se modificaron contraseña o roles. La aceptación de API no acredita recepción en bandeja; el enlace de invitación se verificó mediante pruebas automatizadas.
- Servidor principal reiniciado en `http://127.0.0.1:8000/`. Sin commit ni push.

### Cierre de la ruta visual con Docker — 12 de diciembre de 2026

- Docker Desktop respondió con motor Linux, versión 29.10.1. Se construyó `aprendo-document-converter:local` desde el Dockerfile del repositorio, con Debian y LibreOffice de sus repositorios. La configuración privada fija la imagen `sha256:c87bea9b65dcbe0096974139618e96dc8ae721e2bf0b037e6ee37e1c2c92a119`; no se selecciona una etiqueta mutable al convertir.
- La prueba real detectó que el archivador de Docker Desktop no recuperaba el archivo ubicado en tmpfs. La versión de preparación `lo-v2` conserva vivo el contenedor y extrae la salida con `head` por stdout, limitada a 10 MiB más un byte, sin montar una carpeta de salida del host. El contenedor se elimina al terminar o fallar.
- LibreOffice añade navegación inicial al catálogo PDF. Se reconstruye el derivado desde sus páginas, descartando catálogo interactivo, formularios, anotaciones y enlaces; después se aplica la validación estricta existente. No se relajó el rechazo de acciones en la validación final.
- El trabajador produjo y conservó correctamente un PDF ficticio privado de una página, con hash, reserva y estado `ready`.
- Por solicitud del usuario se convirtió también `quema-de-secuencias-con-descripcion.docx`: PDF local de 15 páginas y 1.019.848 bytes. Se renderizaron las 15 páginas para revisión visual y se comprobaron el tablero a color, el tablero monocromo, las cinco filas de descripciones y los encabezados de las 20 secuencias. El texto de instrucciones cambia de distribución frente al Word; no se afirma fidelidad de paginación.
- Se reutilizó la fuente existente `b3ce176c-7338-49ee-a0b9-15e207549926`, de la cuenta docente de demostración, y se dejó su PDF privado preparado. No se modificó el original, su contenido normalizado ni las actividades publicadas. El PDF exportado se conserva en `private/exports/quema-de-secuencias-con-descripcion.pdf`.
- El Word real se convirtió localmente, sin enviarlo al proveedor. La prueba real de Gemini utilizó solamente el PDF ficticio para adultos: primer intento con timeout; segundo con rechazo de formato; tras fijar objetivo/apoyos en el esquema, una nueva solicitud explícita produjo un borrador de clasificación válido, un ejercicio, 1.056 tokens de entrada y 428 de salida. No se publicó la propuesta ni se deshabilitó la validación canónica. Se conservan los resultados técnicos sin almacenar respuestas inválidas crudas.
- El trabajador de documentos queda activo en una terminal separada del servidor principal. La cuenta y las filas ficticias de generación se retiran al finalizar las pruebas; la fuente real del usuario y su PDF preparado se conservan para sus pruebas manuales.

La prueba valida esta ruta de conversión y un caso real de adaptación PDF ficticia; no garantiza que cualquier documento o respuesta del proveedor resulte válido.

Pasada final tras estos ajustes: **567 pruebas Django correctas**, 152,602 segundos, PostgreSQL local; 40 pruebas enfocadas previas, `makemigrations --check --dry-run`, `pip check` y `git diff --check` correctos. La SPEC 08 queda implementada técnicamente. El trabajador y servidor siguen siendo procesos locales: deben iniciarse nuevamente después de cerrar las terminales o reiniciar el equipo.

### Generación del Word real a petición del usuario

El usuario solicitó expresamente generar el contenido adaptado del Word que había proporcionado. Se utilizó su fuente existente, PDF de 15 páginas y última configuración guardada: relacionar, quinto y sexto básico, objetivo «aprender secuencias» y los seis apoyos activados. El documento educativo real se envió a Gemini para esta solicitud, sin identidades ni resultados de estudiantes.

La primera solicitud con `adaptation-v3` fue rechazada por cambiar el objetivo, pese a las constantes del esquema remoto. Se mantuvo ese error y se realizó un reintento explícito tras cambiar a `adaptation-v4`: la configuración docente ahora la aporta el servidor y no se genera. Se añadieron pruebas de rechazo de campos reservados y de soluciones inválidas para comprobar que esta separación no modifica soluciones ni relaja el contrato.

El resultado fue un borrador válido, «Relacionar secuencias de figuras y patrones numéricos», un ejercicio con cuatro parejas, ejemplo distinto, dos pistas y retroalimentación. Las progresiones elegidas son 1–2–3, 4–7–10, 4–8–12 y 6–11–16, con incrementos 1, 3, 4 y 5. Se comprobaron esas correspondencias. No representa las 20 secuencias completas del original, ni se publicó o aprobó la rúbrica pedagógica.

Identificador del borrador: `db8a739a-2496-4f31-8bd6-6fcea2b4f846`. Gemini reportó 13.299 tokens de entrada y 755 de salida para la solicitud correcta. Pasaron 58 pruebas enfocadas y **569 pruebas Django completas**, en 151,889 segundos, después del ajuste. El servidor fue reiniciado y respondió HTTP 200. El borrador se conserva para revisión del docente; no se publicó, aprobó ni asignó a estudiantes. Sin commit ni push.

No se acredita validación pedagógica, compatibilidad de cualquier Word ni auditoría completa de accesibilidad.
