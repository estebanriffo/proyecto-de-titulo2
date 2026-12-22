# Seguimiento de accesibilidad y dispositivos

Fecha: 18 de diciembre de 2026. Continuación del [bloque 4](bloque-4-accesibilidad-e-interfaz-2026-12-17.md), autorizada por el usuario. Sin commit ni push.

## Entorno y límites

Se utilizó Edge en Windows y una base PostgreSQL independiente, `qa_a11y18_20261218`, con tres cuentas ficticias verificadas, cuatro actividades, un borrador, un curso y un informe simulado. Gemini estuvo deshabilitado y el correo se dirigió a archivos locales. No se cambiaron cuentas ni materiales de la base habitual ni se enviaron datos al proveedor.

El navegador permitió emular tamaños de pantalla. No hubo acceso a teléfonos o tabletas físicos, ni se aplicaron limitaciones de procesador o red. Las observaciones corresponden a Edge; no acreditan Safari, iOS o Android.

## Errores reproducidos y corregidos

1. **Nombre accesible del buscador administrativo en inglés.** El formulario incorporado de Django utilizaba una imagen con `alt="Search"` como única etiqueta del campo, aunque el botón se traducía a «Buscar». Se añadió una plantilla del formulario con etiqueta textual traducida y lupa decorativa. Se conservan búsqueda GET, valor escrito, filtros, contadores y ayuda. Después de reiniciar el servidor, el árbol accesible mostró `textbox "Buscar"`; buscar `student` devolvió únicamente la cuenta ficticia correspondiente.
2. **Estado de cuenta anunciado como `True`.** El listado de usuarios mostraba el estado activo mediante un icono cuyo texto alternativo era inglés. Ahora la columna «Activo» contiene «Sí» o «No», legible también sin distinguir colores. Conserva el orden por `is_active` y los filtros existentes. No cambia permisos ni activa o desactiva cuentas.

Las regresiones comprueban mediante peticiones HTTP la etiqueta y su asociación con el campo, la conservación del filtro activo al buscar, el resultado filtrado y ambos estados con su orden. Los estados negativos se verificaron en la base de pruebas; las tres cuentas de la fixture interactiva permanecieron activas.

## Comprobaciones interactivas

| Superficie | Condición | Resultado observado |
| --- | --- | --- |
| Alumno: relacionar, clasificar, elegir con secuencia, ordenar, Mi progreso y Soporte | 320 × 568, 390 × 844 y 768 × 1024; 18 muestras | Ningún desbordamiento horizontal del documento ni elemento del contenido principal fuera del ancho disponible en la comprobación DOM. Las seis pantallas expusieron su encabezado principal. |
| Docente: curso, resultados, informe, editor, publicación e invitaciones | 320 × 568 y 768 × 1024; 12 muestras | Sin desbordamiento horizontal en las mismas comprobaciones. Son muestras de presentación; no se publicaron actividades ni se enviaron invitaciones. |
| Administración: listado de usuarios y formulario de cuenta | 320 × 568 | Sin desbordamiento horizontal observado. El formulario expuso los grupos mediante leyenda y casillas etiquetadas. Se revisó sin guardar cambios de permisos. |
| Configuración | 320 × 568 | El diálogo ocupa el tamaño disponible, desplaza su contenido y no desborda horizontalmente. Tab desde «Listo» alcanzó «Detener todas las lecturas», visible dentro del diálogo. Escape cerró el panel. |
| Figuras y configuración | 844 × 390, orientación horizontal emulada | Ambos diálogos entraron en el ancho disponible. La figura enfocó «Cerrar figura»; Escape cerró y devolvió el foco a su botón de ampliación. El panel de configuración enfocó su cierre. |
| Actividad de elegir y figura ampliada | **Zoom real de Edge al 200 %**, confirmado en el menú del navegador; área CSS observada de 437 × 339 | Sin desbordamiento horizontal del contenido examinado. La figura abrió el diálogo con foco en cerrar y devolvió el foco al botón de ampliación al pulsar Escape. Esta prueba es distinta del tamaño de texto de la plataforma. |
| Buscador y estado administrativo, después de corregir | 320 × 568 y tamaño habitual | Nombre accesible «Buscar», búsqueda operativa y celdas «Sí». El documento no desbordó a 320 px. |

Las 30 muestras de alumno/docente son comprobaciones DOM de reflujo. No equivalen a 30 recorridos funcionales completos ni a una evaluación con usuarios. No se obtuvo un puntaje automatizado WCAG en esta pasada.

## Limitaciones de esta pasada y seguimiento

- **Escape dentro del Canvas de Godot:** en esta pasada quedó inconcluso. El seguimiento posterior identificó y corrigió una interferencia con la comprobación de sesión y confirmó la salida en los cuatro formatos controlados de Godot real en Edge. Véase la [corrección y evidencia final](correccion-escape-godot-2026-12-18.md).
- **Lectura audible y lector de pantalla real:** esta pasada no pudo escuchar el audio. Posteriormente, el usuario confirmó dos frases mediante los lectores de la app y ocho casos representativos con Narrador real. Véanse las [pruebas de voz](pruebas-lectura-audible-2026-12-18.md) y la [revisión con Narrador](pruebas-narrador-2026-12-18.md). La evaluación integral de todas las pantallas y del interior del Canvas permanece pendiente.
- **Dispositivos físicos y navegadores adicionales:** quedan teléfono/tableta reales, interacción táctil, teclado virtual, Safari/iOS y Chrome/Android. También quedan conexiones inestables, equipos de menor capacidad y la validación de usabilidad con la contraparte.

## Verificación y limpieza

Pasaron **27 pruebas Django enfocadas** de accesibilidad y permisos, incluidas las dos regresiones nuevas, y los archivos JavaScript `accounts/tests/accessibility.test.cjs` y `activities/audio-bridge.test.cjs`. Las comprobaciones del sistema de Django no detectaron problemas. No se modificaron modelos ni migraciones. No se repitió la suite completa: la última pasada anterior del bloque 7 había aprobado 700 pruebas.

Se comprobó en el menú de Edge la restauración al **100 %**, se retiró la emulación y se cerró la pestaña creada para QA. El inventario final no mostró ventanas de Narrador. Se detuvo el servidor temporal del puerto 8001 y se retiraron la base QA y sus archivos, comprobando antes las tres cuentas ficticias y los hashes de los originales. La base automática de pruebas se eliminó al finalizar Django. La evidencia de la fixture se conserva en `private/qa-a11y18-20261218-evidence.json`, sin cookies de sesión.

Estas verificaciones amplían la evidencia del prototipo; no acreditan conformidad integral WCAG, accesibilidad completa del Canvas ni validación pedagógica.
