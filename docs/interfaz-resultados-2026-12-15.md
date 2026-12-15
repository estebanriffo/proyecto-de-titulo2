# Interfaz de resultados e informes docentes

Fecha: 15 de diciembre de 2026. Solicitud del usuario: corregir la interfaz de Resultados e informes que revisa el profesor.

## Cambio realizado

Se reorganizaron Resultados de estudiantes, Historial del estudiante e Informe pedagógico. Se conserva la tipografía y la identidad azul/verde de la plataforma, con secciones de lectura, filas de prácticas y estados escritos. No se agregaron gráficas de rendimiento, calificaciones ni métricas nuevas.

- El listado muestra estudiante, actividad, fecha, estado, unidades resueltas y pistas. **Ver intentos y apoyos** despliega las métricas existentes. Las prácticas abiertas explican que el alumno aún no ha finalizado.
- El historial distingue cada práctica y mantiene su numeración entre páginas. Los valores se agrupan por significado: unidades respondidas, aciertos al primer intento, unidades resueltas, intentos correctos/incorrectos y pistas. Sin respuestas se indica ese estado; no se presenta «0 de 0» como resultado.
- Los informes muestran estudiante, actividad y estado. Los accesos internos llevan a métricas, interpretación, evidencias y revisión docente. Se mantienen los enlaces de cada afirmación a sus evidencias.
- La interpretación de IA y sus limitaciones se leen aparte de los datos registrados. Los identificadores de variantes y metadatos técnicos quedan en detalles desplegables, sin retirar su trazabilidad.
- Los estados pendiente, error, sin datos y revisado tienen explicaciones y acciones correspondientes. **Actualizar estado** solo consulta; los reintentos siguen siendo explícitos y advierten el posible consumo.
- La ayuda explica los denominadores y que la plataforma no conserva la opción exacta elegida, texto de respuestas ni tiempo activo. El resumen de cada práctica compara resueltas/total; el desglose conserva resueltas/respondidas y primer acierto/respondidas.

No se cambiaron permisos, contratos de datos, retención, revisión optimista, CSRF ni estados de negocio. No se generaron análisis reales ni se modificaron resultados del usuario. El renderizado reúne los eventos ordenados de cada página en una consulta y reutiliza el cálculo canónico de métricas, evitando una consulta por práctica.

## Validación

- **599 pruebas Django correctas**, PostgreSQL, 183,448 segundos. Se añadieron tres regresiones: equivalencia de métricas con carga por lotes de dos consultas, estado sin respuestas y estructura/enlaces del informe sin aprobarlo al consultar.
- **26 pruebas enfocadas correctas** después del último ajuste de textos/espaciado, 12,588 segundos, para comprobar las plantillas finales.
- Se conservan las pruebas existentes de aislamiento docente/estudiante, revocación, caducidad, revisión, conflictos, reintento y paginación. No se requieren migraciones ni dependencias nuevas.

En navegador se usó un docente y un estudiante ficticios temporales, una actividad de prueba y cinco prácticas. Se comprobó el listado, desglose, historial e informes pendiente, con error, sin resultados suficientes y pendiente de revisión. La confirmación real del formulario ficticio cambió el informe a Revisado. Las métricas observadas del caso con apoyos fueron dos unidades respondidas/resueltas, dos aciertos, tres errores, una pista y un acierto al primer intento.

La narrativa de esas fixtures se generó con `SimulatedLearningProvider`, explícitamente identificada como simulada. El error utilizó un doble del proveedor. No hubo llamadas a Gemini, envíos de correo ni aprobación pedagógica institucional.

Se revisaron escritorio a 1280 píxeles y anchuras emuladas de 320/390, con navegación por teclado, texto al 300 % y alto contraste. Se corrigieron el ancho de las filas y el exceso de padding con texto grande. No se observó desbordamiento horizontal de la página. Se restauraron las preferencias y el viewport, y se cerró la pestaña temporal.

Se retiraron las dos cuentas de QA, fuente, borrador/copia publicada, cinco prácticas, cuatro informes, portada y paquete privados. Las cuentas de prueba que usa el usuario y sus publicaciones permanecen. El proceso de análisis real no se inició como parte de este cambio.

## Límites

La revisión visual no acredita WCAG integral ni pruebas con lectores de pantalla, dispositivos físicos o menores. El almacenamiento de respuestas exactas sigue fuera del contrato actual; esta mejora de interfaz no lo incorpora. Un informe no aparece mientras la práctica sigue abierta; una vez finalizada depende del trabajador de análisis y de su estado, conservando las métricas mientras se prepara.

Los cambios quedan locales en la rama actual, sin commit, push ni merge.
