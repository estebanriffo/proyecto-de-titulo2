# SPEC 06 — Pistas docentes tras tres intentos fallidos

> **Estado:** Implementado
>
> **Depende de:** SPEC 01 — Autenticación y registro por invitación; SPEC 03 — Actividades de Godot; SPEC 04 — Adaptación y análisis pedagógico con Gemini; SPEC 05 — Funciones de personalización
>
> **Fecha:** 2026-12-12
>
> **Objetivo:** Mostrar al alumno un botón para consultar pistas revisadas por el docente después de tres intentos fallidos en el mismo ejercicio.

## Decisiones confirmadas

El usuario reemplazó la propuesta de chat con historial por un botón de pistas que aparece después del tercer error en el mismo ejercicio.

Posteriormente descartó generar la pista con IA en el momento de solicitarla y eligió contenido previamente revisado por el docente. Esta SPEC no requiere contratar ni configurar otro proveedor.

El cambio afecta a la ayuda estudiantil. No retira las funciones de adaptación y análisis de la SPEC 04 ni modifica su configuración o condiciones de activación.

## Alcance

**Incluye**

- Reutilizar las pistas de `ActivityAdaptation.content.items[].hints`, los apoyos configurados y la revisión humana exigida antes de publicar.
- Ocultar el botón «Pedir una pista» hasta registrar tres errores en una misma unidad evaluable de la ejecución actual.
- Calcular la disponibilidad en el servidor a partir de eventos persistidos, con identidad y permisos de la sesión.
- Aplicar el mismo estado a las respuestas realizadas desde HTML o Godot.
- Mostrar las pistas existentes por orden, mediante una acción explícita del alumno, conservando el límite actual de hasta tres pistas.
- Recuperar el estado al recargar, cambiar de ejercicio o alternar entre HTML y Godot.
- Reiniciar los contadores para otra actividad o una nueva práctica de la actividad finalizada.
- Mantener las preferencias de presentación y lectura de la SPEC 05.

**Fuera de alcance**

- Chat, mensajes de texto libre, memoria conversacional o contexto entre actividades.
- Generación de pistas mediante IA durante la ejecución estudiantil.
- Nuevos proveedores, contratación, facturación o cambios en claves de Gemini.
- Instrumentar paquetes Godot antiguos o de terceros que no usan el controlador de la SPEC 04.
- Modificar puntuaciones, agregar penalizaciones, diagnósticos o perfiles del alumno.
- Retirar las funciones docentes de IA existentes.

## Comportamiento funcional

### Qué cuenta como intento fallido

Un intento fallido es un evento `StudentInteractionEvent` de tipo `answer` cuyo resultado `is_correct` es falso, validado y guardado por el servidor.

El contador corresponde a `(run_id, unit_key)`. En elegir y ordenar, la unidad es el ejercicio completo. En relacionar y clasificar, cada elemento evaluable tiene su propia unidad, conforme al contrato existente. Tres elementos erróneos diferentes en un solo envío no desbloquean las pistas de ninguno de ellos.

Se cuentan errores acumulados en esa unidad durante la ejecución, no solicitudes HTTP ni errores de validación del formulario. Un reenvío con el mismo UUID conserva el evento original y no incrementa el contador.

### Visibilidad y consulta

Con cero, uno o dos errores, el botón está oculto y no es enfocable ni aparece como control disponible para lectores de pantalla.

Al guardarse el tercer error, aparece «Pedir una pista» si el apoyo `graded_hints` está habilitado y la unidad dispone de pistas. Su aparición se anuncia de forma breve, sin mover el foco automáticamente.

En relacionar y clasificar, el selector de elemento permite consultar la disponibilidad propia de cada unidad. Cambiar el selector no suma ni traslada errores entre elementos.

Pulsar el botón entrega la siguiente pista revisada y registra el evento existente de solicitud. No vuelve a exigir tres errores para cada pista posterior. Al agotarlas, las pistas consultadas permanecen disponibles como texto y se comunica que no hay más.

Si el docente no habilitó el apoyo o no incorporó pistas, no se presenta un botón que no pueda funcionar. La previsualización docente conserva acceso a las pistas para revisarlas sin simular tres errores ni guardar resultados de estudiantes.

La llamada directa a la API antes del umbral se rechaza sin entregar texto de pistas ni registrar su consulta. El contenido público y el paquete enviado al iframe siguen excluyendo pistas y soluciones.

### Persistencia y reinicio

Recargar o volver a un ejercicio de la misma ejecución conserva sus errores y pistas consultadas. Cambiar de ejercicio muestra su propio estado; no borra la evidencia de los anteriores.

Otra actividad utiliza otra ejecución y comienza con sus propios contadores en cero. Volver a una actividad con ejecución abierta reanuda su estado, conforme al comportamiento existente. «Volver a practicar», después de finalizar, crea una nueva ejecución con contadores en cero.

Un acierto no borra errores anteriores ni pistas consultadas. La ejecución cerrada, caducada o sin autorización no admite nuevas solicitudes. Se conserva la semántica de repetición idempotente de solicitudes ya aceptadas, sin saltarse autorización y vigencia.

### Errores de conexión

Un fallo de red muestra un mensaje breve y permite reintentar la misma solicitud sin duplicar eventos. No consume otra pista ni adelanta el índice hasta obtener confirmación del servidor. No hay dependencia de una API externa para entregar la pista.

## Modelo de datos y contrato

No se crea un modelo de conversaciones ni una tabla adicional de contadores. Se reutilizan:

- `ActivityAdaptation`: contenido publicado fijo, apoyos y pistas revisadas.
- `StudentActivityRun`: identidad, actividad, revisión, manifiesto, estado y caducidad.
- `StudentInteractionEvent`: unidad, resultado de respuesta e índice de pista solicitada.

Un servicio compartido en `learning/hints.py` proyectará por unidad: `unit_key`, `failed_attempts`, `hints_available`, `unlocked`, `next_hint_index` y `exhausted`. El umbral será una constante del servidor igual a 3.

El estado no incluirá soluciones ni texto de pistas todavía no solicitado. Las pistas ya consultadas podrán recuperarse mediante una operación autorizada para reconstruir la pantalla sin crear eventos nuevos.

`learning/api.py` expondrá el estado de pistas de una ejecución autorizada mediante GET sin mutaciones. Las respuestas de inicio/reanudación, intento y consulta incluirán el estado pertinente para actualizar la interfaz. La ruta concreta se incorporará al módulo de rutas existente de actividades.

`request_hint` comprobará el umbral dentro de la transacción y bajo el bloqueo de ejecución ya utilizado. No confiará en contadores, estado de desbloqueo o resultados aportados por el navegador. Se conservarán las comprobaciones de apoyo, unidad, índice, vigencia, permisos y UUID.

Las consultas seguirán la retención y eliminación de ejecuciones/eventos de la SPEC 04. No se guardarán selecciones nuevas ni datos personales adicionales.

## Archivos previstos

- Nuevo `learning/hints.py`: cálculo y proyección del estado de ayuda.
- `learning/services.py`: comprobación del umbral y devolución del estado autorizado.
- `learning/api.py` y `activities/urls.py`: estado y contratos HTTP de ejecución.
- `learning/runtime.py`: reutiliza sin modificaciones la URL base de ejecuciones que ya proporciona; el cliente deriva de ella la ruta de estado.
- `learning/static/learning/player.js`: recuperación y sincronización del estado canónico.
- `adaptations/static/adaptations/preview.js`: botón, selector, índice confirmado y actualización tras respuestas HTML/Godot.
- `templates/adaptations/preview.html`: ocultación inicial exclusiva del alumno y mensajes accesibles.
- Pruebas en `learning/tests/`, incluidas `test_runtime.py`, `test_event_transactions.py` y `player.test.cjs`, y comprobaciones del controlador en `adaptations/tests/`.

No se prevé migración de base de datos ni nueva exportación de Godot: las respuestas pasan por el controlador común y la ayuda se presenta en HTML fuera del iframe.

## Plan de implementación

1. Incorporar el cálculo de errores y disponibilidad por unidad sobre eventos existentes, con pruebas de los cuatro formatos y del apoyo deshabilitado.
2. Aplicar la restricción en `request_hint`, conservando autorización, bloqueo e idempotencia; probar solicitudes anteriores al umbral y carreras entre respuestas y pistas.
3. Exponer el estado autorizado y su recuperación sin mutaciones; integrarlo en las respuestas de inicio/reanudación e intento.
4. Conectar el reproductor con ese estado y conservar los UUID al reintentar. Verificar recarga, varias pestañas y nuevas prácticas.
5. Integrar ocultación y aparición del botón, selector por elemento y presentación progresiva de pistas; mantener operativa la previsualización docente.
6. Aplicar la actualización común a respuestas HTML/Godot y comprobar que la alternancia no reinicia contadores ni permite saltarse el umbral.
7. Verificar navegación por teclado, anuncios, lectura opcional y preferencias de presentación; registrar los resultados y límites de las comprobaciones.
8. Actualizar la documentación de uso y revisión docente para explicar el umbral, la preparación de pistas que orienten sin resolver y el reinicio por ejecución.

## Criterios de aceptación

- [x] Con cero, uno o dos errores de una unidad, el botón está oculto y la API rechaza entregar su pista.
- [x] El tercer error persistido habilita el botón únicamente para esa unidad y cuando tiene el apoyo y pistas disponibles.
- [x] Tres errores repartidos entre unidades diferentes no se suman para desbloquear una de ellas.
- [x] Reenviar un UUID de respuesta no suma otro error.
- [x] Formularios inválidos y fallos de conexión no suman intentos fallidos.
- [x] La pista procede exactamente del contenido publicado revisado; solicitarla no llama a Gemini ni a otro proveedor.
- [x] Las pistas se consultan por orden y un fallo de red no consume ni omite la siguiente.
- [x] Recargar, cambiar de ejercicio y alternar HTML/Godot conservan el estado de la ejecución.
- [x] Otra actividad y una nueva práctica no heredan contadores ni pistas de una ejecución distinta.
- [x] La manipulación del navegador no desbloquea una pista antes del umbral en el servidor.
- [x] Un alumno no obtiene el estado ni las pistas de otro alumno, otra ejecución o una actividad sin autorización vigente.
- [x] Cierre, caducidad, revocación, reenvíos y solicitudes concurrentes respetan las reglas transaccionales existentes.
- [x] Las previsualizaciones docentes permiten revisar pistas sin registrar eventos estudiantiles.
- [x] El contenido público y los mensajes al iframe no incluyen soluciones ni pistas sin solicitar.
- [x] El botón funciona por teclado, su aparición no roba el foco y el estado puede percibirse sin depender del color.
- [x] Las comprobaciones de regresión de cuentas, actividades, adaptaciones y aprendizaje pasan; sus resultados se documentan sin atribuir validación pedagógica a pruebas automáticas.

## Registro de implementación

El usuario aprobó la implementación el 2026-12-12. Rama: `codex/spec-06-pistas-docentes-tras-tres-intentos`.

Paso 1 completado: `learning/hints.py` calcula el estado por unidad desde el manifiesto y los eventos, sin guardar contadores nuevos ni devolver textos privados. Las comprobaciones de permisos, vigencia y cierre corresponden al servicio autorizado que lo invoque.

Pasaron las 10 pruebas de `learning.tests.test_hints` en PostgreSQL local y `manage.py check`. Cubren umbral en los cuatro formatos, separación de elementos/actividades/estudiantes, UUID repetidos, aciertos, apoyo deshabilitado, ausencia de pistas, avance de índice, recarga, nueva práctica y entradas inválidas. La primera ejecución restringida se interrumpió al quedar detenida en la creación de la base temporal; la ejecución con acceso ampliado terminó correctamente y eliminó su base de pruebas.

Se completaron los pasos 2 a 8 el mismo día, tras la autorización de continuar hasta finalizar. El servidor comprueba umbral y orden bajo bloqueo, expone `GET /activities/<actividad>/runs/<ejecución>/hints/` y devuelve estado en inicio/reanudación, respuestas y pistas. El cliente recupera la ayuda al recargar o retomar foco, descarta respuestas antiguas y conserva UUID ante pérdida de respuesta. El botón estudiantil está oculto inicialmente y comparte el estado entre HTML y Godot. La previsualización docente mantiene acceso directo. Se añadió lectura opcional de las pistas con el volumen compartido y el control de detención existente.

Pasaron **36 pruebas enfocadas y 500 pruebas completas en PostgreSQL**, incluidas las carreras entre tercer error/pista, dos consultas y cierre/pista. Pasaron las comprobaciones JavaScript del estado e interfaz de pistas, reproductor, apoyos/voz, editor y los 23 casos del protocolo. Django, sincronización de migraciones y formato del diff se comprobaron sin errores. No hay migraciones nuevas.

Tras el ajuste final de lectura opcional se repitieron correctamente las 21 pruebas HTTP y de ejecución y las comprobaciones JavaScript de pistas, reproductor, apoyos/voz y editor. Se incluyeron respuestas de estado atrasadas, conservación del cierre y lectura explícita de pistas con volumen y detención.

En navegador se verificaron ocultación hasta el tercer error en elegir, tres pistas progresivas, agotamiento, recuperación tras recarga, cierre y nueva práctica. Se repitieron tres errores reales desde Godot mediante teclado y se comprobó que alternar a HTML conserva el desbloqueo. En clasificar, tres errores de oveja habilitaron su pista, mientras manzana con respuestas correctas siguió sin botón. El docente consultó una pista sin errores previos. La base registró exactamente 15 eventos y tres pistas en tres ejecuciones ficticias; la consulta docente no añadió eventos.

También se comprobaron fuente OpenDyslexic, paleta oscura, lectura silenciada a volumen cero y anchuras emuladas de 320/390 píxeles sin desbordamiento horizontal. Las comprobaciones JavaScript verifican lectura explícita al volumen vigente y detención. No se afirma una auditoría completa con lector de pantalla ni validación pedagógica del umbral.

Se retiraron exclusivamente las dos cuentas ficticias, cuatro actividades, fuente, archivos, ejecuciones e informe de la fixture, y se detuvo el servidor temporal del puerto 8001. No se llamó a proveedores ni se hicieron commits. La aprobación de esta SPEC no modifica las restricciones de uso real de Gemini en las funciones anteriores.

## Decisiones técnicas y alternativas descartadas

- Reutilizar el contenido docente y sus reglas de publicación evita una generación remota al solicitar ayuda.
- Derivar el contador de eventos evita mantener dos fuentes de resultados que puedan divergir.
- Aplicar el umbral por unidad mantiene la evaluación existente de los cuatro formatos y evita sumar errores de elementos distintos.
- Mantener hasta tres pistas progresivas conserva la capacidad de autoría existente; esta SPEC cambia su desbloqueo.
- Rechazar una ocultación solo visual: la API debe aplicar la misma regla.
- Conservar las ejecuciones abiertas al navegar evita que una recarga borre intentos o permita eludir la trazabilidad.
- Descartar chat e historial conversacional por la decisión expresa del usuario.

## Riesgos y validación pendiente

- Una pista escrita por un docente también puede revelar la solución: su revisión debe comprobar orientación, claridad y adecuación al ejercicio antes de publicar.
- Esperar tres errores puede frustrar a algunos alumnos: el umbral solicitado se probará con la contraparte pedagógica; esta SPEC no lo presenta como una regla universal de accesibilidad.
- Varias pestañas pueden mostrar un estado temporalmente antiguo: el servidor decide la disponibilidad y la interfaz la recupera al retomar la ejecución y tras cada respuesta.
- Los paquetes sin instrumentación no pueden aplicar este contador de forma fiable y quedan fuera de esta entrega.

## Lo que no se incorpora

Esta SPEC no incluye chat, historial de conversaciones, pistas generadas en tiempo real con IA, nuevas integraciones externas ni seguimiento adicional de visitantes.
