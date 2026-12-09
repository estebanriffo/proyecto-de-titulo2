# Pruebas SPEC 06 con PostgreSQL local

Revisión consolidada: 8–9 de diciembre de 2026. Rama: `spec-06-interfaz-requisitos-senadis`.
Este registro reemplaza el resultado parcial de la ejecución interrumpida. No acredita conformidad integral con SENADIS.

## Entorno y alcance

Proyecto principal: http://127.0.0.1:8000, PostgreSQL local 127.0.0.1:5432, base `aprendo`, conexión del `.env`. Se aplicaron las nueve migraciones pendientes de learning/adaptations. Se comprobaron los accesos de estudiante@aprendo.example y docente@aprendo.example; no se cambiaron sus credenciales ni roles. El estudiante recibió 403 al intentar gestionar actividades.

Las pruebas destructivas y fixtures usaron PostgreSQL 18 temporal separado (55437, después 55440) y un servidor exclusivo en 8001. Windows rechazó reutilizar el puerto original; la repetición se hizo en el nuevo puerto. Un intento de regresión perdió esa conexión durante el reinicio y se repitió; no se considera aprobado ese intento interrumpido. Solo datos ficticios, correo en memoria y Gemini desactivado en el auditor. No se enviaron correos ni se llamó al proveedor.

Toda interacción de navegador de esta continuación se realizó en Chromium integrado de ChatGPT. No se utilizó Chrome externo.

## Resultados reproducidos

- **491 pruebas Django correctas** con PostgreSQL temporal, incluidas autorización, concurrencia, publicaciones, informes, formularios accesibles y recuperación de sesión. `check`, sincronización de migraciones y `pip check` sin incidencias.
- Siete suites JavaScript correctas: accesibilidad, preferencias, guardia de sesión, puente de audio, apoyos, editor y ejecución. Los **23 casos del protocolo** también pasaron.
- **axe-core 4.14.1 local:** 198 ejecuciones sobre 33 combinaciones de ruta/perfil: docente 18×6, estudiante 5×6, administrador 6×6 y visitante 4×6. Incluyen editor, fuente, publicación preparada, informes con datos, invitaciones, cuatro actividades HTML, 403 y administración. Sin infracciones automáticas, IDs duplicados ni objetivos menores de 44 px en las muestras finales. Las páginas nativas de administración conservan su tema: repetir seis veces allí no significa que se aplicaran seis paletas distintas.
- Las revisiones incompletas de contraste se complementaron con **102 mediciones de colores calculados**, todas al menos 4,5:1. No son mediciones del Canvas ni de todos los estados posibles. Sigue incompleta la comprobación `th-has-data-cells` de la tabla de navegación nativa de Django en dos rutas administrativas (12 repeticiones); requiere revisión con lector real.
- **15 escenarios adicionales**: editor, informe, subida y ordenación con 50 % a 320 px, 200 % a 390 px y 300 % a 320 px; los dos mayores con espaciado ampliado. Panel abierto con 100/200/300 %. Sin desbordamiento horizontal, infracciones axe ni objetivos menores de 44 px en las muestras finales. Son porcentajes de fuente, no zoom real.
- **html-validate 11.27.0:** 38 respuestas renderizadas, incluidas cinco con errores de envío. Se admitieron nombres compartidos de casillas y diferencias de estilo HTML válidas. Un hallazgo `wcag/h32` corresponde al formulario nativo del listado de cuentas: solo contiene CSRF oculto, sin entradas editables ni acciones de envío. Se inspeccionó expresamente y se considera no aplicable a una tarea de formulario; no se añadieron acciones administrativas para silenciarlo.
- Resumen sin tokens, contraseñas ni HTML privado: [evidencia estructurada](evidencia-spec06-resumen.json). Las ejecuciones que redirigían por falta de sesión se descartaron y repitieron autenticadas; no forman parte de los totales finales.

## Correcciones realizadas

1. Etiquetas de rangos sin output anidado y botón Listo que valida antes de cerrar.
2. Botones de lectura fuera del encabezado semántico: el nombre del título no incorpora el control de voz.
3. Nombres distintos para registros del historial, evitando regiones con nombre repetido.
4. Portada privada de publicación preparada visible para su docente; sigue oculta para otros docentes y estudiantes.
5. Áreas operables mínimas de 44 px incluso al reducir la fuente al 50 %; listas y casillas adaptadas a 300 % y espaciado. Versión del CSS actualizada para renovar la caché.
6. Administración con casillas nativas para los tres roles, agrupación y ayuda correctamente asociadas, encabezados de fila y nombres de ordenación. Se mantiene la prohibición de estudiante/docente simultáneos y todos los controles de permisos.
7. Avisos de sesión con `role=status` en un contenedor que conserva la semántica de su lista.
8. Comprobación previa de sesión para formularios autenticados: conserva el contenido en la pestaña si caducó la sesión, permite iniciar sesión en otra pestaña y renueva CSRF al reintentar con la misma cuenta. Otra cuenta o fallo de red bloquean el envío. No se guardan textos, contraseñas ni archivos en almacenamiento web.

## Recuperación de sesión comprobada

En el editor ficticio se modificó el título, se cerró su sesión desde otra pestaña, se intentó guardar y apareció el aviso sin perder el valor escrito. Después de autenticar la misma cuenta en otra pestaña se reintentó: guardó la revisión 2→3 y el título persistió. Las pruebas JavaScript verifican además conservación de referencias File y bloqueo de otra cuenta; no equivalen a una carga real de archivo interrumpida.

El alcance es la pestaña abierta y la expiración detectada antes del POST. Cerrar/recargar la pestaña, caída del navegador, desconexión durante un envío o expiración entre comprobación y POST no tienen recuperación integral garantizada. Los borradores ya guardados siguen persistiendo en el servidor.

## Teclado, voz y Godot

Se comprobaron panel, Escape y retorno del foco, edición/errores y ordenación sin arrastre en las muestras descritas en la matriz. En la continuación se verificó el contador asignado con la cuenta real: inicio a petición, carga de Canvas, Tab al iframe, Escape al botón Detener y detención con iframe oculto y sin src. El aviso previo de PWA del paquete no se resolvió debilitando su aislamiento.

El árbol de accesibilidad del contador expone un Canvas; no expone sus controles/textos como una alternativa HTML. El contenedor y TTS no reparan esto. La revisión de código de las plantillas controladas no encontró destellos o animaciones programadas relevantes, pero no es un análisis temporal de cada exportación. Las actividades adaptables conservan su alternativa HTML y volver a ella descarga Godot, verificado por regresión JavaScript.

## Lector de pantalla y zoom solicitados

**Lector real: pendiente.** Narrador está instalado, pero su lanzamiento y atajo no dejaron un proceso/ventana comprobable. La revisión automática de permisos rechazó abrir Configuración de Windows porque esa aplicación no estaba autorizada para Computer Use. No se evitó ese rechazo por otra herramienta. Inspeccionar el árbol de accesibilidad y probar TTS no equivale a escuchar Narrador/NVDA.

**Zoom real integrado: pendiente.** Los atajos de aumento y la opción de zoom del contenedor no produjeron un cambio verificable de escala, ancho CSS ni devicePixelRatio de la página integrada. No existe una capacidad de zoom de página en el control disponible. Se restauraron los ajustes temporales del contenedor y el tamaño de vista. Falta una ejecución manual verificable al 200 % y 400 % en el navegador integrado.

## Pendientes concretos y responsable de validación

| Prueba pendiente o límite | Qué falta y con quién |
| --- | --- |
| Lectura completa con Narrador/NVDA en el navegador integrado | Usuario/equipo técnico: activar y comprobar salida real; recorrer títulos, enlaces, errores, tablas y estados de estudiante, docente y administrador. |
| Zoom real al 200 % y 400 % | Usuario/equipo técnico: confirmar porcentaje real, foco visible y ausencia de pérdida de funciones en todas las rutas. |
| Tabla de navegación de Django | Equipo técnico con lector real: resolver la revisión incompleta de encabezados sin celdas de datos; comprobar orden de lectura y enlaces. |
| Flujo íntegro de teclado en cada estado y contenido | Equipo técnico: ampliar las muestras a conflictos, generación en curso/fallo, publicación y todos los resultados paginados. |
| Colores personalizados y todos los estados visuales | Equipo técnico: el espacio de combinaciones no se agota con seis paletas; medir foco, bordes, hover, seleccionados y estados nativos/forced-colors real. AAA 7:1 no está garantizado para todo color personalizado. |
| Carga real de archivos tras reautenticación | Equipo técnico: repetir con fichero ficticio seleccionado; solo la conservación File en la guardia tiene regresión automatizada. |
| Recuperación durante POST, desconexión, cierre o caída | Desarrollo/equipo técnico: definir y validar una recuperación segura; la guardia previa no garantiza estos casos. |
| Equivalencia accesible de cada paquete Godot convencional | Desarrollador del paquete + PIE: aportar proyecto original o alternativa equivalente; auditar texto, foco, teclado, contraste y ampliación interna. |
| Destellos, movimiento y audio de cada exportación | Equipo técnico + PIE: medir la ejecución completa y contenidos de terceros; el CSS exterior y una lectura de fuentes no acreditan los binarios. |
| Dispositivos móviles físicos y orientación | Android/iOS y tablet reales: tacto, giro, teclado en pantalla, TalkBack/VoiceOver, reflujo y rendimiento. La emulación no los sustituye. |
| Ayudas de entrada externas | Equipos disponibles: conmutador, teclado adaptado, control por voz y línea braille; verificar tareas completas. |
| Audio real | PIE/usuario con altavoces o auriculares: pronunciación española, inteligibilidad, volumen cero, detener, ausencia de solapamientos y adecuación sensorial. |
| Comprensión y lenguaje claro | PIE y participantes autorizados: consignas, glosario, errores, instrucciones, carga cognitiva y fuentes. OpenDyslexic es una opción, no una eficacia demostrada. |
| Equivalencia pedagógica HTML/Godot y apoyos | PIE: objetivos, soluciones, ejemplos, pistas, feedback y autonomía; considerar necesidades individuales. |
| Nuevos materiales o multimedia | Antes de publicarlos: idiomas parciales, imágenes de texto, transcripción/subtítulos, audiodescripción y lengua de señas cuando se active cada criterio. Actualmente no se publican grabaciones audiovisuales. |
| Entorno de publicación | Equipo técnico: repetir en HTTPS y navegadores de destino con políticas, rendimiento y contenido definitivos; esta evidencia corresponde al desarrollo local. |

No se afirma haber completado estos pendientes ni una certificación A/AA/AAA. La matriz de los 88 criterios mantiene los límites por requisito.

## Limpieza y ejecución final

Se retiran el servidor 8001, la instancia PostgreSQL temporal, fixtures, HTML, registros y dependencias del auditor. El resumen saneado permanece en docs. `.venv-senadis` se conserva como entorno local de ejecución, ignorado por Git. El proyecto principal se deja funcionando en http://127.0.0.1:8000 con PostgreSQL habitual. No se realizó commit ni push.

## Cambio posterior: selector lateral de texto · 9 de diciembre de 2026

La evidencia automatizada masiva anterior se conserva como histórica. Este cambio no repitió sus 491 pruebas PostgreSQL ni las 198 auditorías: modifica la interfaz de lectura, sin cambios de modelos, permisos, migraciones o cuentas.

Se comprobaron 29 regresiones DOM de voz simulada en Chromium integrado y tres pruebas Django sin base; suites JS de preferencias, accesibilidad y apoyos correctas. El fixture y su servidor limitado quedan como pruebas reproducibles en accounts/tests, sin datos reales; su proceso se detiene al terminar. En la aplicación se probó lectura real solicitada por el usuario, selección con lista/teclado, cancelación, Escape/retorno, enlaces y volumen cero con estudiante/docente. No se atribuye a esta prueba una evaluación auditiva de pronunciación.

Se probaron muestras de 320 px a 300 % (OpenDyslexic, espaciado y alto contraste) y 50 %; ambas sin desbordamiento horizontal tras corregir los espacios (scrollWidth 305). El selector mantuvo objetivos de 44 px y botones laterales de 48 px. Lectores reales, zoom real, dispositivos físicos, contenidos de Godot y validación PIE conservan sus pendientes.
