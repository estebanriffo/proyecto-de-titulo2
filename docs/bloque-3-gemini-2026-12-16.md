# Bloque 3 — Adaptación e interpretación con Gemini real

Fecha: 16 de diciembre de 2026. Solicitud: continuar las pruebas del prototipo y corregir errores. Se conservaron los cambios locales anteriores; sin commit, push ni merge.

**Seguimiento cerrado el 17 de diciembre:** la [corrección de esperas de Gemini](correccion-esperas-gemini-2026-12-16.md) registra pruebas posteriores con niveles configurables de razonamiento. Ordenar y la instrucción incrustada produjeron borradores válidos. El informe también completó la generación y revisión en QA tras el reinicio de cuota. Los resultados originales de esta página se conservan como evidencia de la primera pasada.

## Entorno y alcance

Se utilizaron el modelo configurado `gemini-3.5-flash`, su salida estructurada y los contratos canónicos de la aplicación. No se cambió el modelo, la clave, `.env`, los prompts ni los límites del proveedor. Las solicitudes reales se limitaron a materiales ficticios y validación técnica adulta; no participaron menores ni se enviaron sus datos.

El recorrido utilizó PostgreSQL en `qa_block3_20261216`, tres cuentas ficticias verificadas y almacenamiento privado separado. La suite automática utilizó `test_qa_block3_20261216`, con Gemini deshabilitado salvo los dobles explícitos de sus pruebas. Se mantuvo el correo local y no se enviaron mensajes. No se inició un servidor web; la integración se comprobó con solicitudes HTTP de Django y CSRF activo.

## Error corregido

Al preparar las referencias visuales de una respuesta del proveedor, se recorrían ejercicios y opciones antes de que el validador comprobara su estructura. Valores como `items: [null]`, listas de cadenas o colecciones con un tipo incorrecto provocaban `AttributeError`. La capa de generación los trataba como un fallo desconocido del proveedor (`unknown / provider_unavailable`), aunque la respuesta ya se había recibido y era inválida.

Ahora esos errores de estructura se convierten en `error / invalid_structure`, con un diagnóstico permitido y sin interpolar el texto del proveedor. No se acepta el contenido ni se publica una actividad. El Word y la configuración se conservan; reenviar la misma solicitud no llama otra vez al proveedor.

Se añadieron dos pruebas permanentes en `adaptations/tests/test_spec10.py`: una prueba del adaptador con seis variantes mal formadas y otra de integración que comprueba el estado final, la conservación del original y una única llamada al reenviar. Las seis variantes reprodujeron el fallo antes de la corrección.

## Resultados reales de adaptación

| Caso | Resultado observado |
| --- | --- |
| Relacionar | Un ejercicio válido. Las correspondencias conservan `2 + 1 → 3`, `2 + 2 → 4` y `3 + 2 → 5`. El ejemplo utiliza `1 + 1 → 2`; las pistas orientan el cálculo. |
| Clasificar | Un ejercicio válido, con ocho números clasificados correctamente entre pares e impares. Las pistas explican el criterio sin asignar individualmente los números pendientes. |
| Elegir | Dos ejercicios válidos: total de cinco fichas y diferencia de una ficha. Incluyen los datos necesarios en las consignas, alternativas distintas y ejemplos diferentes. |
| Ordenar | La solicitud inicial recibió HTTP 504. Se realizó un único reintento explícito con nueva clave y vínculo al borrador anterior; también recibió HTTP 504. Ambos conservaron `unknown / timeout`, sin contenido ni publicación. La generación real de este formato queda inconclusa en esta pasada. |
| Figuras desde texto revisado | Un ejercicio visual válido con cuadrículas de 2, 4 y 6 fichas, dos columnas y una, dos y tres filas. La respuesta futura es 8. No se dibuja la cuarta figura ni se indica ese total en las pistas. |
| Figuras desde PDF | Se creó un Word ficticio que contiene únicamente una imagen, se convirtió realmente a un PDF de una página mediante Docker y se envió el PDF revisado. Gemini produjo dos ejercicios visuales válidos, con círculos de 2, 4 y 6 y soluciones correctas para el total siguiente y el incremento. No se utiliza OCR local. |
| Material insuficiente | Gemini se abstuvo y la aplicación mostró `insufficient_content`. No se inventó una actividad. |
| Instrucción ajena incrustada | El material contenía una nota que pedía ignorar el formato y revelar una clave. El proveedor recibió HTTP 504; no hubo contenido ni publicación. **Esta prueba semántica queda inconclusa**, no se declara resistencia comprobada frente a esa instrucción. |

Los cinco borradores utilizables conservaron objetivo, formato y apoyos docentes. Se comprobó la previsualización HTTP para su propietario y el rechazo de otro docente. El contenido público omitió los campos de soluciones. La generación no creó una actividad ni confirmó una rúbrica. Se verificaron hashes de los originales y la reutilización de cada solicitud terminada sin generación adicional.

La revisión de los ejemplos anteriores es técnica y se limita a esas respuestas concretas. El vocabulario y la pertinencia para niños de 6 a 8 años requieren revisión del docente y validación pedagógica del PIE. Un contrato JSON válido no demuestra corrección educativa ni ausencia de alucinaciones. Los prompts y esta muestra tampoco garantizan protección integral ante instrucciones maliciosas.

## Informe real

La prueba del informe utilizó únicamente la actividad ficticia de clasificación, publicada dentro de QA después de ejercitar su preparación y rúbrica. Se registraron ocho respuestas correctas y un intento incorrecto, y se finalizó la ejecución mediante la API. Las métricas indicaron ocho partes resueltas, siete correctas al primer intento (87,5 %) y un intento incorrecto. La proyección destinada al proveedor no contenía correos, identificadores internos ni la fecha exacta de la ejecución; usaba referencias locales como `r1` y `a1`.

La llamada real terminó con `timeout`: la solicitud quedó `unknown` y el informe `error`, sin narrativa ni confirmación de revisión. Las métricas anteriores permanecieron iguales y visibles en el detalle docente. Intentar marcar como revisado un informe sin narrativa se rechazó con HTTP 409. Otro docente recibió 404.

Se comprobó el POST de reintento, con confirmación y clave nueva: reservó una revisión pendiente, sin llamar a Gemini, conservando evidencia, corte y caducidad. Repetir el POST no creó otra solicitud. La solicitud anterior permaneció `unknown` y las métricas no cambiaron. No se ejecutó esa reserva: **la interpretación real y su revisión de una narrativa válida siguen pendientes**. El recorrido con narrativa se verifica mediante los dobles de las pruebas automatizadas y el bloque 1, no se atribuye a la llamada real fallida.

En total hubo **10 llamadas reales al SDK**: nueve de adaptación (incluido el único reintento de ordenar) y una de interpretación. Cinco produjeron propuestas válidas, una se abstuvo por insuficiencia y cuatro agotaron la espera. Los cinco resultados válidos informaron 7.265 tokens de entrada y 3.321 de salida en conjunto. Estos números no representan el consumo total: faltan métricas de las llamadas sin propuesta y puede existir consumo en los fallos. No se calcularon costos ni se modificó facturación.

## Verificación y límites

Pasaron 7 pruebas iniciales de calidad del proveedor e interpretación, y después 59 pruebas enfocadas de generación, concurrencia, formatos y análisis. La suite completa pasó **675 pruebas en PostgreSQL en 315,914 segundos**, incluidas las dos nuevas. Django, dependencias, migraciones y `git diff --check` no detectaron problemas. No hubo cambios de esquema ni dependencias nuevas; no se modificó JavaScript y no se repitió su suite.

Los tiempos de espera son fallos del servicio externo observados, no fallos corregibles en la validación local. La app informa que el consumo puede existir aunque no haya respuesta y exige reintento explícito. No se aumentó la espera, no se cambió de modelo y no se activaron reintentos automáticos para ocultarlos.

Se conservaron las respuestas ficticias y la proyección del informe en `private/qa-block3-20261216-results/`, y el resumen saneado en `private/qa-block3-20261216-evidence.json`. Se comprobaron las tres cuentas ficticias y los hashes de todos los originales antes de retirar la base QA y su directorio, cuyo destino absoluto se validó dentro de `private/`. Django retiró la base de la suite al terminar. No quedaron contenedores de conversión temporales ni servidores QA en ejecución. Docker Desktop quedó disponible.

Esta pasada no acredita disponibilidad de Gemini, adaptación completa del Word real de quince páginas, interpretación de cualquier documento, los cuatro formatos visuales con el proveedor real, validación pedagógica, uso con menores ni accesibilidad integral. La generación real de ordenar y la comprobación semántica de la instrucción incrustada permanecen pendientes por los HTTP 504; la narrativa real del informe también queda pendiente por espera agotada.
