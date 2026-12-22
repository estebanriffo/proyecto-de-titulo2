# Aprendo a mi Ritmo

## Preparación para AWS Academy Learner Lab

La [guía de despliegue](docs/despliegue-aws-learner-lab.md) reúne la instalación
propuesta en EC2 con HTTPS, PostgreSQL privado, dos procesos WSGI y trabajadores
de documentos e informes. Incluye un perfil independiente y las dos exportaciones
Godot vigentes verificadas, sin secretos ni datos locales. Esta preparación no
significa que el servidor AWS ya esté desplegado; su validación queda para la
instancia real y las restricciones del laboratorio.

## Correcciones de invitaciones y adaptación — SPEC 08

Se incorporaron el backend Resend, bienvenida con contraseña obligatoria, preparación textual o PDF privado y diagnósticos de formato educativo. Se retiró el apartado del asistente; adaptación, métricas, informes con IA y pistas docentes se conservan. La ruta visual se comprobó en Docker Desktop con un Word real de 15 páginas y con una adaptación PDF ficticia de Gemini; requiere Docker activo y el trabajador de documentos ejecutándose.

Configuración, límites y evidencia: [guía de la SPEC 08](docs/spec-08-configuracion-y-pruebas.md). El remitente de pruebas `onboarding@resend.dev` solo permite enviar al correo de la propia cuenta Resend; para otros destinatarios debe configurarse un dominio verificado.

## Implementación de la SPEC 04

Validación local de Gemini, 7 de diciembre de 2026: se comprobó una llamada real
con `gemini-3.5-flash` mediante la modalidad `developer`, solo para una validación
adulta con contenido completamente ficticio autorizada por el usuario. Generó un
ejercicio de clasificación y pasó el contrato canónico local. La clave permanece
en `.env`, excluida de Git, y no se muestra en registros. La configuración local
quedó habilitada para ese entorno; reiniciar Django para leer los cambios.

El esquema enviado a Gemini utiliza una proyección de generación que conserva
campos, tipos, referencias y constantes, pero omite límites anidados que excedían
el presupuesto de estados del proveedor. El esquema completo y sus límites,
identificadores y soluciones siguen validándose al recibir la propuesta.
Pasaron 40 pruebas sin base de datos de esquemas y adaptadores, además de Django
y el formato del diff. Esta prueba real cubre clasificación, no todos los formatos
ni el análisis longitudinal. No acredita autorización para el entorno estudiantil;
los límites institucionales y las condiciones del proveedor siguen pendientes.

Para probar desde la interfaz local autorizada: reiniciar el servidor, entrar con
cuenta docente verificada, preparar un material ficticio y pulsar **Generar
adaptación**. **Generar prueba simulada** conserva su función de doble sin red.
Los valores predeterminados del repositorio continúan con Gemini deshabilitado;
la habilitación se realizó únicamente en el archivo local `.env`.

La SPEC 04, **Adaptación y análisis pedagógico con Gemini**, fue aprobada por el
usuario el 18 de noviembre de 2026. Está en implementación en la rama
`codex/spec-04-adaptacion-de-actividades-con-gemini`.

El paso 1 registra las aplicaciones `adaptations` y `learning`, incorpora DRF y
las dependencias de Gemini, Word y validación, y prepara dos pantallas de reserva
para docentes y administradores con correo verificado:

- `http://localhost:8000/activities/adaptations/`
- `http://localhost:8000/activities/results/`

Al 7 de diciembre de 2026 el desarrollo funcional y la documentación llegan al
**paso 33**. La revisión del **paso 32 es parcial**: faltan lector de pantalla real,
ampliación confirmada, dispositivos físicos y validación con la contraparte.
La comprobación pendiente de 24–28 se cerró con 436 pruebas en PostgreSQL antes
de iniciar el paso 29. Se verificó una generación real ficticia de clasificación;
otros formatos y el análisis real siguen pendientes. En
**Adaptar actividades** ya se puede cargar y revisar un Word o ZIP compatible,
elegir objetivo y apoyos, y probar los cuatro formatos en HTML y Godot.
La generación docente crea borradores previsualizables con proveedor simulado o
el adaptador real, deshabilitado por defecto. Ya se pueden publicar copias
revisadas, registrar intentos y pistas en HTML y Godot, finalizar ejecuciones y
procesar informes mediante un trabajador Django. **Revisar resultados** permite
consultar el historial y la narrativa, registrar revisión humana y solicitar
reintentos explícitos de análisis fallidos. El trabajador incorpora limpieza de
datos vencidos al iniciar y cada hora; el comando independiente permite consultarla
sin borrar datos. Pasaron **472 pruebas completas en PostgreSQL**.

Operación y contratos: [`learning/README.md`](learning/README.md).
Resultados y pendientes de accesibilidad: [validación de la SPEC 04](docs/validacion-spec04.md).

Después de actualizar el código, instalar `requirements.txt` y reiniciar el
servidor. Las nuevas variables se documentan en `.env.example`.
`GEMINI_ENABLED=False` es el valor predeterminado y permite iniciar sin una cuenta,
modelo ni credenciales de IA. Con esa configuración no se crean clientes reales ni se llama al proveedor.
Los límites numéricos deben ser positivos y la reserva del trabajador debe superar
el tiempo máximo de la llamada. `manage.py check` detecta configuraciones inválidas.

Se verificaron Python 3.14.4, Django 5.2.19, DRF 3.18.3, `google-genai` 3.5.0,
`python-docx` 1.2.0, Pydantic 2.14.3 y `defusedxml` 0.7.1. Pasaron `pip check`,
`manage.py check` y las 133 pruebas del paso 1. También se verificaron las dos
pantallas mediante una sesión docente en el navegador.

El paso 2 añade `AdaptationSource` y tiene aplicada la migración
`adaptations.0001_initial`. Cada fuente conserva su original bajo
`ADAPTATION_STORAGE_ROOT` con nombre UUID y SHA-256 calculado en el servidor.
El modelo impide modificar una fuente guardada y la comprobación de configuración
rechaza ubicaciones dentro de medios o estáticos públicos. Los originales se
descargan por `/activities/adaptations/sources/<uuid>/original/`, comprobando el
propietario o las facultades administrativas, correo verificado y permiso vigente.
El almacenamiento no proporciona una URL pública mediante `original_file.url`.

En el paso 2 la creación de fuentes era interna; los pasos 9 a 11 incorporan el
formulario y la inspección de DOCX y ZIP descritos más adelante.
Tras revisar ese incremento pasaron las **162 pruebas completas
en PostgreSQL**, incluidos los casos de aislamiento, inmutabilidad, descarga,
restricción de tipo en base de datos y limpieza tras fallos de escritura o
persistencia. La comprobación de migraciones no detectó cambios pendientes.

La revisión del paso 2 detectó y corrigió dos casos adicionales: el borrado desde
el campo de archivo podía eliminar el original antes de rechazar el cambio, y
una transacción externa podía revertir la fila después de guardar el archivo.
El campo protegido rechaza borrado, reemplazo y apertura para escritura.
`adaptations.0002_protect_original_file` está aplicada y no requiere cambios SQL
en las columnas ni en los datos existentes.

La creación de una fuente utiliza una transacción propia y duradera. Debe llamarse
fuera de otros bloques `transaction.atomic()` y con autocommit habilitado; de lo
contrario se rechaza antes de escribir el archivo. Si se configura
`ATOMIC_REQUESTS`, la vista de carga queda fuera de esa envoltura mediante
`non_atomic_requests`. Las ejecuciones de prueba verifican tanto el
rechazo de esos contextos como la persistencia tras cerrar y reabrir la conexión.

El paso 3 incorpora `ActivityAdaptation` y la migración
`adaptations.0003_activity_adaptation`. Conserva propietario, fuente, relación de
regeneración, copia de actividad, objetivo, nivel, seis apoyos, contenido privado y
trazabilidad técnica. `request_key` es un UUID único también en PostgreSQL.
Los estados son `generating`, `draft`, `error` y `published`; regenerar una
adaptación fallida o publicada requiere crear otra vinculada mediante `parent`.

El guardado bloquea la fila y comprueba la revisión cargada. Cambiar contenido o
configuración aumenta `revision` e invalida la rúbrica anterior; una edición
obsoleta produce `ValidationError` con código `revision_conflict`. Los guardados
parciales respetan `update_fields`. Una revisión pedagógica confirma claridad,
pertinencia, distractores y apoyos sobre la revisión vigente. Las publicaciones
son inmutables y no sustituyen la fuente ni su actividad original.

La ruta antigua de publicación rechaza las copias vinculadas a adaptaciones,
incluido un enlace concurrente. El flujo de publicación nuevo se implementa en
el paso 24. Este incremento sigue siendo interno: no añade formularios ni llamadas
a Gemini. La validación del contenido de las cuatro variantes se incorpora en el
paso 4, descrito a continuación.

Verificación del paso 3: **187 pruebas completas en PostgreSQL**, con 67 casos en
`adaptations`. Pasaron `manage.py check` y `makemigrations --check --dry-run`.
Las 25 pruebas nuevas incluyen concurrencia real con conexiones separadas y
reversión transaccional. Se usaron datos ficticios y archivos temporales.

El paso 4 define el contrato privado `aprendo.activity.v1` en
`adaptations/schemas.py`, con Pydantic estricto y JSON Schema por variante:

- Relacionar: de dos a seis elementos por lado, con correspondencia completa uno a uno.
- Clasificar: de uno a doce elementos y de dos a cuatro categorías, con una asignación por elemento.
- Elegir: de dos a cuatro opciones con textos diferentes y una respuesta correcta existente.
- Ordenar: de tres a seis elementos y una permutación completa sin repeticiones.

`validate_activity_content(value, activity_type=..., learning_objective=...,
supports=...)` acepta un objeto, texto JSON o bytes UTF-8 y devuelve una copia
normalizada. Los tres parámetros fijan las decisiones docentes y rechazan una
propuesta que las cambie. Importadores y adaptadores deben pasar el JSON original
a esta función para comprobar también las claves duplicadas. Los borradores se
validan con la misma función antes de guardarse; `generating` y `error` permiten
un objeto vacío cuando todavía no hay propuesta. No deben usarse escrituras
masivas o `QuerySet.update()` para guardar contenido y omitir estos controles.

Se exigen todos los campos del contrato, seis apoyos booleanos exactos, entre
uno y veinte ítems y hasta tres pistas por ítem. El tamaño máximo es 256 KiB de
JSON UTF-8. Los textos se normalizan a Unicode NFC, sin espacios exteriores y con
saltos de línea LF. Se rechazan HTML, rutas reconocibles, campos de código,
claves desconocidas, tipos convertidos implícitamente e identificadores de UUID,
correo o ruta. Los identificadores locales usan letras minúsculas, números y
guion bajo, empiezan con una letra y tienen hasta 40 caracteres. Estas reglas
no detectan automáticamente datos personales dentro del texto educativo.

Los elementos usan `{ "id": "oveja", "label": "Oveja" }`. Las soluciones de
relación son listas de objetos con `left_id` y `right_id`; las de clasificación,
con `element_id` y `category_id`. `worked_example` es texto de hasta 600 caracteres
y puede estar vacío si no se activa ese apoyo. Con ejemplos o pistas activados
se exige contenido para esos apoyos. Los mensajes de retroalimentación admiten
hasta 600 caracteres. Las soluciones permanecen privadas; el contrato no es una
respuesta pública para estudiantes.

`activity_json_schema(tipo)` exporta el esquema de la variante para la futura
integración. Las referencias, la unicidad y las decisiones docentes se vuelven a
comprobar localmente: el JSON Schema por sí solo no expresa todas esas reglas.
Las pruebas construyen la configuración del SDK sin crear clientes ni hacer
llamadas. Este paso no requiere migraciones, no añade interfaz y mantiene Gemini
deshabilitado. El paso 5 crea `StudentActivityRun`, descrito a continuación.

Verificación del paso 4: **223 pruebas completas en PostgreSQL**, con 103 casos de
`adaptations` y 36 pruebas nuevas. Pasaron `manage.py check` y
`makemigrations --check --dry-run`, sin migraciones adicionales. Las comprobaciones
del esquema usan contenido ficticio y se ejecutan sin base de datos con:

```powershell
.\.venv\Scripts\python.exe manage.py test adaptations.tests.test_schemas
```

El paso 5 añade `learning.StudentActivityRun` y tiene aplicadas las migraciones
`learning.0001_student_activity_run` y `0002_run_start_requests`. Cada ejecución
conserva el estudiante, actividad, revisión de contenido, SHA-256 canónico y
manifiesto de unidades evaluables. No guarda selecciones, soluciones, texto de
respuestas ni tiempo activo. Relacionar y clasificar crean una unidad por elemento;
elegir y ordenar, una unidad por ítem. El manifiesto contiene `unit_key`, `item_id`,
`element_id` y el número de pistas habilitadas, sin textos educativos completos.

El servicio interno `start_or_resume_run(request=..., activity_id=...,
request_key=...)` obtiene la identidad de `request.user`, comprueba cuenta activa,
correo principal verificado, rol estudiantil y asignación vigente. Las cuentas
docentes, administrativas y visitantes no crean resultados. Se exige una copia
activa con adaptación publicada y contrato válido. El registro de plantillas y el
flujo real de publicación de Godot se incorporan en los pasos posteriores.

PostgreSQL impone una sola ejecución `in_progress` por estudiante, actividad y
revisión. El servicio bloquea la actividad, devuelve la ejecución abierta al
reanudar y comprueba que su revisión, hash y unidades sigan coincidiendo.
`StudentRunStartRequest` reserva también las claves recibidas al reanudar: cada
UUID queda vinculado a su ejecución. Así, un reenvío tras finalizar devuelve la
ejecución original; practicar de nuevo requiere una clave nueva. La reserva y la
ejecución se guardan en la misma transacción. Las claves no pueden reasignarse y
se eliminan en cascada junto con la ejecución.

Las revisiones, unidades, identidad y caducidad de una ejecución son inmutables.
Los estados son `in_progress`, `completed` y `abandoned`; los estados cerrados no
permiten más cambios. La conservación se fija al crear, por defecto a 90 días,
y `LEARNING_RETENTION_DAYS` permite acortarla sin superar 90. Reanudar o cerrar
no renueva el plazo. `StudentActivityRun.objects.unexpired()` y el servicio
excluyen resultados vencidos. Una práctica nueva abandona la fila abierta vencida
para liberar el índice, conservando su caducidad original hasta la limpieza
del paso 30. El borrado del estudiante elimina sus ejecuciones y claves en cascada.

Este incremento no expone todavía una API de ejecución ni conecta controles de
la página. Los eventos se incorporan en el paso 6, la integración de ambos modos al
paso 25 y el cierre con preparación de análisis al paso 26. El servicio interno
se conectará a una API POST con sesión y CSRF, sin aceptar identidades del cuerpo.

La prueba adicional del paso 4 verificó los cuatro formatos mediante 36 casos de
esquema y persistencia. En cada formato una solución inválida fue rechazada sin
modificar el borrador, la revisión ni la rúbrica guardados, incluida una secuencia
de ordenación con pasos repetidos. Para repetir las pruebas enfocadas:

```powershell
.\.venv\Scripts\python.exe manage.py test learning
.\.venv\Scripts\python.exe manage.py test adaptations.tests.test_schemas adaptations.tests.test_adaptations.AdaptationContentValidationTests
```

Verificación del paso 5: **259 pruebas completas correctas en PostgreSQL**, con
36 casos nuevos en `learning`, incluidas concurrencia con conexiones separadas y
atomicidad. La comprobación adicional del paso 4 pasó sus 36 casos enfocados.
`manage.py check` y `makemigrations --check --dry-run` fueron correctos.

El paso 6 incorpora `StudentInteractionEvent` y la migración
`learning.0003_student_interaction_event`. Guarda únicamente UUID, ejecución,
unidad, tipo, resultado booleano o índice de pista, orden y recepción técnica.
Una respuesta exige `is_correct` booleano y `hint_index=null`; una pista exige
`is_correct=null` e índice entero desde cero. Los índices posibles son 0, 1 y 2,
limitados además por las pistas habilitadas para la unidad en el manifiesto.

Cada inserción bloquea la ejecución y comprueba permiso vigente, revisión, hash,
unidad, estado y caducidad. Asigna el siguiente orden y guarda el evento junto
con `last_event_sequence` en la misma transacción. PostgreSQL impide órdenes
repetidos dentro de una ejecución, secuencias no positivas y combinaciones de
campos incompatibles. El modelo rechaza editar o borrar un evento individual;
el borrado de la ejecución o del estudiante elimina sus eventos en cascada.
Las escrituras masivas o directas por `QuerySet` omiten guardas del modelo y no
forman parte del flujo de aplicación.

`record_interaction_event` es un servicio interno para persistir el resultado del
evaluador del servidor. Su parámetro `evaluated_correctness` nunca debe tomarse
de un campo del navegador. La evaluación de selecciones se implementa en los
pasos 13 a 16; la API y los controladores siguen previstos para el paso 25.
Este servicio no lee respuestas, aciertos, identidad, secuencia ni fechas del
cuerpo de la solicitud. Las selecciones no se almacenan en el evento.

Reenviar un UUID aceptado devuelve el evento original sin sumar otro intento ni
avanzar el orden. Incluso después del cierre puede recuperarse ese resultado,
si conserva autorización y no ha vencido; un evento nuevo se rechaza. Reutilizar
el UUID para otra ejecución, unidad, tipo o índice de pista produce un conflicto.
Un fallo de persistencia revierte tanto el evento como su secuencia. Los informes
y agregados de resultados siguen pendientes de los pasos siguientes.

Las pruebas enfocadas comprueban campos y restricciones, reenvíos, revocación,
caducidad, cascada y transacciones concurrentes, incluida la carrera con un cierre:

```powershell
.\.venv\Scripts\python.exe manage.py test learning.tests.test_events learning.tests.test_event_transactions
```

Verificación del paso 6: **285 pruebas completas correctas en PostgreSQL**, con
62 casos de `learning` y 26 pruebas nuevas. La suite informó que su comprobación
integrada de Django no detectó problemas. El permiso para ejecutar por separado
`manage.py check`, `makemigrations --check --dry-run` y `git diff --check` fue
rechazado. Al iniciar el paso 7 se completaron las tres comprobaciones sin errores;
no quedaron migraciones pendientes.

El paso 7 incorpora `LearningAnalysis`, `LearningAnalysisEvidence` y la migración
`learning.0004_learning_analysis`. Un análisis nuevo comienza pendiente, incluye
su ejecución de referencia finalizada y deriva de ella el estudiante, el docente
destinatario y la fecha de corte. La relación OneToOne impide duplicar informes
para una misma referencia, también con creaciones concurrentes.

La evidencia adicional se prepara mediante `LearningAnalysisEvidence.objects.create`
antes de fijar `evidence_snapshot` o comenzar la generación. Se comprueba que sea
del mismo estudiante, esté finalizada, no sea posterior al corte ni esté vencida,
y que el destinatario mantenga autorización y asignación sobre su actividad.
No se recortan silenciosamente los límites de veinte ejecuciones y diez actividades.
Los métodos M2M `add`, `remove`, `set` y `clear` no se usan para modificar evidencia;
las señales bloquean sus cambios para impedir que omitan la validación del modelo.

La caducidad es el mínimo entre el límite del informe y la de sus evidencias.
Agregar una evidencia más antigua puede acortarla; generar o revisar el informe
no la prolonga. `visible_analyses(user)` vuelve a comprobar el permiso sobre toda
la evidencia: ocultará la narrativa completa si se retira alguna asignación,
si vence evidencia o si el análisis está invalidado. Revisor y destinatario
requieren cuenta activa, correo principal verificado y facultades docentes o
administrativas. La revisión humana queda vinculada a la interpretación guardada.

La eliminación de la referencia o del estudiante elimina informes y relaciones
en cascada. Una ejecución usada en otro informe no puede borrarse aisladamente:
`RESTRICT` obliga a retirar primero los informes dependientes. El comando de
limpieza del paso 30 deberá borrar esos informes antes de eliminar sus evidencias
vencidas. Así no permanece una narrativa que perdió parte de sus fuentes.

Este incremento conserva la base de datos y permisos del informe; no genera
análisis con Gemini ni añade una pantalla. `content` admite objetos JSON acotados
a 64 KiB y la instantánea interna a 256 KiB. El cálculo de métricas y la validación
completa de `aprendo.learning-analysis.v1` corresponden al paso 27; el trabajador,
al 28, y la interfaz docente con reintentos, al 29. El paso 8 añade
la reserva compartida `GeminiRequest`. Las pruebas del paso 7 pueden ejecutarse con:

```powershell
.\.venv\Scripts\python.exe manage.py test learning.tests.test_analyses learning.tests.test_analysis_transactions
```

Verificación del paso 7: **311 pruebas completas correctas en PostgreSQL**, con
88 casos de `learning` y 26 nuevos. Pasaron `manage.py check`,
`makemigrations --check --dry-run` y `git diff --check`. También quedaron resueltas
las comprobaciones adicionales que habían quedado pendientes del paso 6.

### Preparar y probar materiales — pasos 8 a 17

Actualizar dependencias, aplicar migraciones y reiniciar el servidor:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Con una cuenta docente verificada o administrativa, abrir
`http://localhost:8000/activities/adaptations/` y pulsar **Preparar material**.

1. Subir un `.docx` de hasta 10 MiB o un ZIP adaptable de hasta 150 MiB.
2. Revisar el texto extraído, corregirlo y seleccionar objetivo, nivel, formato y apoyos.
3. Pulsar **Revisar configuración**. Esta comprobación conserva el texto en el
   formulario sin llamar al proveedor. **Generar adaptación** guarda una solicitud
   idempotente; si Gemini no está configurado, queda pendiente sin consumir cuota.
   **Generar prueba simulada con contenido ficticio** comprueba el flujo sin red
   cuando `ADAPTATION_ALLOW_SIMULATED_PROVIDER=True`. Usa ejemplos fijos y no
   representa una adaptación semántica del material subido.
4. Un ZIP compatible permite **Probar actividad original**. Los cuatro ejemplos
   ficticios también están disponibles desde **Probar los formatos**.

El Word conserva párrafos y tablas en su orden, sin autores, comentarios o
historial de cambios. Los enlaces externos no se consultan y las imágenes no
se interpretan mediante OCR. La vista muestra las omisiones detectadas.
Se rechazan macros, objetos activos, rutas peligrosas, XML con DTD o entidades,
duplicados, cifrado y contenedores dañados o excesivos. El límite expandido es
50 MiB y 1.000 archivos para Word; el texto normalizado admite 30.000 caracteres
y 256 KiB de estructura, sin truncarlo silenciosamente.

Un ZIP adaptable incorpora `aprendo/manifest.json` y `aprendo/content.json`.
El contenido utiliza `aprendo.activity.v1`. El resto de archivos debe coincidir
exactamente con los SHA-256 de una versión registrada. No se ejecuta código de la
carga para inspeccionarla. La carga habitual de Godot de la SPEC 03 sigue siendo
un flujo separado; un paquete sin contrato no se presenta como adaptable.

Los proyectos editables y las instrucciones de exportación están en
[godot/adaptive-activities/README.md](godot/adaptive-activities/README.md).
La versión registrada es **1.0.2**, exportada con Godot **4.7.2 estable**.
Los cuatro formatos comparten un artefacto controlado y disponen de controles
HTML equivalentes. Relacionar y clasificar usan elecciones por elemento;
elegir admite una opción; ordenar utiliza botones Subir/Bajar sin arrastre.

La previsualización es exclusiva de docentes y administradores y **no guarda
resultados estudiantiles**. Ambos modos envían selecciones al mismo evaluador del
servidor; el navegador no declara si acertó. El iframe conserva el aislamiento
sin `allow-same-origin`; recibe solo la proyección sin soluciones y se comunica
con la página mediante ventana de origen, protocolo y nonce. Las solicitudes
POST salen desde la página autenticada con CSRF. Los archivos de motor se sirven
mediante enlaces firmados de dos horas con comprobación de permiso vigente;
los JSON privados nunca se sirven desde esos enlaces. Los registros de Django
ocultan los tokens; el proxy y servidor de producción también deberán hacerlo.

`GeminiRequest` y `adaptations.0004_gemini_request` reservan una solicitud por
adaptación o revisión de análisis con clave global única, destino exclusivo,
estados y trazabilidad acotada. El paso 21 incorpora reservas y cuotas compartidas;
el modelo por sí solo no habilita el proveedor.

La comprobación en navegador del 19 de noviembre incluyó los cuatro formatos por
teclado en HTML y Godot, un Word con tabla y la carga de un ZIP de clasificación.
Se corrigió la captura del elemento de la primera fila de Godot y la consulta
PWA del motor en un iframe de origen opaco. La exportación repetida conservó los
mismos hashes. Esto no acredita validación pedagógica del equipo PIE ni
conformidad integral de accesibilidad; las revisiones móvil, Canvas/WASM,
ampliación y contraste completo siguen pendientes del paso 32.

Los pasos 30 y 31 están implementados y el 33 documentado. La revisión técnica
del 32 y sus pendientes están en [el registro de validación](docs/validacion-spec04.md).
La primera prueba real del paso 22
se verificó el 7 de diciembre para clasificación con `gemini-3.5-flash`; los demás
formatos y el análisis real siguen pendientes. El repositorio conserva Gemini
deshabilitado por defecto y el `.env` local lo habilita únicamente para la
validación adulta autorizada descrita al inicio de este documento.

### Generación docente y apoyos (pasos 18–22)

La previsualización muestra una consigna por pantalla. El panel compartido por
HTML y Godot ofrece el ejemplo, las pistas graduadas y el reintento cuando el
docente selecciona esos apoyos. Repetir y alternar la presentación conserva la
pregunta; las pistas se solicitan al servidor sin entregar el conjunto completo.
La voz se inicia solo al pulsar **Leer consigna en voz alta**, puede detenerse y
se cancela al abandonar la página. Si falta una voz española, se informa y el
texto continúa disponible. La síntesis vive en la página contenedora: no se
amplía el sandbox ni se cambia la exportación registrada `1.0.2`.

`POST /activities/adaptations/generate/` usa sesión y CSRF de DRF. Recibe
`source_id`, `request_key` UUID, contenido revisado, objetivo, nivel, formato y
una lista `supports`; admite `parent_id` para un reintento explícito y
`simulated` booleano solo cuando el servidor permite el simulador. Los estudiantes
y visitantes no pueden generar. `GET /activities/adaptations/<uuid>/` consulta
estado técnico sin devolver contenido, soluciones ni prompts; tampoco inicia
llamadas. Las páginas y API privadas usan `no-store`.

El formulario conserva el texto durante la llamada mediante JavaScript y ofrece
POST tradicional cuando JavaScript no está disponible. La propuesta validada
queda en estado `draft`, sin actividad publicada ni revisión pedagógica. El
catálogo permite recuperar la solicitud o preparar un reintento enlazado al
borrador fallido. La edición estructurada está disponible desde el paso 23.

Las reservas bloquean la fila de la cuenta en PostgreSQL. Adaptación y análisis
comparten una llamada simultánea por docente y cuotas móviles de 60 segundos y
24 horas: por defecto 3 y 20 solicitudes iniciadas, respectivamente. Los fallos
y resultados desconocidos cuentan. Esperar cuota mantiene la solicitud pendiente
con `next_eligible_at`; reenviar su misma clave conserva el destino y no duplica
una llamada iniciada. La llamada externa se realiza fuera de la transacción.
Una reserva de adaptación vence a los 90 segundos; al consultarla pasa a
`unknown` y el borrador a error. Una respuesta tardía no lo recupera. El permiso
y la revisión se vuelven a comprobar al guardar la propuesta.

El adaptador `google-genai` usa timeout en milisegundos, `HttpRetryOptions(attempts=1)`
y desactiva herramientas y llamadas automáticas a funciones. El prompt
`adaptation-v4` separa reglas de material educativo y explicita límites del contrato. El servidor aporta versión, formato, objetivo y apoyos desde la configuración docente; Gemini genera los ejercicios y el contenido explicativo, sin poder sobrescribir esas decisiones. Se conserva la validación canónica completa
y solicita ejemplos distintos y pistas sin soluciones. Se envía una proyección
explícita de cinco campos educativos; no se envían originales ni identificadores
de cuentas. La salida se valida otra vez con el esquema canónico. Se distinguen
bloqueo, contenido insuficiente, respuesta incompleta, esquema inválido, fallo
de red y timeout, sin mostrar mensajes crudos del proveedor. Los prompts no
garantizan seguridad ni corrección pedagógica.

`GEMINI_TIMEOUT_SECONDS` debe ser menor que 90 y la reserva de análisis debe
superarlo. `ADAPTATION_ALLOW_SIMULATED_PROVIDER` sigue `DEBUG` si se omite; en
`.env.example` se muestra deshabilitado explícitamente. Para una prueba real,
configurar modalidad/modelo y credenciales de servidor en un entorno de validación
exclusivo de adultos con contenido ficticio, conforme a las condiciones pendientes
descritas en la SPEC. No se activó Gemini ni se realizó esa llamada en este incremento.

Comprobaciones adicionales de JavaScript:

```powershell
node adaptations/tests/supports.test.cjs
node -e "require('./adaptations/static/adaptations/protocol.js'); require('./adaptations/tests/protocol.test.js'); console.log(runAprendoProtocolTests(AprendoProtocol));"
```

Se comprobó en navegador la generación simulada desde Word, ejemplo, pista,
inicio y detención de voz, carga real de Godot y alternancia con HTML. Se retiraron
solo la cuenta, fuente, borrador, solicitud, sesiones y original temporales de esa
verificación. La revisión completa de accesibilidad y la validación pedagógica
siguen pendientes del paso 32 y de la contraparte educativa.

Verificación final de los pasos 18–22: **371 pruebas correctas en PostgreSQL**,
incluidas 29 nuevas. Pasaron las comprobaciones JavaScript de apoyos y voz y las
23 del protocolo, `manage.py check`, `makemigrations --check --dry-run`,
`git diff --check` y `pip check`. No se requieren migraciones nuevas.

### Editar y comparar un borrador (paso 23)

En **Adaptar actividades → Propuestas guardadas**, elegir **Editar borrador**.
La referencia muestra el objetivo de la solicitud, el texto educativo revisado y
el texto original. La propuesta permite editar objetivo, nivel, apoyos, título,
instrucciones, ejemplos, consignas, etiquetas, soluciones, pistas y mensajes.
Los cuatro formatos utilizan formularios; sus ejercicios y elementos conservan
la estructura y los identificadores actuales. Se pueden añadir o retirar pistas
hasta un máximo de tres por ejercicio. Las soluciones se seleccionan entre sus
elementos existentes y se comprueban con el mismo esquema que la generación.

**Guardar borrador** conserva los cambios entre sesiones y no publica una
actividad. Un cambio invalida la rúbrica anterior y aumenta la revisión. La
fuente, la instantánea de entrada y la plantilla permanecen conservadas. Si otro
guardado cambió la revisión, se recibe un conflicto y el formulario mantiene lo
enviado; abrir **Versión guardada en otra pestaña** permite comparar antes de
volver a editar. No se reemplaza la revisión oculta para forzar un sobrescrito.

La página anuncia los cambios pendientes y solicita el aviso del navegador al
abandonarla; ese aviso depende de su soporte y no es autoguardado. La
previsualización utiliza la última versión guardada. Los errores se muestran
junto a los controles y en un resumen al que se dirige el foco.

La página HTML está en `/activities/adaptations/drafts/<uuid>/edit/`. El GET de
`/activities/adaptations/<uuid>/` conserva el estado JSON; su POST acepta
exactamente `revision` entero positivo, `content` con el esquema canónico y
`educational_level`. Las dos superficies comprueban permisos, correo verificado,
cuenta activa, fuente accesible, CSRF y estado draft. No se editan publicaciones.
La API rechaza campos adicionales y claves JSON duplicadas.

Verificación del paso 23: **386 pruebas completas correctas en PostgreSQL**, con
15 nuevas. Incluyen dos guardados HTTP simultáneos, rollback, los cuatro
formatos, rúbrica, sesiones, permisos y CSRF. Pasó también
`node adaptations/tests/editor.test.cjs`, además de Django, sincronización de
migraciones y formato del diff. En navegador se verificaron comparación,
actualización de etiquetas de solución, edición y guardado de revisión 1 a 2.
No se requieren migraciones nuevas. La auditoría completa de accesibilidad
permanece pendiente del paso 32.

### Publicar una copia revisada (paso 24)

Desde el editor, abrir **Preparar portada, destinatarios y publicación**. Subir
una portada PNG, JPEG o WebP de hasta 8 MiB, seleccionar estudiantes habilitados
y verificados y pulsar **Guardar preparación**. El servidor recodifica la imagen,
crea una copia inactiva y conserva portada y destinatarios como parte de la
revisión del borrador. Cambiarlos invalida la rúbrica anterior.

Revisar la portada y la lista que muestra la página, probar la actividad en otra
pestaña y confirmar claridad, pertinencia, distractores y apoyos. **Confirmar
revisión y publicar esta copia** valida esa revisión bajo bloqueo. Reenviar la
misma publicación devuelve la misma actividad. Una publicación concurrente no
produce otra copia y un fallo revierte la activación y limpia archivos nuevos.

La exportación se copia únicamente del registro controlado de plantillas; no se
ejecuta ni se copia código del original aportado. El paquete publicado no incluye
los JSON con soluciones. La portada de preparación se conserva en almacenamiento
privado con nombre interno y SHA-256; la copia instalada utiliza el almacenamiento
privado de actividades existente. Las transacciones de archivos son duraderas y
rechazan una transacción externa. La migración
`adaptations.0005_publication_settings` está aplicada en el entorno local.

La ruta antigua de `activities:play` aplica el mismo servicio de publicación
cuando recibe una revisión y rúbrica completas; un POST sin ellas no lo elude.
Al abrir una copia como docente se redirige a la previsualización sin registro.
Las nuevas instalaciones bajo `godotactividades/` están ignoradas por Git; la
exportación que ya estaba versionada se conserva.

### Ejecutar, reanudar y finalizar (pasos 25 y 26)

El estudiante asignado abre la copia publicada desde sus actividades. HTML y
Godot utilizan el mismo evaluador del servidor y la misma ejecución. El primer
envío válido o la alternancia de modo inicia o reanuda mediante POST; una clave
ya conservada también permite recuperar el estado al cargar la página. Abrir la
página por GET no crea una ejecución. La pestaña conserva en `sessionStorage`
solamente la clave de inicio por estudiante y actividad. No guarda selecciones.

Las respuestas y las pistas llevan UUID de evento. El servidor fija la identidad,
comprueba asignación y revisión, calcula la corrección y guarda solo unidad,
resultado o índice de pista, secuencia y recepción técnica. Reenviar un evento
devuelve su resultado original; no duplica contadores. En una respuesta HTML
con varios elementos se conservan los UUID del lote hasta recibirlo completo,
para poder reenviarlo si se pierde una respuesta. Las selecciones permanecen
solo en memoria transitoria y se descartan en el servidor tras evaluarlas.

### Pistas revisadas por el docente (SPEC 06)

En el editor, habilitar **Pistas graduadas** y preparar entre una y tres pistas
por ejercicio. Revisar que expliquen un criterio, recuerden la consigna u ofrezcan
un ejemplo diferente sin revelar la respuesta. Probarlas en la previsualización y
confirmar la revisión de los apoyos antes de publicar. La previsualización docente
permite pedirlas desde el inicio y no registra resultados estudiantiles.

Para el alumno, **Pedir una pista** permanece oculto hasta tres errores acumulados
en la misma unidad de la ejecución. En elegir y ordenar es el ejercicio completo;
en relacionar y clasificar es cada elemento evaluable. El selector de elemento
consulta su propia disponibilidad: los errores de elementos distintos no se suman.

Las pistas se muestran por orden y se conservan como texto al agotarlas. No se
generan con IA ni se consulta un proveedor para entregarlas. Si se habilitó lectura
opcional, **Leer pistas en voz alta** usa el volumen de lectura de Configuración y
**Detener lectura** la interrumpe. La voz nunca comienza automáticamente.

Recargar, navegar entre ejercicios y alternar HTML/Godot conserva el estado. Otra
actividad o **Volver a practicar** después del cierre tiene contadores propios.
**Volver a intentar** limpia el formulario, sin borrar los eventos de la práctica.

`GET /activities/<actividad>/runs/<ejecución>/hints/` recupera estado y solo textos
de pistas ya solicitadas, con sesión, permisos y caducidad vigentes. Consultar no
genera eventos. El POST de pista valida el umbral y orden bajo bloqueo, rechaza
saltos de índice y mantiene los reenvíos idempotentes con el mismo UUID.

Verificación técnica el 2026-12-12: **500 pruebas completas en PostgreSQL**, con
36 pruebas enfocadas de estado, HTTP y concurrencia, y comprobaciones JavaScript
del reproductor, apoyos, voz, editor y protocolo (23 casos de protocolo).
No se requieren migraciones. Se revisaron en navegador elegir y clasificar,
incluido elegir en el motor Godot real por teclado, recarga, reinicio, pistas
progresivas, previsualización docente, fuente/paleta/volumen y anchuras 320/390.
Esto no sustituye la validación pedagógica ni acredita conformidad WCAG completa.

**Finalizar actividad** cierra bajo el mismo bloqueo que los eventos y prepara
una única solicitud de informe en la misma transacción. No espera a Gemini y
funciona con el proveedor deshabilitado o caído. La pantalla distingue resolución
completa y unidades pendientes; **Volver a practicar** crea una nueva clave de
inicio y otra ejecución. Cerrar la pestaña no finaliza. Finalizar o reanudar no
renueva la caducidad.

Si el propietario ya no tiene facultades docentes verificadas, se conserva el
cierre sin preparar un informe para un destinatario no autorizado. Se comprobó
también la revocación confirmada desde otra conexión al reservar la solicitud;
en ese caso no quedan un informe o solicitud parciales. Un fallo de integridad
con destinatario todavía autorizado revierte cierre y solicitud juntos.

Las rutas JSON estudiantiles son `content/` (GET), `runs/`, `attempt/`, `hint/`
y `runs/<uuid>/finish/` bajo `/activities/<uuid>/`. Usan sesión, CSRF y `no-store`.
No admiten estudiante, resultado o contadores declarados por el cliente. Las
actividades sin contrato conservan su ejecución habitual y no inventan métricas.

### Métricas e informes en segundo plano (pasos 27 y 28)

Las métricas del servidor distinguen unidades previstas y respondidas, aciertos
en primer intento, unidades resueltas, intentos correctos/incorrectos y pistas.
Cada porcentaje incluye numerador y denominador; no responder no cuenta como
respuesta errónea y pedir una pista no acredita comprensión. No se calcula
tiempo activo, velocidad ni atención.

La instantánea incluye la referencia y hasta 19 ejecuciones previas autorizadas
del mismo estudiante, de un máximo de 10 actividades, finalizadas antes del corte
y vigentes. Señala límites por permiso, caducidad y tamaño. La caducidad del
informe se acorta a la evidencia más antigua. La proyección enviada al proveedor
usa referencias locales `r1`, `a1` y variantes locales de contenido, objetivos,
formatos, apoyos y métricas. Excluye identificadores de cuentas, UUID y fechas
exactas. Si supera 30.000 caracteres, agrupa por actividad y señala el recorte.
Esta proyección no demuestra anonimización automática de textos educativos.

`aprendo.learning-analysis.v1` valida resumen de hasta 1.500 caracteres, hasta
10 observaciones y 5 sugerencias, entradas de hasta 600 caracteres, referencias
existentes y salida de hasta 64 KiB. Rechaza campos extra, código/enlaces y
patrones de correo o UUID. Una sola ejecución incorpora una limitación explícita
de falta de evolución longitudinal. Sin respuestas en la ejecución de referencia,
el informe queda en **Sin resultados suficientes**, sin llamada al proveedor.

Ejecutar el trabajador dentro de la misma aplicación Django:

```powershell
.\.venv\Scripts\python.exe manage.py process_learning_analyses --once --limit 10
.\.venv\Scripts\python.exe manage.py process_learning_analyses
```

El primer comando consulta un lote acotado; el segundo consulta periódicamente
según `LEARNING_ANALYSIS_POLL_SECONDS`. `--simulated` usa el doble de prueba con
datos ficticios solo si `ADAPTATION_ALLOW_SIMULATED_PROVIDER=True`. No habilita
Gemini real. La generación deshabilitada mantiene los informes pendientes y no
consume cuota. El trabajador comparte reservas y cuotas con la adaptación,
realiza la llamada fuera de transacciones y rechaza envolturas atómicas externas.

El prompt `learning-analysis-v1` exige evidencias y cautela sobre comparabilidad,
sin diagnósticos, decisiones de nivel ni cambios automáticos. Reutiliza el cliente
con timeout, un intento y herramientas deshabilitadas. Una respuesta tardía, una
revisión anterior, evidencia vencida o permisos perdidos no producen una narrativa
utilizable. Un resultado desconocido requiere un reintento explícito del docente;
no se relanza automáticamente una llamada iniciada.

### Historial e informes docentes (paso 29)

Desde el inicio docente, **Revisar resultados** abre `/activities/results/`.
Las ejecuciones y los informes se paginan por separado, de 25 en 25.
Seleccionar un estudiante abre `/activities/results/students/<id>/`, limitado a
actividades con asignación, autorización y retención vigentes. El administrador
conserva sus facultades; estudiantes y docentes ajenos no acceden a estos datos.

El informe `/activities/results/analyses/<uuid>/` separa las métricas calculadas
por el servidor de la interpretación de IA. Muestra referencias a evidencias,
objetivos, formatos, variantes y apoyos, límites del historial y caducidad.
La propuesta permanece **Pendiente de revisión** hasta que un docente autorizado
confirma su revisión. Esa confirmación no cambia actividades, resultados o permisos.

Un error o resultado desconocido permite solicitar otro análisis, con aviso de
posible consumo adicional. El POST reserva una nueva revisión y solicitud;
el trabajador la procesará con las mismas cuotas. No llama al proveedor durante
la petición web ni renueva el corte, la evidencia o la caducidad. Los formularios
requieren sesión, correo verificado, autorización vigente, revisión y CSRF.
Los reenvíos con la misma clave no duplican solicitudes; formularios antiguos
en conflicto responden 409 y las respuestas tardías no sustituyen una revisión nueva.

Verificación final del paso 29 (7 de diciembre de 2026): **455 pruebas completas
correctas en PostgreSQL**, incluidas 19 nuevas. `manage.py check`,
`makemigrations --check --dry-run` y `git diff --check` sin errores. En navegador
se comprobó el enlace desde inicio y el historial sin registros de la cuenta
docente ficticia; los informes con evidencia, revisión y reintentos se verificaron
mediante las pruebas HTTP y de concurrencia. La revisión completa de accesibilidad
sigue para el paso 32. No se añadieron migraciones ni se hicieron commits.

### Limpieza de retención (paso 30)

```powershell
.\.venv\Scripts\python.exe manage.py purge_learning_data --dry-run
.\.venv\Scripts\python.exe manage.py purge_learning_data --batch-size 200
```

El primer comando solo cuenta. El segundo borra informes vencidos o dependientes
de evidencia vencida y después ejecuciones, eventos, claves de inicio y solicitudes
asociadas. No borra actividades, fuentes ni cuentas. Los lotes son transaccionales
y las limpiezas se excluyen entre procesos PostgreSQL. Una respuesta del proveedor
que llegue después del borrado se descarta sin recuperar los datos.

`process_learning_analyses` limpia al iniciar y cada hora, también entre solicitudes
de un lote largo. La salida registra fecha y conteos, sin identidades o contenido.
El responsable del despliegue debe mantener el trabajador bajo un supervisor o
programar el comando horario y vigilar la última limpieza y los errores. Este
incremento no instala un servicio ni demuestra supervisión productiva. El recorrido
y las alertas recomendadas están en [`learning/README.md`](learning/README.md).

### Integración y accesibilidad (pasos 31–33)

Inicio, materiales, catálogo y resultados tienen accesos docentes conectados.
El catálogo señala qué actividades admiten registro y enlaza sus resultados con
un filtro de actividad autorizado en el servidor. Los paquetes habituales sin
instrumentación indican que no son compatibles y no muestran métricas inventadas.
El módulo general de progreso estudiantil permanece deshabilitado.

Se revisaron teclado, nombres y agrupaciones del editor, los cuatro formatos HTML,
historial e informe; anchuras emuladas de 320 y 390 píxeles y contraste muestreado.
Godot se comprobó por separado con una respuesta por teclado. No se acredita
lector de pantalla real, zoom al 200 %, móviles físicos o WCAG integral. Ver
[procedimiento y resultados](docs/validacion-spec04.md). Los informes de prueba
usaron el simulador; no se llamó al proveedor en este incremento. Las fixtures
temporales fueron retiradas. La configuración real local sigue limitada a pruebas
adultas con contenido ficticio.

Se verificó una copia técnica ficticia desde el navegador: pista, dos respuestas
HTML, otra respuesta en Godot con teclado y cierre de 2 de 2 unidades. La base
conservó exactamente cuatro eventos y el trabajador simulado produjo un informe
pendiente de revisión, con la limitación de una sola ejecución. Se retiraron solo
las cuentas, sesiones, fuente, portada, copia, archivos, ejecución, eventos,
informe y solicitud temporales. El servidor de prueba se detuvo.

Las comprobaciones JavaScript incluyen:

```powershell
node learning/tests/player.test.cjs
node adaptations/tests/supports.test.cjs
node adaptations/tests/editor.test.cjs
```

Verificación de los pasos 24–28: se confirmó una suite completa de **431 pruebas
correctas en PostgreSQL**, después de corregir una expectativa antigua sobre la
redirección a la previsualización docente. Tras los últimos ajustes pasaron las
**4 pruebas sin base de datos del proveedor/esquema narrativo**, las pruebas
JavaScript anteriores, `manage.py check` y `git diff --check`.

**Pendiente de 24–28 resuelto el 7 de diciembre:** pasaron las **436 pruebas**
existentes antes del paso 29, incluidas la revocación concurrente del destinatario
al cerrar y la protección contra transacciones externas del trabajador. Se
confirmaron las nueve migraciones aplicadas de `adaptations` y `learning`, sin
desajustes en `makemigrations --check --dry-run`.

Verificación de los pasos 8 a 17: **342 pruebas completas correctas en
PostgreSQL**, incluidas las anteriores de cuentas, actividades y concurrencia,
y **23 comprobaciones del protocolo JavaScript**. `manage.py check`,
`makemigrations --check --dry-run` y `git diff --check` terminaron sin errores.
La migración `adaptations.0004_gemini_request` está aplicada en el entorno local.

```powershell
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

## Personalización de la SPEC 05

El botón **Configuración** del encabezado y los accesos **Accesibilidad** abren
un panel con fuentes, tamaño de texto de 50 a 300 %, paletas y colores para encabezado, cuerpo
y pie de página. Incluye OpenDyslexic como fuente local y una opción para
restablecer los valores. Las preferencias se conservan en la misma pestaña al
navegar y recargar durante la sesión.

El botón de sonido lateral activa la selección de texto: pulsa un bloque para
escucharlo o elígelo en la lista con teclado y activa Escuchar texto. El botón
Detener lectura cancela la voz; Escape o Terminar selección cierran el selector
y devuelven el foco al botón lateral. Se priorizan voces españolas del navegador.
Los datos de cuenta, correo, roles, sesión y «Próximamente» quedan excluidos.
El panel separa
el volumen de lectura del volumen de actividades y multimedia. El audio de
Godot se regula mediante un puente aislado que recibe el volumen de la página.
La lectura abarca el texto HTML. Los textos dibujados dentro del Canvas de una
actividad requieren soporte de esa actividad.

Las fuentes incluidas conservan su atribución y licencia en
`accounts/static/accounts/fonts/LICENSE-OpenDyslexic.txt`. Pasaron 120 pruebas
de cuentas y actividades en PostgreSQL local el 18 de noviembre de 2026.

### Integración de la SPEC 05 en la rama de la SPEC 04

El 7 de diciembre de 2026 se integró la personalización de la rama
`spec-05-funciones-de-personalizacion` en
`codex/spec-04-adaptacion-de-actividades-con-gemini`. Se conservaron la adaptación,
el editor, la publicación revisada, los resultados y los informes de la SPEC 04.

El volumen de actividad se aplica tanto al reproductor habitual como al iframe
de las plantillas adaptables. El servidor añade únicamente el puente de audio
controlado al HTML servido, después de verificar permisos y los archivos de la
plantilla; no cambia los archivos guardados ni sus hashes. La ruta del puente
requiere el mismo enlace firmado y autorización vigente. No se habilita
`allow-same-origin` ni se aceptan archivos arbitrarios fuera del registro.

La lectura de consigna de la SPEC 04 consulta el volumen de voz del panel común,
incluido el silencio en cero. Se ajustaron los avisos y el material de comparación
para conservar colores legibles al elegir la paleta oscura. Esto no sustituye
las validaciones completas de accesibilidad todavía pendientes.

Pasaron 474 pruebas completas en PostgreSQL sobre la integración final, además
de 52 pruebas enfocadas y las comprobaciones JavaScript de audio,
voz/apoyos, editor y ejecución y, en navegador, apertura con teclado, cierre con
Escape y retorno del foco, paleta oscura, silencio, restablecimiento y carga de
Godot con el puente incluido y sin errores de consola. La sincronización de
modelos no requiere migraciones nuevas. No se enviaron correos ni solicitudes
a Gemini durante esta comprobación del merge.

La prueba adicional comprobó OpenDyslexic cargada, texto al 200 % (32 píxeles en
la raíz), paleta oscura, guardado del editor con revisión 1 a 2 y persistencia al
abrir la previsualización. A 390 píxeles no hubo desbordamiento horizontal,
controles del editor recortados o sin etiqueta. La lectura de consigna respetó
el volumen cero después de actualizar las versiones de los recursos de
personalización, voz y controlador para evitar combinaciones antiguas en caché.
Se retiró la fixture ficticia temporal. Pasaron las 23 comprobaciones del
protocolo y `pip check`. La ampliación del texto de la app no equivale a comprobar
el zoom del navegador ni cierra los pendientes de lector de pantalla y dispositivos físicos.

## Actividades de Godot de la SPEC 03

Los alumnos acceden a **Actividades** desde el menú y ven un grid de las
actividades publicadas que les hayan asignado, con portada, nombre y descripción.
Los docentes y administradores acceden a **Gestionar actividades → Subir actividad**.

Preparar en Godot una exportación **Web**, con renderizador Compatibility,
un solo hilo y PWA desactivada. Comprimir todos los archivos exportados en un ZIP
y subirlo junto con una portada PNG, JPEG o WebP. Completar el nombre, la
descripción y los alumnos autorizados. La carga abre una previsualización.
Después de comprobar la actividad, completar los tres criterios de revisión
y pulsar **Publicar actividad** para habilitarla a esos alumnos.

El ZIP admite hasta 150 MiB y 300 MiB descomprimidos, con hasta 300 archivos.
La portada admite hasta 8 MiB. Los paquetes y portadas se almacenan en
`godotactividades/<identificador>/` y se entregan por vistas autorizadas. Incluir ese directorio
en el respaldo junto con PostgreSQL. El servicio debe tener permisos de escritura
en `godotactividades/`. `GODOT_ACTIVITIES_ROOT` define esta ubicación en la configuración.
La actividad se ejecuta aislada en un iframe mediante enlaces
firmados con vigencia de dos horas. Recargar la página de ejecución renueva el enlace.

Esta versión asigna permisos por alumno. El registro de resultados y la
asignación por curso se desarrollarán en especificaciones posteriores.

La prueba del reactor aportado detectó scripts compilados de Godot 4.5
incompatibles con el motor Web 4.7.2 disponible. Una actividad técnica exportada
con el Godot instalado sí se ejecutó e interactuó correctamente en el navegador.
Las cargas y archivos de esas pruebas se eliminaron. Pasaron 119 pruebas de
cuentas y actividades en PostgreSQL local el 15 de noviembre de 2026.

El 18 de noviembre de 2026 se integró `spec-03-actividades-de-godot` junto con
el diseño actualizado del inicio. Se instaló Pillow y se aplicó
`activities.0001_initial`. Pasaron las 120 pruebas completas en PostgreSQL,
incluida una regresión para ocultar los enlaces firmados de archivos de Godot
en los registros de Django. Los registros del proxy y del servidor HTTP de
producción requieren su propia configuración de ocultación.

Se comprobó la carga y publicación de una copia temporal del paquete técnico,
asignada a una cuenta ficticia. En el navegador, el estudiante inició sesión,
abrió el catálogo y ejecutó el contador de Godot: Tab y Enter incrementaron
el valor de 0 a 1. Se eliminaron esa actividad, sus archivos y las dos cuentas
temporales. El motor registró `Failed to assign PWA callback` porque el iframe
aislado impide usar service workers; la interacción funcionó conservando el
aislamiento. Queda revisar ese mensaje con una exportación compatible del motor.
Esta comprobación técnica no sustituye la validación pedagógica ni la auditoría
completa de accesibilidad.

## Desarrollo de la SPEC 01

El proyecto incluye el usuario personalizado con correo, la configuración mediante
django-environ y la migración inicial con restricciones de unicidad y espacios.
Los pasos 1 a 7 están verificados con las migraciones aplicadas en PostgreSQL local.
Incluyen allauth, acceso por correo, verificación de correo,
cierre de sesión mediante POST, registro público cerrado, grupos, envío y reenvío
de invitaciones y aceptación transaccional. El paso 7 incorpora la recuperación
de contraseña con pantallas y correo en español, enlace basado en `SITE_URL`,
respuesta pública genérica y manejo de errores de envío. Tras integrar la rama
`spec-02-pagina-principal-por-rol`, pasaron las 108 pruebas con PostgreSQL el
12 de noviembre de 2026. La integración incorpora el inicio por perfil y la
validación de un solo rol educativo por cuenta. La SPEC 02 figura como borrador.

### Preparar el entorno en Windows

Se verificó este incremento con Python 3.14.4 y Django 5.2.19.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Guardar la clave generada en `SECRET_KEY` de `.env`. Completar `DATABASE_URL`
con el usuario, contraseña, host y nombre de una base PostgreSQL de desarrollo.
El marcador `CAMBIAR_CONTRASENA` debe sustituirse por la contraseña del rol de
PostgreSQL indicado en la URL. La base y el rol deben existir en el servidor.
Las variables del proceso tienen prioridad sobre `.env`.

### Crear el esquema y el administrador

Con PostgreSQL disponible y las credenciales configuradas, ejecutar en este orden.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
```

`createsuperuser` solicita el correo y la contraseña del administrador.

### Abrir la pantalla de acceso

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Abrir `http://localhost:8000/accounts/login/` e ingresar con el correo y la
contraseña del superusuario. En el primer acceso, allauth solicita verificar el
correo. Durante el desarrollo, el mensaje y su enlace aparecen en la consola del
servidor. Abrir el enlace, confirmar el correo y volver a iniciar sesión para
acceder a Django Admin.

Los enlaces de verificación usan el origen definido en `SITE_URL`. El cierre de
sesión requiere un formulario POST.

### Probar los roles en desarrollo

Con las migraciones aplicadas y `DEBUG=True`, ejecutar este comando en otra terminal.

```powershell
.\.venv\Scripts\python.exe manage.py create_demo_users
```

El comando solicita una contraseña y su confirmación sin mostrarlas en pantalla.
La contraseña se usa para las cuentas ficticias nuevas de la siguiente tabla.

| Correo ficticio | Grupo | Destino al iniciar sesión |
| --- | --- | --- |
| `estudiante@aprendo.example` | estudiante | Inicio con acceso a «Actividades» asignadas |
| `docente@aprendo.example` | docente | Inicio con «Enviar invitaciones» y «Gestionar actividades» |
| `administrador@aprendo.example` | administrador | Acceso habilitado y enlace a gestión de cuentas |
| `pendiente@aprendo.example` | Sin grupo | Pantalla de espera |

Estas cuentas de desarrollo tienen su correo marcado como verificado. Repetir el
comando crea las cuentas faltantes y conserva las cuentas existentes. El comando
requiere `DEBUG=True`.

Cerrar la sesión del superusuario antes de probar cada cuenta en
`http://localhost:8000/accounts/login/`. El superusuario llega a Django Admin.
En el inicio de estudiante, «Actividades» abre su catálogo.
«Mi progreso» muestra ahora las prácticas propias vigentes y sus partes resueltas;
la reserva inicial de solo tutorial se sustituyó por el resumen estudiantil.
Abrir `/accounts/invitations/` directamente con esa cuenta devuelve HTTP 403.
Con la cuenta docente, «Enviar invitaciones» abre el formulario y «Gestionar
actividades» permite subir y publicar paquetes de Godot. «Revisar resultados»
abre las prácticas e informes autorizados.

### Asignar y retirar roles

Desde Django Admin, abrir **Cuentas → Usuarios**, seleccionar una cuenta y editar
sus grupos. También puede hacerlo una cuenta del grupo `administrador` mediante
**Gestionar cuentas y asignar roles**. Ese grupo recibe los permisos de consulta
y modificación de usuarios al aplicar las migraciones.

La gestión permite cambiar grupos y habilitación, con el correo como identidad
de solo lectura. Los tres grupos disponibles son `estudiante`, `docente` y
`administrador`. Seleccionar un solo rol educativo por cuenta. Si una cuenta ya
tiene ambos, su inicio pide contactar a un administrador para corregir la
asignación. Al aceptar una invitación se crea una cuenta
activa, con su correo verificado y sin grupos. Después un administrador le asigna
los roles correspondientes.

Para comprobar el cambio con una sesión abierta, iniciar sesión con la cuenta
pendiente en otro navegador, asignarle un grupo desde la administración y pulsar
**Comprobar mi acceso**. Retirar todos los grupos devuelve a espera en la siguiente
solicitud. Desactivar la cuenta bloquea su acceso. La gestión de roles exige
pertenecer al grupo `administrador` o ser superusuario.

### Enviar y reenviar invitaciones

Iniciar sesión como docente, administrador o superusuario y abrir
`http://localhost:8000/accounts/invitations/`. Docentes y administradores también
pueden abrir **Enviar invitaciones** desde su pantalla de acceso habilitado.
Desde Django Admin, **Ver el sitio** abre esa pantalla con el mismo enlace.

Ingresar un correo ficticio para las pruebas y pulsar **Enviar o reenviar
invitación**. En desarrollo con el backend de consola, el mensaje aparece en la
terminal del servidor. Los enlaces usan `SITE_URL` como origen.

Cada correo tiene un único registro de invitación. Un reenvío sustituye el resumen
SHA-256 del token y renueva las 48 horas de vigencia. La operación comprueba los
roles en el servidor y bloquea el registro durante la renovación. Un error de
envío revierte la emisión o renovación e informa al emisor para que reintente.

### Revisar el correo y aceptar una invitación

La consola del servidor es la terminal donde está ejecutándose `manage.py runserver`.
Puede usarse la terminal integrada de Codex o **Terminal → Nueva terminal** en
VS Code, desde la carpeta del proyecto. Mantener esa terminal abierta mientras se
usa la página.

Con el backend de consola, al enviar una invitación aparece allí un mensaje cuyo
asunto es **Invitación a Aprendo a mi Ritmo**. Copiar el enlace completo que contiene
`/accounts/invitations/accept/` y abrirlo en el navegador. En producción con SMTP,
el destinatario recibe ese enlace en su correo.

La página muestra el correo invitado como dato de solo lectura y solicita una
contraseña y su confirmación. Pulsar **Crear mi cuenta** completa el registro y
redirige al inicio de sesión. La cuenta queda activa, con un único correo principal
verificado y sin grupos. Después de iniciar sesión llega a la pantalla de espera
hasta que un administrador le asigne un rol.

Abrir el enlace permite revisar la invitación sin consumirla. La creación se
ejecuta mediante POST con CSRF dentro de una transacción que bloquea y comprueba
otra vez la invitación. Los enlaces inválidos, vencidos, usados o reemplazados por
un reenvío muestran una página de invitación no disponible. Un conflicto de correo
revierte el alta completa.

La aceptación usa `Referrer-Policy: strict-origin` para enviar el origen del
formulario y limitar el Referer al origen. Después de actualizar desde la política
anterior, volver a abrir el enlace original antes de completar el formulario.

Los manejadores de registro de Django ocultan los tokens de invitación en sus
mensajes, incluidos los de solicitudes, servidor y rechazo CSRF. Al definir la
infraestructura de producción, configurar también
la ocultación de esos enlaces en los registros del proxy y del servidor HTTP.

### Recuperar la contraseña

Abrir `http://localhost:8000/accounts/login/` y pulsar **¿Olvidaste tu contraseña?**.
También puede abrirse directamente `http://localhost:8000/accounts/password/reset/`.
Ingresar el correo de una cuenta habilitada y pulsar **Enviar enlace de recuperación**.

La confirmación muestra el mismo mensaje para cuentas habilitadas, deshabilitadas
y correos sin cuenta. Los mensajes de recuperación se envían a cuentas habilitadas.
En desarrollo, buscar **Recuperación de contraseña** en la terminal donde se ejecuta
`manage.py runserver`, copiar el enlace completo y abrirlo en el navegador. Con SMTP
configurado, el mensaje llega al destinatario por correo.

Allauth sustituye el token de la dirección por `set-password` antes de mostrar el
formulario. Elegir una contraseña, repetirla y pulsar **Guardar nueva contraseña**.
Al completar el cambio, pulsar **Iniciar sesión** y usar la nueva contraseña.
El acceso posterior se rige por los roles asignados y la habilitación de la cuenta.

El enlace usa los tokens del framework y el plazo de `PASSWORD_RESET_TIMEOUT` de
Django. Tras cambiar la contraseña, ese enlace pierde su validez. Una página de
enlace inválido, vencido o utilizado permite solicitar otro. Los formularios usan
CSRF y los límites de intentos de allauth. Ante un fallo de envío, el formulario
muestra un error para reintentar. Los enlaces del correo usan el origen `SITE_URL`.

### Comprobar este incremento

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Las pruebas del manager verifican normalización del correo, hash de contraseña e
indicadores en memoria. Las pruebas de base de datos comprueban escrituras directas,
correos duplicados con distintas mayúsculas, espacios exteriores, creaciones
concurrentes y el comando `createsuperuser`. Django crea una base PostgreSQL de
pruebas independiente y la elimina al finalizar. El rol configurado necesita
permiso para crear esa base de pruebas.

La suite cubre además login, verificación de correo, límites de intentos, CSRF,
logout, cierre del registro público, destinos según rol, asignación y retiro de
grupos con sesión abierta, acceso administrativo, peticiones manipuladas y el
comando de cuentas ficticias.

Las pruebas de invitación cubren permisos, correos existentes, rotación de tokens,
vencimiento exacto, CSRF, origen confiable del enlace, fallos de correo,
restricciones de PostgreSQL, emisiones y reenvíos concurrentes, aceptación de un
solo uso, correo y roles manipulados, login posterior, reversión del alta ante
conflictos y aceptaciones concurrentes. La aceptación con CSRF activo se verifica
con orígenes de localhost, 127.0.0.1 y HTTPS, además del rechazo de orígenes nulos
y ajenos con token CSRF válido. También comprueban la ocultación del token
en los mensajes de los registros de Django. Las pruebas de recuperación verifican el cambio y
login posterior, roles, cuentas deshabilitadas, cuentas sin grupo, enlace usado o
vencido, CSRF, límites de solicitudes, origen del enlace y fallos de envío. También
se prueban las funciones visibles por perfil, los roles educativos incompatibles
y dos guardados concurrentes de roles desde la administración. La suite completa
de cuentas y actividades, con 120 pruebas, pasó con PostgreSQL el 18 de noviembre
de 2026. Para ejecutar las comprobaciones que usan exclusivamente memoria,
puede usarse el siguiente comando.

```powershell
.\.venv\Scripts\python.exe manage.py test accounts.tests.test_managers accounts.tests.test_invitations.InvitationValidationTests accounts.tests.test_invitation_acceptance.InvitationLoggingTests accounts.tests.test_password_reset.PasswordResetLoggingTests
```

### Configuración

`SECRET_KEY` y `DATABASE_URL` son obligatorias. `DATABASE_URL` debe indicar
PostgreSQL. En producción también se requieren `ALLOWED_HOSTS` y `SITE_URL`
con HTTPS. Las sesiones terminan al cerrar el navegador y las cookies usan HTTPS
cuando `DEBUG=False`.

El correo usa consola durante el desarrollo. Las variables SMTP están documentadas
en `.env.example`. La configuración rechaza TLS y SSL simultáneos.

### Gmail para correo de pruebas

El backend SMTP existente permite usar Gmail para invitaciones, verificación y
recuperación de contraseña sin incorporar otra API ni cambiar esos flujos.
En la cuenta remitente, activar la verificación en dos pasos y crear una
[contraseña de aplicación](https://support.google.com/mail/answer/185833?hl=es)
para «Aprendo a mi Ritmo — pruebas». La disponibilidad depende del tipo y las
restricciones de la cuenta. No usar la contraseña habitual ni guardarla en Git.

Completar en `.env` local:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=tu-cuenta-de-pruebas@gmail.com
EMAIL_HOST_PASSWORD=CONTRASENA_DE_APLICACION
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
DEFAULT_FROM_EMAIL=tu-cuenta-de-pruebas@gmail.com
```

Mantener el backend de consola hasta completar las credenciales. Reiniciar Django
después del cambio. Para enviar únicamente correo no es necesario activar POP
ni IMAP. La configuración de servidor/puerto está documentada por
[Google](https://support.google.com/mail/answer/7104828?hl=es).
El 7 de diciembre de 2026 se verificaron conexión STARTTLS y autenticación real
con Gmail, sin enviar mensajes, y se activó el backend SMTP en `.env` local.
La comprobación de Django fue correcta; `.env` continúa excluido de Git.
Después, con autorización del usuario, Gmail aceptó un mensaje de prueba enviado
a la misma cuenta remitente. Esto confirma aceptación SMTP de un correo; la
aparición en la bandeja de entrada queda por confirmar por el destinatario.
La comprobación local de configuración no demuestra entrega: verificar con un
mensaje ficticio a una dirección de prueba indicada por el responsable. No enviar
correos reales ni reutilizar datos de estudiantes durante esa validación.

El informe y los diagramas están excluidos mediante `.gitignore`.

## SPEC 06: interfaz y requisitos SENADIS

La rama añade navegación y ayuda coherentes, mapa por permisos, formularios con resumen de errores, controles de lectura/contraste/movimiento y ejecución de Godot a petición. Ver [alcance](specs/06-interfaz-requisitos-senadis.md) y [matriz de la guía y validación](docs/validacion-spec06-senadis.md). La matriz incluye pendientes; no acredita conformidad integral.


### Cambio del lector en SPEC 06 · 9 de diciembre de 2026

La lectura global ya no agrega controles a títulos y párrafos. La entrada lateral
reserva espacio para evitar cubrir el contenido; los controles de selección
aparecen solo a petición. Los valores de campos y contraseñas no se leen.
La selección no cambia los roles, encabezados ni el orden de tabulación de los
bloques. En modo selección, pulsar un enlace dentro de un párrafo lee ese bloque;
terminar la selección recupera su navegación normal.

Regresión DOM reproducible con voz simulada, sin dependencias adicionales:

```powershell
.venv-senadis/Scripts/python.exe accounts/tests/serve_speech_selector.py
```

Abrir http://127.0.0.1:8001/ en un navegador y pulsar Ejecutar pruebas. El servidor
solo expone el fixture y sus tres recursos; detenerlo al finalizar. Esta prueba
no verifica la pronunciación real ni sustituye un lector de pantalla.


## Tutorial contextual de la SPEC 07

El botón del **sombrero de graduación**, debajo del de lectura, abre la guía de
la página actual para estudiantes y docentes. Cada vista de actividades,
materiales, borradores, publicación, resultados, invitaciones, ayuda y mapa
tiene su explicación. Los reproductores distinguen paquetes Godot y actividades
adaptables; sus apoyos se describen según lo habilitado. En el inicio se conserva
la orientación general por rol.

La guía y el aviso aparecen como globos de viñeta junto al sombrero, con una
punta que señala el botón. Flotan sobre la página y no desplazan la navegación
al abrirse. La bocina queda encima del sombrero, en una columna lateral.

La primera visita autorizada presenta un globo que explica el sombrero.
La migración `accounts.0004_user_tutorial_intro_seen` guarda únicamente la marca
booleana por cuenta. No depende de cookies, sesión o dispositivo y no registra
páginas visitadas, tiempos ni finalización de pasos. Un POST protegido por CSRF
comprueba la cuenta actual y autoriza una sola presentación, incluso entre
pestañas. Escape o Entendido cierran el aviso; Abrir tutorial de esta página
abre la guía actual. La guía manual sigue disponible después del aviso.

La guía contiene una explicación breve de las funciones de la página, sin
preguntas, pasos ni selección de opciones. La guía y el aviso permanecen abiertos
al pulsar fuera y permiten usar la bocina para escuchar sus textos. El aviso no
bloquea los controles del resto de la página. Cerrar devuelve el foco al sombrero;
Escape termina primero la selección de lectura. Sin JavaScript se ofrece la guía en texto.

La SPEC 07 habilitó inicialmente Mi progreso, Asistente y Soporte solo con su guía.
En la versión actual, Mi progreso muestra prácticas propias, Soporte permite
enviar mensajes y el asistente estudiantil fue retirado. Las guías describen
las funciones vigentes de cada página y conservan los límites de acceso por rol.

Detalles: [SPEC 07](specs/07-tutorial.md). Regresiones de interacción:

```powershell
node accounts/tests/tutorial.test.cjs
node accounts/tests/tutorial-intro.test.cjs
```
## Integración y pruebas del 12 de diciembre de 2026

Se incorporó `spec-06-interfaz-requisitos-senadis` (`951ed4c`) a la rama local de
pistas, conservando ambas funcionalidades. Pasaron 518 pruebas PostgreSQL y las
comprobaciones JavaScript y de navegador. Se corrigió el bloqueo de generación
causado por la interacción entre la guardia de sesión y el estado ocupado del
formulario. Alcance, recorridos, respaldo y pendientes en el
[informe de integración](docs/pruebas-integracion-2026-12-12.md).

En una actualización posterior se integró también `spec-07-tutorial` (`1be5c33`),
conservando las pistas y la corrección de generación. Se aplicó
`accounts.0004_user_tutorial_intro_seen` y pasaron 544 pruebas completas PostgreSQL
y las once suites JavaScript. La plataforma local se reinició en el puerto 8000.

## Actividades visuales y creación guiada — SPEC 09

En **Adaptar actividades → Preparar material** se puede seguir el recorrido
Material, Actividad, Generación, Edición, Prueba y Publicación. Los cuatro formatos
admiten fichas, secuencias y recursos privados del Word o cargados por el docente.
La presentación textual sigue disponible. Elegir una modalidad visual permite a
Gemini proponer figuras estructuradas; la plataforma las dibuja sin otra IA de imágenes.

El editor ofrece cantidades, formas, colores, celdas, etapas y descripciones con
vista previa. Los cambios se guardan explícitamente y dejan pendiente la revisión.
La publicación visual requiere seis controles y una plantilla compatible; nunca
se publica automáticamente. Una publicación existente puede convertirse en otro
borrador mediante **Crear otra versión con apoyos visuales**.

Se conservó un borrador visual revisable de «Quema de secuencias», sin cambiar la
actividad anterior. Las rutas, límites de imágenes, pruebas, restricciones del
proveedor y pendientes pedagógicos están en el
[registro de la SPEC 09](docs/spec-09-validacion.md).

En instalaciones nuevas, aplicar migraciones y construir las plantillas siguiendo
el [README de Godot](godot/adaptive-activities/README.md). La exportación visual es
`1.1.4` para nuevas creaciones; las publicaciones anteriores conservan su versión. Consultar candidatos
sin uso con `manage.py purge_visual_preparations`; el borrado requiere `--apply`.

## Creación de actividades — SPEC 10

El paso **Actividad** explica los cuatro formatos y enlaza demostraciones sin
consumir cuota. **Generación** resume objetivo, nivel, apoyos, imágenes y modalidad
texto/PDF; los errores orientan sobre el campo que debe revisarse. El prompt
`adaptation-v6` exige contexto visible y permite abstenerse sin generar una actividad.
Las propuestas siguen necesitando corrección y aprobación humana.

Se comprobó generación real, edición, publicación temporal, respuesta y registro
de resultados en los cuatro formatos. Se conserva un nuevo borrador visual de
«Quema de secuencias», generado desde su fragmento textual revisado. El PDF completo
agotó el tiempo de espera y no se declara validado. El timeout predeterminado es
75 segundos, con reintentos explícitos y las mismas cuotas.

La exportación 1.1.4 corrige el contraste de las opciones en Godot. Las versiones
anteriores no se sobrescriben. Duplicar/eliminar ejercicios se pospuso (P1) para
priorizar la estabilidad del recorrido completo. Evidencia, rutas y límites en el
[registro de la SPEC 10](docs/spec-10-validacion.md).

Las páginas abiertas comprueban cambios de cuenta o permisos entre pestañas y
ocultan la vista anterior, conservando los formularios sin enviar. Para probar
docente y alumno simultáneamente, usar perfiles de navegador separados o una
ventana de incógnito. Causa, pruebas y límites en el
[registro del cambio de sesión](docs/correccion-cambio-cuenta-2026-12-15.md).

## Servicio al cliente — SPEC 11

**Soporte** permite a alumnos, docentes y administradores con correo verificado
enviar una consulta: tema, mensaje de 10–3000 caracteres y una imagen opcional
PNG/JPG/WebP de hasta 5 MiB y 16 megapíxeles. La imagen se valida y recodifica
sin conservarla en archivos públicos. El correo de respuesta proviene de la cuenta.
La confirmación aparece después de la aceptación del envío; un resultado incierto
ofrece **Comprobar envío**, sin reenviar automáticamente. Sin JavaScript se muestra
una confirmación textual; después de un error hay que seleccionar otra vez la imagen.

Aplicar `python manage.py migrate` y configurar en el servidor:

```dotenv
EMAIL_BACKEND=accounts.backends.resend.EmailBackend
RESEND_API_KEY=
DEFAULT_FROM_EMAIL=
SUPPORT_TO_EMAIL=
SUPPORT_REQUESTS_PER_HOUR=3
SUPPORT_REQUESTS_PER_DAY=10
SUPPORT_METADATA_RETENTION_DAYS=7
```

Usar un remitente autorizado. Con `onboarding@resend.dev`, el destinatario de
pruebas debe ser el dueño de la cuenta Resend. Los valores privados van en `.env`.
Si falta la configuración, Soporte informa el problema sin intentar enviar.
Los límites cuentan llamadas iniciadas, incluidos rechazos; repetir la misma
solicitud o consultar su estado no consume otro intento. Los errores definitivos
permiten un intento manual nuevo, mientras que un timeout conserva el resultado
incierto. Una pestaña sin enviar conserva texto e imagen mientras permanezca abierta.

PostgreSQL guarda únicamente metadatos temporales para evitar duplicados, sin
cuerpo, captura ni nombre original. Programar una ejecución diaria en el entorno
de despliegue, bajo la misma configuración de la aplicación:

```powershell
python manage.py purge_support_submissions --dry-run
python manage.py purge_support_submissions --apply
```

Sin `--apply` el comando solo consulta. La programación del despliegue y la
retención del buzón son tareas independientes. Para la carga HTTP, permitir al
menos 8 MiB en el proxy/WAF, incluidos campos y envoltura multipart; conservar
la validación de 5 MiB de la imagen en Django. El servidor local se probó con
carga multipart y archivos temporales; no se validó un proxy de producción.

Evidencia de pruebas y entrega real en el [registro de la SPEC 11](docs/spec-11-validacion.md).

## Cursos y alumnos — SPEC 12

El docente dispone de **Mis cursos** para crear grupos con nombre y descripción,
buscar alumnos registrados por su correo completo y confirmar su incorporación.
Un alumno puede pertenecer a varios cursos. Buscar no incorpora cuentas ni envía
invitaciones. Administración puede supervisar y gestionar los cursos existentes;
cada uno conserva un único docente responsable.

En el curso se asignan actividades ya publicadas del mismo responsable. También
se pueden elegir cursos al subir Godot o preparar una publicación adaptable.
Los integrantes actuales y futuros reciben acceso; los cursos vacíos se identifican
en el selector. La publicación sigue necesitando revisión humana. Si el padrón
cambia antes de confirmar, se debe actualizar la preparación o revisión.

**Retirar alumno**, **Retirar actividad** y **Archivar curso** requieren confirmación.
Eliminan solo el acceso otorgado por esa relación; una asignación individual u
otro curso vigente pueden seguir autorizando la actividad. El archivo conserva
información y resultados, con consulta posterior, sin restauración desde la interfaz.

El alumno mantiene su catálogo **Actividades**, con nombres de sus cursos y sin
padrones de compañeros. Una actividad no se duplica por recibirla de varios cursos.
Las ejecuciones e informes conservan las mismas métricas y caducidades. Esta versión
no añade filtros ni promedios de resultados por curso.

Después de actualizar el código, ejecutar `python manage.py migrate` antes de
iniciar la plataforma. `courses.0001_initial` crea tablas vacías: no incorpora alumnos
ni modifica asignaciones anteriores. No hay variables ni dependencias nuevas.

Los cambios de autorización se serializan en PostgreSQL con una puerta transaccional
exclusiva para cambios de cursos/publicación y compartida para operaciones
estudiantiles. Se adquiere antes de bloquear ejecuciones y no se mantiene durante
llamadas a IA o correo. Es una solución conservadora dentro de Django; la SPEC no
acredita todavía objetivos de carga o concurrencia de producción.

Pruebas, compatibilidad y límites en el [registro de la SPEC 12](docs/spec-12-validacion.md).

## Mi progreso del alumno

**Mi progreso** muestra las prácticas propias vigentes de actividades que el alumno
conserva asignadas, por curso o individualmente. Incluye prácticas finalizadas/en
curso, fecha, partes resueltas, una barra de avance y acceso para continuar o volver
a practicar. Finalizar no implica haber resuelto todas las partes: ambas situaciones
se distinguen. El historial se pagina de diez en diez y explica los estados vacíos.

Esta corrección reemplaza la pantalla que solo contenía su tutorial. Usa métricas
existentes, sin nuevas tablas, ampliación de retención, diagnósticos, rankings ni
llamadas a IA. Los paquetes sin registro no producen avances. Evidencia y límites
en [Mi progreso del alumno](docs/mi-progreso-del-alumno.md).


## Modelo institucional y presupuesto

El proveedor de identidad del Colegio Mary Ward sigue sin confirmar. El acceso
actual utiliza invitaciones, correo verificado y contraseña local; SSO institucional
es una integración propuesta mediante OpenID Connect, todavía no implementada.
No existe despliegue ni facturación de nube. El OPEX real no está disponible y la
referencia histórica de AWS no constituye un costo operativo validado.
Véase [modelo institucional de acceso, despliegue y costos](docs/modelo-institucional-y-costos.md).

La [revisión de cronograma y presupuesto](docs/revision-cronograma-y-presupuesto.md)
precisa el período 13/08–16/12/2026, con 16 semanas de trabajo y dos de margen,
CAPEX por horas nominales y OPEX de piloto separado del desarrollo. Las cifras
son estimaciones y no acreditan horas ejecutadas, facturas ni adopción institucional.

La [validación del recorrido completo del bloque 1](docs/bloque-1-recorrido-completo-2026-12-16.md)
registra la invitación y bienvenida, cursos, preparación/publicación y práctica,
progreso, informe docente y revocación. Pasaron 670 pruebas Django, 16 archivos
JavaScript y 23 comprobaciones del protocolo. La generación y la interpretación
usaron simuladores explícitos; no se enviaron correos reales ni se llamó a Gemini.

La [validación de documentos del bloque 2](docs/bloque-2-documentos-2026-12-16.md)
registra 39 casos de carga y preparación, incluidas conversiones reales con Docker
y el Word de secuencias. Se corrigieron la pérdida de texto en tablas anidadas y
el error interno con XML demasiado profundo. La carga directa de PDF sigue sin
estar implementada; se prepara PDF desde Word, sin llamadas a Gemini en esta prueba.
La suite Django completa pasó 673 pruebas en PostgreSQL tras estas correcciones.

La [validación de Gemini del bloque 3](docs/bloque-3-gemini-2026-12-16.md)
documenta cinco propuestas reales válidas, la abstención por material insuficiente
y la corrección de respuestas visuales mal formadas. Pasaron 675 pruebas Django.
Ordenar, la prueba de instrucciones incrustadas y la interpretación real del
informe quedaron inconclusos por esperas agotadas del proveedor; las métricas
y los originales se conservaron. Las llamadas usaron solo material ficticio.

El [seguimiento de las esperas de Gemini](docs/correccion-esperas-gemini-2026-12-16.md)
añade `GEMINI_THINKING_LEVEL` y `GEMINI_ANALYSIS_THINKING_LEVEL`; vacíos conservan
el nivel del proveedor o heredan el general, respectivamente. En local se probaron
`low` para actividades y `minimal` para informes con `gemini-3.5-flash`.
Ordenar y la nota incrustada pasaron la integración. El 17 de diciembre, tras
el reinicio de cuota, el informe también completó generación y revisión en QA,
conservando las métricas. HTTP 429 ahora muestra un aviso específico. Pasaron
681 pruebas completas y 24 enfocadas finales.

El [bloque 4 de accesibilidad e interfaz](docs/bloque-4-accesibilidad-e-interfaz-2026-12-17.md)
incluye 19 muestras de reflujo, navegación por teclado, ayudas y figuras. Se
corrigieron los avisos de validación de Soporte y los nombres accesibles de
retirada en cursos. Pasaron 53 pruebas enfocadas, 17 archivos JavaScript y 23
comprobaciones del protocolo. Lector real, zoom real, dispositivos físicos y
Escape desde Canvas siguen pendientes; no se declara conformidad integral.

El [seguimiento de accesibilidad y dispositivos del 18 de diciembre](docs/seguimiento-accesibilidad-dispositivos-2026-12-18.md)
añade 30 muestras de reflujo de alumno/docente, revisión administrativa, diálogos
en orientación horizontal emulada y una prueba con zoom real de Edge al 200 %.
Corrige el nombre accesible del buscador administrativo y los estados de cuenta
en inglés; pasaron 27 pruebas enfocadas y dos archivos JavaScript. Siguen
pendientes los dispositivos físicos y la revisión integral de accesibilidad. No se declara
conformidad integral.

La [corrección de Escape dentro de Godot](docs/correccion-escape-godot-2026-12-18.md)
resuelve una interferencia con la comprobación de sesión: ahora termina primero
el retorno del foco y después se comprueba el acceso, conservando su protección.
Se verificó el foco estable y la vuelta a HTML en los cuatro formatos con Godot
real en Edge, sin instrumentación. Pasaron 33 pruebas Django, los 17 archivos de
pruebas JavaScript y las 23 comprobaciones del protocolo.

Las [pruebas de lectura audible](docs/pruebas-lectura-audible-2026-12-18.md)
incluyen la confirmación del usuario de que se entienden la consigna y la lectura
de la bocina en su PC. Se corrigieron eventos tardíos, coordinación entre lectores
y avisos de detención. Pasaron 24 pruebas Django, 18 archivos JavaScript,
32 comprobaciones del selector en Edge y las 23 del protocolo. La navegación
integral de todas las pantallas con lector de pantalla sigue pendiente.

La [revisión representativa con Narrador](docs/pruebas-narrador-2026-12-18.md)
cierra ocho comprobaciones con escucha confirmada por el usuario: figuras,
Escape desde Godot, errores, configuración, acciones de curso, métricas,
informe y administración. No se reprodujeron errores nuevos ni se modificó
código de producción en esa pasada. La lectura interna completa del Canvas,
otros dispositivos y la validación con usuarios siguen fuera de esta evidencia.

Las [pruebas del interior de Godot](docs/pruebas-interior-godot-2026-12-18.md)
comprueban los cuatro formatos con teclado y respuestas reales al servidor en QA.
La exportación 1.1.13 corrige escala y recortes, ampliación y desplazamiento de
figuras, foco en botones deshabilitados y avisos vacíos o parcialmente visibles.
Las publicaciones anteriores conservan su versión. El modo HTML sigue siendo
la alternativa semántica para lectores de pantalla; esta pasada no acredita
accesibilidad integral del Canvas ni uso en teléfonos físicos.

El [cierre técnico de accesibilidad del DOM](docs/cierre-accesibilidad-2026-12-19.md)
evalúa 30 pantallas con Lighthouse 13.6.0. La matriz final alcanza 100/100 en las
30, tras corregir un atributo ARIA inválido en las vistas previas del editor.
Incluye 32 muestras de reflujo, errores, diálogos y navegación por teclado;
pasaron 23 pruebas Django enfocadas. No se confirmó nueva escucha con Narrador
porque el usuario no podía escuchar. Se conservan las confirmaciones anteriores;
dispositivos físicos, usabilidad y evaluación integral de accesibilidad siguen
requiriendo validación aparte.

El [recorrido completo con el Word real](docs/recorrido-word-real-2026-12-20.md)
comprueba carga, conversión a PDF, adaptación de dos secuencias mediante texto
revisado y Gemini real, edición, portada, publicación y asignación por curso,
respuestas HTML/Godot, pistas, Mi progreso e informe real revisado solo en QA.
Corrige el estado del reintento tras un fallo y el estiramiento desigual de las
fichas HTML. Pasaron 703 pruebas completas, 44 enfocadas finales y siete archivos
de pruebas JavaScript. La generación del PDF completo agotó la espera; el éxito
corresponde al fragmento textual del Word y no acredita revisión pedagógica PIE.

El [seguimiento de invitación real y PDF](docs/pruebas-invitacion-real-y-pdf-2026-12-20.md)
confirma recepción de una invitación en el correo autorizado, bienvenida,
creación de contraseña por el usuario e ingreso. La cuenta nueva está activa,
verificada y habilitada como docente por solicitud del usuario, con acceso a sus
herramientas y rechazo de administración y material ajeno. El PDF real se convirtió correctamente, pero tres generaciones
no produjeron una propuesta válida. Se corrigieron los mensajes de figuras y
el enlace de reintento sin relajar la validación. La suite final pasó 704 pruebas.

La [continuación con el PDF completo](docs/generacion-desde-pdf-2026-12-21.md)
obtuvo un borrador válido de dos ejercicios con figuras y respuestas comprobadas
contra el anexo, mediante Gemini real en 41,525 segundos. Se distingue HTTP 503
de los errores genéricos, conservando material y reintento explícito. El borrador
permanece pendiente de revisión docente y sin publicar.
La suite final completó 705 pruebas Django/PostgreSQL correctas.

El [recorrido de ese borrador PDF](docs/recorrido-pdf-real-2026-12-22.md)
comprobó publicación solo en QA, asignación por curso, resolución en HTML/Godot,
pistas después de tres errores y progreso de 2 de 2 partes. Pasaron 37 pruebas
enfocadas y 40 comprobaciones HTTP de acceso. La nueva interpretación del informe
quedó inicialmente pendiente tras tres respuestas 503 de Gemini, conservando las métricas.
En un reintento posterior solicitado por el usuario, Gemini generó la interpretación
en 19,900 segundos; las métricas y permisos se verificaron y el informe quedó
pendiente de revisión docente. El registro conserva tanto el bloqueo inicial
como el resultado posterior.

El [formato visual compartido](docs/formato-visual-compartido-2026-12-22.md)
agrupa el contenido en recuadros y presenta la navegación como botones en alumno,
docente y administración, incluidos los enlaces dentro de la misma página.
Se comprobaron 68 muestras de pantalla y se corrigió un conflicto de contraste
en Resultados. Pasaron 705 pruebas completas y 42 enfocadas tras ajustar el menú.
La [regresión posterior](docs/regresion-formato-visual-2026-12-22.md) repitió 705
pruebas de backend y corrigió la advertencia de Soporte al restaurar un formulario
vacío; pasaron después 30 pruebas de Soporte y 18 suites JavaScript.

La [auditoría del diseño final](docs/auditoria-diseno-final-2026-12-22.md) corrigió
los nombres de las ampliaciones y el desbordamiento de los pasos a 320 px con
texto al 300 %. Se comprobaron manualmente 31 vistas/perfiles y pasaron 36 pruebas
Django y tres suites JavaScript. Lighthouse reportó 100/100, pero la revisión
posterior identificó carga incompleta en las 26 rutas autenticadas y sus ocho
repeticiones: esos puntajes quedaron registrados como parciales. El
[seguimiento de las 26 rutas autenticadas](docs/auditoria-autenticada-26-2026-12-22.md)
corrigió la preparación de cookies del auditor y completó las 26 mediciones con
100/100, sin avisos ni infracciones automáticas, comprobando el contenido y rol
esperados antes y después del análisis. Pasaron 18 regresiones del auditor.
Las [pruebas reales con Narrador](docs/pruebas-narrador-diseno-final-2026-12-22.md)
recogen seis confirmaciones del usuario y la corrección de contraste en la
navegación administrativa, con diez pruebas de accesibilidad finales correctas.
La última escucha administrativa, dispositivos físicos y validación PIE siguen
identificados por separado.

El [bloque 5 de rendimiento](docs/bloque-5-rendimiento-2026-12-17.md) incorpora
paginación de actividades, lectura compartida de publicaciones y menos consultas
repetidas de roles. En QA, 100 sesiones completaron 2.000 solicitudes sin errores;
el p95 bajó de 7,51 a 5,36 segundos con las correcciones y conexiones WSGI
reutilizadas. Las 28 muestras locales de FCP quedaron entre 64 y 304 ms. La espera
bajo carga sigue siendo alta: no se acredita todavía el objetivo de 100 usuarios
sin degradación relevante ni la capacidad de producción.

El [seguimiento de rendimiento con 100 usuarios](docs/mejora-rendimiento-100-usuarios-2026-12-17.md)
reduce el registro a 53 consultas y añade el arranque local multiproceso con entrada
común. En una nueva comparación, el p95 pasó de 5,65 a 2,58 segundos para 2.000
solicitudes; una pasada ampliada de 4.000 solicitudes terminó sin errores, con
p95 de 2,75 segundos. El informe incluye los comandos para usar este arranque;
`runserver` conserva su finalidad de desarrollo. No se acredita capacidad AWS.

El [bloque 6 de preparación de validación pedagógica](docs/bloque-6-revision-tecnica-y-pauta-pie-2026-12-17.md)
incluye cuatro muestras matemáticas ficticias, 17 respuestas comprobadas con
oráculos independientes y una [pauta para el docente/PIE](docs/validacion-pie/pauta-docente.md).
Pasaron 91 pruebas Django y tres archivos JavaScript, sin reproducir un defecto
nuevo en los casos revisados. La revisión y aprobación pedagógica siguen pendientes
de la contraparte; las muestras no se publicaron en la plataforma habitual.

El [bloque 7 de operación y recuperación](docs/bloque-7-operacion-y-recuperacion-2026-12-17.md)
corrige el falso anuncio de disponibilidad con un puerto ocupado y refuerza el
cierre de procesos. Pasaron 700 pruebas completas. Un ensayo separado recuperó
tres cuentas ficticias, cuatro actividades y 49 archivos con hashes coincidentes,
con restauración y verificación local en 26,874 segundos. La retención conservó
datos vigentes y originales. El [procedimiento operativo](docs/procedimiento-operacion-y-recuperacion.md)
distingue este ensayo de la supervisión, HTTPS y recuperación productivos,
que todavía requieren configuración y validación en la infraestructura elegida.
