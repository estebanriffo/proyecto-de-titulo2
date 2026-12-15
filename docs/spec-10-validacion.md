# SPEC 10 — Validación de creación de actividades

Fecha: 14 de diciembre de 2026. Rama: `codex/spec-10-estabilizacion-creacion-actividades`, desde `ea48d87`. Alcance P0 implementado; duplicar/eliminar ejercicios (P1) se posterga según la prioridad aprobada. No se hizo commit, push ni merge.

## Resultado y uso

En **Adaptar actividades → Preparar material → Actividad**, el docente puede consultar qué hará el alumno en los cuatro formatos, sus límites y ejemplos por asignatura. Las demostraciones se abren aparte y no generan solicitudes. **Generación** resume objetivo, nivel, formato, apoyos, recursos y modalidad textual/PDF con nombres comprensibles. Seleccionar imágenes para mostrarlas no significa que Gemini haya visto sus píxeles.

El prompt `adaptation-v6` pide aplicación y comprensión, variedad justificada, contexto visible para el alumno y pistas que orienten sin responder. Una salida tipada de abstención se transforma en error local; nunca en contenido publicable ni en cambio automático de formato. Los diagnósticos acotados señalan ejercicio/campo y orientan la corrección sin mostrar la respuesta cruda.

El editor conserva textos, soluciones, pistas, cantidades, formas, colores, distribución, etapas y descripciones accesibles, con guardado explícito y vista previa. La generación muestra estado ocupado y evita el segundo envío desde la misma página; la idempotencia y los permisos siguen siendo del servidor. Se avisa de cambios pendientes, sujeto al soporte del navegador.

El nuevo borrador del Word queda **sin publicar**, pendiente de revisión del usuario:

- Fuente original: `b3ce176c-7338-49ee-a0b9-15e207549926`.
- Solicitud real: `bc579b47-e4e1-4a66-9f75-4c630a07c8b9`.
- Borrador: `7699ca50-9303-4579-9657-74d9b1c0f109`.
- [Abrir editor local](http://127.0.0.1:8000/activities/adaptations/drafts/7699ca50-9303-4579-9657-74d9b1c0f109/edit/), con la cuenta docente propietaria.

Se conservan la fuente y su SHA-256, el borrador textual anterior `db8a739a-2496-4f31-8bd6-6fcea2b4f846` y la referencia manual visual `f684546c-d611-4608-9cc0-4d83a190c3c7`. Esta última no se utilizó como prueba de generación real.

## Integración y compatibilidad

No hay tablas, migraciones ni dependencias nuevas. Se conservan las cuatro variantes del contrato, validación local estricta, revisión optimista, rúbrica invalidable, publicación inmutable, cuotas compartidas y ausencia de reintentos automáticos del proveedor. Las respuestas fallidas no se reparan silenciosamente.

La copia del esquema remoto expresa los tags constantes como `enum` de un valor y las uniones discriminadas disjuntas como `anyOf`, retirando la anotación de Pydantic. El esquema de generación exige geometría explícita en `tokens`; el contrato canónico permanece intacto. Esto sigue el subconjunto de salida estructurada documentado por [Gemini](https://ai.google.dev/gemini-api/docs/structured-output) y se comprobó con llamadas reales. No garantiza calidad semántica.

En propuestas nuevas, si los elementos de ordenar o los destinos de relacionar ya aparecen en el orden exacto de la solución, se rota su presentación. No cambian identificadores, soluciones ni publicaciones históricas.

El timeout predeterminado y local pasa de 45 a 75 segundos por los fallos observados. Sigue siendo inferior a la reserva de adaptación de 90 segundos; se mantiene un solo intento del SDK. Un timeout puede haber consumido cuota y solo habilita un reintento explícito. No se modificó modelo, proveedor, plan ni facturación.

### Corrección reproducida en Godot

En el recorrido real, las opciones no seleccionadas tenían texto oscuro sobre fondo azul. Se fijaron los colores normal/hover/pulsado/foco de los `CheckBox` a blanco y se añadió una aserción al ensayo del motor.

Se construyó y registró **1.1.4** con Godot oficial instalado, señales/visuales y los cuatro ZIP importados correctamente. El registro conserva `default_version=1.0.2`, las versiones 1.0.2/1.1.3 y sus hashes. Las nuevas generaciones usan 1.1.4; las publicaciones previas mantienen sus archivos. El guardado explícito de un borrador visual, o textual del nuevo prompt, adopta la revisión corregida. Las exportaciones privadas se reconstruyen conforme al [README de Godot](../godot/adaptive-activities/README.md).

## Llamadas reales y revisión semántica

Se utilizó `gemini-3.5-flash` con adultos ficticios y material educativo autorizado, sin identidades estudiantiles enviadas al modelo. Las cifras de tokens son las reportadas y persistidas, no una estimación de coste. Las pruebas `RealAdapterTests` usan mocks y se mantienen separadas de esta evidencia.

| Material / modalidad | Solicitud real satisfactoria | Entrada/salida | Revisión y resultado |
| --- | --- | --- | --- |
| Patrón ficticio 2–4–6, texto con descripción geométrica, elegir visual | `47f19a73-8c06-4436-bdfc-926ee32b43f4` | 1367 / 1861 | Dos ejercicios. Dos columnas constantes, filas 1/2/3, siguiente total 8. Se aclaró una consigna en el editor; se conservaron ejemplo distinto, soluciones y geometría. |
| Lenguaje ficticio, ordenar textual | `76937ee8-050e-4a5c-8898-c6feea6b9f59` | 964 / 544 | Dos ejercicios coherentes con el relato, pero la salida inicial venía ordenada y revelaba pasos completos en pista/feedback. Antes de publicar se desordenó la presentación, se incorporó el relato visible, se retiraron esas pistas y se reescribió el feedback incorrecto. Se reforzó el prompt a partir del hallazgo. |
| Ciencias ficticias, clasificar textual | `a3d4422d-93e6-4756-8882-bc5162979e9d` | 1143 / 632 | Dos criterios separados, ocho unidades, soluciones correctas y feedback sin resolver elementos futuros. Se sustituyó un ejemplo ambiguo de aves por otro inequívoco de materiales, mediante revisión docente. |
| Cronología ficticia, relacionar textual | `5f8cf482-9288-491e-80ae-dc5dd67ecafd` | 1161 / 997 | Dos ejercicios, seis parejas. El pasaje está visible dentro de cada consigna. Se conservaron fechas/hechos ficticios y se verificó correspondencia uno a uno, destinos desordenados y pistas sin parejas resueltas. |
| Word Quema, fragmento revisado Secuencia 14, elegir visual | `bc579b47-e4e1-4a66-9f75-4c630a07c8b9` | 1785 / 941 | Un ejercicio: dos **filas** constantes, columnas 1/2/3 y cantidades 2/4/6. Cuarta figura 8, alternativas 6/8/10/12. Ejemplo distinto de tres filas. Sin corrección de solución ni geometría; se conservó un borrador del usuario y se publicó exclusivamente otra copia temporal para la prueba. |

La orientación del Word (dos filas) difiere de la fixture ficticia (dos columnas). No se las hizo pasar por el mismo dibujo. Solo se adaptó el fragmento revisado; **no se acredita adaptación satisfactoria del PDF completo de 15 páginas**. Se seleccionó texto explícitamente, sin cambiar automáticamente la modalidad de una solicitud existente.

La revisión anterior es técnica y de coherencia básica. No equivale a validación pedagógica del equipo PIE, ni demuestra que futuras propuestas siempre omitan respuestas en las pistas. La publicación sigue requiriendo revisión humana.

### Fallos y límites observados

En esta validación se iniciaron 17 solicitudes reales: siete respuestas estructuralmente válidas, cuatro rechazos de estructura, cuatro timeouts de 45 segundos, un timeout de 75 segundos y una abstención por falta de material. Los estados y el posible consumo incierto se conservaron; no se eludieron cuotas.

| Caso | Resultado conservado | Acción |
| --- | --- | --- |
| Dos primeras generaciones visuales ficticias | Dos `invalid_structure`: tags/variantes visuales incompatibles | Proyección remota de enums/uniones; se mantuvo el rechazo local estricto. |
| Quema PDF completo, dos intentos explícitos | Dos `unknown/timeout` (45,76 y 47,57 s) | Fuente y PDF conservados. No se publicó contenido ni se atribuyó el fallo a falta de material. |
| Quema texto completo y primer fragmento | Dos `unknown/timeout` (45,17 y 45,91 s) | Se acotó el fragmento mediante preparación docente, sin truncado automático. |
| Quema fragmento con timeout 75 | `invalid_structure` por posiciones/capacidad; otro `unknown/timeout` (76,28 s) | Geometría requerida explícitamente y coordenadas desde cero. |
| Quema fragmento reducido a una pregunta | `invalid_structure` por colores no hexadecimales y posiciones incompatibles con `grid` | Ejemplo JSON mínimo y color hexadecimal en el prompt. Nueva solicitud explícita posterior válida en 32,83 s. |
| Material ficticio ilegible/sin datos | `insufficient_content`, solicitud `3054b6ce-7ab2-4faf-82e9-469bcfe0cba7` | El modelo produjo la abstención tipada real. Ninguna actividad publicada. |

Las primeras propuestas de Ciencias e Historia también fueron válidas estructuralmente; se hicieron nuevas solicitudes explícitas tras mejorar contexto/feedback, sin sustituir las anteriores.

`uncertain_visual` e `incompatible_format` se comprobaron con el cliente sustituido; no se obtuvieron esas dos abstenciones en una llamada real. El rechazo por falta de material sí se verificó realmente. Los errores no persisten tokens si no se materializa una propuesta, por lo que no se inventan esas cifras.

## Recorrido completo y eventos

Las aprobaciones de las copias temporales fueron controles técnicos del ensayo, no aprobación institucional. Solo se asignaron a una cuenta ficticia adulta. El trabajador de análisis no hizo llamadas externas durante estas prácticas; se preservó el encolado de los informes y sus métricas.

| Prueba | Evidencia observada |
| --- | --- |
| Navegador: generación ya realizada → editor → vista previa → portada/destinatario → seis controles → publicación | Se corrigió una consigna. Se probó cantidad 65 (rechazo nativo) y capacidad insuficiente (rechazo servidor), conservando el formulario. Se corrigió el valor, se guardó y se vieron 2/4/6 fichas en la vista previa y la copia publicada. |
| Alumno HTML y Godot por teclado | Ejecución `074ebbb0-4f73-48cd-aeb0-6a3d236273d6`: tres errores, una pista, dos aciertos; exactamente seis eventos. 2/2 unidades resueltas, primer intento correcto 1/2. La pista se habilitó después del tercer error de la misma unidad. |
| Nueva exportación 1.1.4 | Opciones legibles y foco visible en Canvas. Se seleccionó 8 con Espacio y Tab/Return; el servidor respondió correctamente. Esta práctica parcial tuvo tres envíos intencionados de respuesta y tres eventos, no un cierre completo. |
| Cinco copias desde propuestas reales, HTTP con sesión y CSRF activos | Elegir ficticio 2 eventos; ordenar 2; clasificar 8; relacionar 6; Quema 1. Todas completadas. Cada respuesta se reenvió con el mismo UUID: `created=False` en el replay, mismo resultado y un solo evento por unidad. La proyección pública coincidió con el contenido revisado sin soluciones/pistas privadas. |
| Word real por teclado HTML | Copia temporal `71bacd66-d298-4323-9f1d-4076f462328d`, ejecución `1e316c9e-2179-45e4-af79-ca53d202ae28`: respuesta 8, un evento y cierre completado, 1/1 resuelta. Las figuras mostraban dos filas y columnas crecientes. |

Las pruebas HTTP usan soluciones privadas únicamente desde el proceso de QA del servidor; no se entregaron al cliente estudiantil. Las cinco copias HTTP reproducen las propuestas revisadas; el patrón/Quema usan copias explícitas para conservar sus borradores o publicaciones originales. No se afirma que cada asignatura se resolviera manualmente en Canvas.

## Geometría, accesibilidad y regresión

Las fixtures versionadas declaran seis construcciones: fila 1/2/3; dos columnas 2/4/6; Y 4/7/10 con posiciones explícitas; cruz hueca 4/8/12; cuadrados llenos 1/4/9; rectángulos 2/6/12. Los siguientes valores 4/8/13/16/16/20 se evalúan según esa construcción declarada, no por extrapolación libre. Son referencias manuales de contrato y evaluación, **no seis nuevas adaptaciones reales del Word**. La Y es una referencia ficticia; tampoco se atribuye el cuadrado lleno al dibujo hueco de otra secuencia del documento.

Se revisaron guía/selector y editor a 320/390 píxeles emulados, con texto normal y hasta 300 %, y alto contraste. No se observó desbordamiento horizontal de la página; los campos y enlaces conservaban foco/etiquetas y podían recorrerse. Las zonas de lectura se reordenan verticalmente y los textarea conservan desplazamiento propio. Se verificó el resumen legible y se restauraron preferencias/viewport del navegador al finalizar.

Canvas se comprobó separadamente mediante figuras, contraste y teclado. El árbol de accesibilidad sigue exponiendo una imagen, y la alternativa HTML permanece inicial. No se acredita WCAG integral, lectores de pantalla, dispositivos físicos ni usabilidad con menores.

| Verificación final | Resultado |
| --- | --- |
| `manage.py test --noinput`, PostgreSQL | **590 correctas**, 256,333 s. Baseline: 583. Incluye nuevas abstenciones, esquema, geometrías, orden de presentación, guía y conservación ante error, además de regresiones existentes de permisos, concurrencia, edición, publicación y resultados. |
| `node --test adaptations/tests/*.test.cjs accounts/tests/*.test.cjs learning/tests/*.test.cjs` | **13 archivos correctos**, incluidos cambios pendientes/primer envío/doble envío/restauración del asistente. |
| Protocolo JavaScript documentado en README | **23 comprobaciones correctas**. |
| Build Godot 1.1.4 | Señales, pruebas visuales del motor y cuatro paquetes importados correctamente. |
| Django / migraciones / dependencias / diff | Sin problemas, sin migraciones nuevas, `pip check` correcto y `git diff --check` sin errores. |

## Limpieza y pendientes

Se retiraron exclusivamente dos cuentas ficticias, sus cinco fuentes, borradores, preparaciones, ejecuciones, informes y ocho publicaciones temporales con portadas/paquetes privados. La copia temporal de Quema se retiró por identificador y procedencia comprobados. Se conservó el borrador real indicado y sus solicitudes previas, sin tocar el material previo del usuario. La evidencia técnica detallada y respuestas crudas usadas en la depuración permanecen en `private/`, ignorado por Git; no se incorporaron originales, secretos, correos de prueba ni claves al repositorio.

**P1 pospuesto:** no se añadieron botones para duplicar/eliminar ejercicios. Los fallos reales de esquema/latencia y la corrección del recorrido completo consumieron el margen de este incremento; se entrega el editor estable con las correcciones P0, conforme a la condición aprobada. Continúan pendientes la revisión pedagógica institucional y la validación de accesibilidad ampliada. La interpretación de PDF completo requiere más validación y no se presenta como resuelta por el éxito del fragmento textual.
