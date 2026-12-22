# Pruebas de lectura audible

Fecha: 18 de diciembre de 2026. Pruebas solicitadas por el usuario, con su colaboración para escuchar el sonido. Sin commit ni push.

## Resultado de escucha

La herramienta de esta sesión rechazó la captura de audio porque el modelo no admite entrada de audio. Por tanto, las confirmaciones auditivas siguientes proceden del usuario en el mismo PC, no de una grabación analizada por el asistente:

| Prueba | Resultado confirmado |
| --- | --- |
| «Observa los elementos y sigue la instrucción», mediante el botón de consigna | La primera pulsación automatizada no produjo audio audible para el usuario. Al pulsar él mismo los botones de instrucciones, confirmó que se escuchaba claramente. No se atribuyó aquel silencio automatizado a un defecto demostrado de la aplicación. |
| «Lee la consigna y responde a tu ritmo», mediante el lector de la bocina | El usuario confirmó que la frase se escuchó claramente después de la reproducción iniciada durante la prueba. |

Esto acredita la escucha de estas frases cortas en este equipo y navegador. No acredita todos los textos, voces, dispositivos o usuarios, ni una evaluación de accesibilidad integral.

## Errores corregidos

1. **Eventos tardíos de la consigna anterior.** Los manejadores de finalización y error de una lectura cancelada podían sobrescribir el aviso de la siguiente o anunciar un fallo después de detener. Se añadió un identificador de reproducción y un estado activo para ignorar esos eventos. La nueva regresión falló con el código anterior y pasó con la corrección. La detención compartida también informa «Lectura detenida» en el estado de la actividad.
2. **Cola pendiente al cambiar de lector.** La lectura de consignas/pistas cancelaba la síntesis, pero no invalidaba los fragmentos pendientes del selector general. Ahora emite la detención compartida antes de iniciar la lectura de la actividad. Las regresiones verifican que consigna y pistas emiten esa detención; el selector comprueba que los eventos antiguos no reanudan su cola.
3. **Aviso del selector desactualizado.** En la plataforma real se observó que, al pasar de la bocina a la consigna, desaparecía el estado ocupado pero permanecía el aviso «Leyendo». Ahora una detención compartida actualiza el aviso si había una lectura activa. La regresión del navegador falló antes del cambio y pasó después. En la actividad real se comprobó después «Lectura detenida» en el selector y «Leyendo la consigna» en el apoyo.

Se actualizaron las versiones de los recursos del selector, voz y controlador de previsualización para evitar copias anteriores en caché. No se cambió la selección de voz ni se añadió un servicio externo de audio.

## Comprobaciones funcionales

- Selección de texto mediante lista nativa y teclado; cierre con Escape y foco devuelto a la bocina.
- Volumen de lectura en cero: ambos lectores mostraron el aviso correspondiente y no iniciaron lectura según sus regresiones. El control de la plataforma se restauró a su valor original del 80 %; no se modificó el volumen ni el silencio del sistema.
- Cambio de la lectura general a la consigna, detención de la actividad y «Detener todas las lecturas» desde Configuración, con sus avisos correctos.
- Exclusión de contraseñas, valores de campos, correos de cuenta, contenido oculto y bloques excluidos del selector; textos largos divididos; voz no disponible, fallo, interrupción, cancelación, navegación y contenido eliminado, mediante el fixture de navegador con síntesis simulada.

El fixture simulado comprueba comportamiento y estados; no genera sonido y no sustituye las dos confirmaciones de escucha del usuario.

## Lector de pantalla de Windows

Se inició el Narrador instalado y se cerró su aviso inicial. La herramienta no logró activar la ventana de Edge para dirigir el recorrido por controles, tampoco después de recuperar el vínculo de la ventana. No se completó una secuencia de anuncios verificable. Se cerró Narrador con su atajo de salida y se comprobó que no quedaban sus ventanas.

Ese intento no cerró la revisión con lector de pantalla. El [seguimiento posterior con Narrador](pruebas-narrador-2026-12-18.md) completó ocho casos representativos con confirmación de escucha del usuario. La revisión integral de todas las pantallas y del interior del Canvas continúa pendiente. La voz de instrucciones de la app y el lector de pantalla son pruebas distintas.

## Regresiones y cierre

Pasaron **24 pruebas Django** de accesibilidad, sesión y actividades, **18 archivos de pruebas JavaScript**, **32 comprobaciones del selector en Edge** y las **23 comprobaciones del protocolo**. Django y `git diff --check` no detectaron errores. No se modificaron modelos ni migraciones ni se repitió la suite completa de backend.

Se utilizó `qa_speech18_20261218`, con tres cuentas ficticias, actividades preparadas con voz opcional, Gemini deshabilitado y correo local. Al terminar permanecían únicamente los dos eventos de respuesta de la preparación inicial y cero pistas; las pruebas de lectura no añadieron respuestas ni pistas.

Se cerraron las dos pestañas de QA y Narrador, se detuvieron los servidores de los puertos 8001 y 8002, y se retiraron la base y los archivos temporales tras comprobar los hashes de los originales. La base automática fue retirada por Django. La evidencia de preparación y limpieza se conserva en `private/qa-speech18-20261218-evidence.json`, sin cookies de sesión. No se modificaron las cuentas habituales, `.env` ni las credenciales.
