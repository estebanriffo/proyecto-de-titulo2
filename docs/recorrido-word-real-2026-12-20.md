# Recorrido completo con el Word real

Pruebas realizadas el 19 y 20 de diciembre de 2026. Material: `quema-de-secuencias-con-descripcion.docx`, conservado en `private/exports/`. Participantes ficticios y demostración local con adultos. No se modificó el archivo original, la configuración habitual de Gemini ni los datos de la plataforma habitual. Sin commit ni push.

## Resultado del recorrido

Se completó la carga del Word, su conversión real con Docker/LibreOffice, la extracción de imágenes, una adaptación real con Gemini, la edición, la previsualización HTML/Godot, la preparación de portada, la publicación en QA, la asignación mediante un curso, la resolución estudiantil, Mi progreso y la generación y revisión del informe con Gemini real.

La conversión a PDF funcionó; **la solicitud de adaptación del PDF completo agotó la espera**. El recorrido exitoso utilizó la alternativa de texto revisado, con un fragmento del anexo real. Esto no acredita una generación exitosa a partir del PDF completo ni una adaptación de todas sus secuencias.

| Comprobación | Evidencia observada |
| --- | --- |
| Original | 1.658.827 bytes; hash del archivo y de la copia privada coincidentes al finalizar. |
| Extracción de texto | 18.388 caracteres del Word. No se aplicó OCR. |
| Conversión | PDF privado listo, 15 páginas, 1.019.848 bytes; tableros y descripciones de las secuencias seleccionadas revisados. La paginación del Word convertido difiere de la del PDF que dio origen al material. |
| Imágenes | Nueve recursos extraídos; ninguno seleccionado para el alumno. Se utilizaron fichas dibujadas desde datos. |
| Adaptación | Dos ejercicios de elegir, contrato visual v2 y plantilla controlada 1.1.13. |
| Revisión | Consignas y pistas acortadas; objetivo educativo resumido; fichas de la segunda secuencia cambiadas de cuadrados a círculos para conservar la forma observada. |
| Portada | PNG real aceptado, recodificado y mostrado a 604 × 800 píxeles. |
| Publicación | Copia activa únicamente en QA, revisión 4; un curso destinatario y ninguna asignación individual adicional. |
| Alumno | Actividad visible por pertenencia al curso; resolución de una parte en HTML y otra dentro de Godot con teclado. |
| Pistas | Ocultas inicialmente; disponibles después de tres errores en el mismo ejercicio; una solicitud registrada. Ocultas otra vez al pasar al segundo ejercicio. |
| Mi progreso | Una práctica finalizada, cero en curso y dos de dos partes resueltas. |
| Informe | Métricas visibles antes de generar la narrativa; Gemini produjo una interpretación pendiente de revisión. Se comprobó su revisión únicamente en QA. |

## Contraste con el material

Se seleccionaron dos patrones simples del anexo, cuyo material de origen está dirigido a cursos superiores. La adecuación definitiva a niños de 6 a 8 años requiere revisión educativa:

| Secuencia del anexo | Figuras observadas | Distribución conservada | Continuación comprobada para la regla elegida |
| --- | --- | --- | --- |
| 2: fila 1, columna 2 | 1, 2 y 3 fichas | Una fila horizontal; aumenta una ficha. | 4 fichas. |
| 14: fila 4, columna 2 | 2, 4 y 6 fichas | Dos filas y una, dos y tres columnas; aumenta una columna de dos fichas. | 8 fichas. |

No se dibujó la figura futura en las preguntas. Las pistas revisadas orientan a contar y comparar sin indicar la opción correcta. El ejemplo utiliza otras cantidades. El original y el texto enviado inicialmente a Gemini se conservan separados de la propuesta editada.

## Fallos encontrados y correcciones

**Estado y reintento de generación.** Al terminar una solicitud fallida, la preparación mantenía en memoria una relación anterior a la reserva y mostraba «Generar» sin el estado actualizado. `adaptations/wizard.py` vuelve a leer la preparación tras la llamada. La respuesta del mismo POST muestra «Error» y «Preparar reintento explícito». La regresión comprueba que reenviar el POST fallido conserva su resultado sin otra llamada, y que preparar un reintento crea otra clave sin llamar todavía al proveedor.

**Escala de las fichas HTML.** Cada dibujo ocupaba todo el ancho disponible: una sola ficha quedaba mucho más grande que las fichas de etapas posteriores. El dibujante y `visuals.css` ahora calculan el ancho desde las columnas y el tamaño de texto, manteniendo el tamaño de celda cuando hay espacio. El dibujo se reduce si el contenedor es más estrecho y conserva la ampliación. En la muestra de una fila, los lienzos midieron 48 × 48, 96 × 48 y 144 × 48 píxeles, con diámetros iguales. Se actualizaron las versiones de estos recursos en editor, preparación y reproductor. No se cambió el contenido inmutable de publicaciones ni se reconstruyó Godot.

## Solicitudes reales al proveedor

Modelo configurado: `gemini-3.5-flash`. Un intento del SDK por solicitud; no se sustituyeron errores por ejemplos simulados. Los tiempos incluyen la reserva y la materialización local.

| Solicitud | Entrada y perfil | Resultado | Duración |
| --- | --- | --- | --- |
| Adaptación 1 | PDF completo y texto, `low` | Espera agotada; borrador en error. | 76,505 s |
| Adaptación 2 | Fragmento textual del Word, `low` | Espera agotada; borrador en error. | 75,317 s |
| Adaptación 3 | Fragmento textual, `minimal` | `provider_unavailable`; no se obtuvo una propuesta. | 3,143 s |
| Adaptación 4 | Fragmento textual, `minimal`, reintento explícito | Borrador válido de dos ejercicios. 2.050 tokens de entrada y 2.067 de salida reportados. | 23,437 s |
| Informe | Métricas ficticias sin identidades, `minimal` | Narrativa válida pendiente de revisión. 636 tokens de entrada y 404 de salida reportados. | 6,907 s |

`minimal` se aplicó solo en la copia de pruebas; `.env` no cambió. El error de disponibilidad no conservó un código HTTP específico: no se le atribuye una causa remota concreta. El éxito posterior no garantiza disponibilidad ni demuestra que el perfil fuera la única causa de las esperas anteriores. No se almacenaron respuestas de error crudas, claves ni cabeceras del proveedor.

## Resultados y permisos

Se contrastaron seis eventos consecutivos del servidor: tres respuestas incorrectas, una pista y dos respuestas correctas. Las métricas finales fueron dos unidades esperadas y respondidas, dos resueltas, un acierto inicial de dos, dos intentos correctos, tres incorrectos y una pista. Mi progreso, resultados, evidencia del informe y proyección para Gemini coinciden. No se guardaron selecciones ni se afirmó una medición de tiempo activo.

La narrativa citó `r1`, conservó estas cifras e indicó la limitación de una única ejecución. No afirmó evolución longitudinal ni produjo diagnósticos. La proyección enviada no contenía correos ni los identificadores reales de ejecución, actividad o informe.

Se verificaron **24 respuestas HTTP** sobre estos datos: ocho accesos autorizados y dieciséis rechazos. El alumno no accede a materiales, originales, PDF, editor, cursos, informe ni gestión docente. Otro profesor recibe 404 para los recursos privados del propietario, también comprobado en navegador para el informe. Un alumno ficticio fuera del curso recibe 404 para contenido y portada. El contenido estudiantil no expone `correct_option_id`.

## Verificación final y límites

- Suite completa: **703 pruebas Django/PostgreSQL correctas**, en 346,182 segundos.
- Después del ajuste visual: **44 pruebas enfocadas correctas**, en 5,674 segundos, y siete archivos de pruebas JavaScript correctos: figuras, preparación, puente visual, apoyos, voz, generación y editor.
- Django, dependencias, migraciones sin cambios y `git diff --check`: correctos.
- Navegador: figuras y respuestas en HTML y Godot; ejemplo, pista, ampliación y cierre con Escape. Pantalla emulada de 320 × 800, con texto al 100 % y al 300 %: ancho de documento y área útil de 305 píxeles, sin desbordamiento horizontal; las seis fichas del segundo ejercicio permanecen presentes. Se restauraron tamaño y ventana al terminar.

No se repitió Lighthouse ni una escucha de Narrador en este recorrido. No se envió correo real: el entorno utilizó un backend de correo local. No se acredita validación pedagógica PIE, pruebas con menores, teléfonos físicos, conformidad integral WCAG ni estabilidad permanente de Gemini. La aprobación y revisión realizadas pertenecen exclusivamente a la fixture técnica ficticia.

La evidencia resumida, sin cuentas ni secretos, está en `docs/evidencia-recorrido-word-real-resumen.json`. El cierre y la retirada de la base, archivos y servidor temporales se registran allí.

Se retiraron la base aislada, sus cinco cuentas ficticias y 36 archivos temporales; la base de las suites también quedó ausente. El puerto del servidor QA se comprobó cerrado y el hash del Word original siguió coincidiendo. No hubo archivos de correo local generados. Se conservaron los instrumentos privados y la evidencia fuera del almacenamiento temporal. Al cierre, Docker estaba detenido: no se pudo repetir el inventario de contenedores y no se afirma ese control como verificado. No se reinició Docker solo para esa consulta.
