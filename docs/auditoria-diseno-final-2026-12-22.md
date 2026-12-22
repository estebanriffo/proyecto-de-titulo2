# Auditoría de accesibilidad del diseño final — 22 de diciembre de 2026

Se detectaron y corrigieron dos problemas del diseño compartido: ampliaciones de figuras indistinguibles al recorrer los botones con un lector y desbordamiento horizontal de los pasos de creación con texto ampliado. Las comprobaciones finales no reprodujeron esos problemas.

**Rectificación posterior:** al continuar las [pruebas reales con Narrador](pruebas-narrador-diseno-final-2026-12-22.md) se detectaron avisos de carga incompleta en las 26 mediciones autenticadas. Sus puntajes de 100/100 son parciales y requieren repetición; no acreditan una auditoría automática final completa. También se corrigió un conflicto visual de colores en el encabezado y el menú administrativo. Las comprobaciones manuales de este documento conservan su alcance propio.

**Seguimiento completado:** se reprodujo y corrigió la preparación de cookies del auditor. Las [26 nuevas mediciones autenticadas](auditoria-autenticada-26-2026-12-22.md) terminaron sin avisos, sobre el contenido esperado y con 100/100 por ruta. Los reportes parciales descritos abajo se conservan como historial y no son la evidencia usada para ese cierre.

## Medición automática actual

Se ejecutó Lighthouse 13.6.0, categoría de accesibilidad y perfil de escritorio, con Edge sin ventana sobre una copia local aislada. Se usaron tres cuentas ficticias y sesiones separadas para cada rol. El auditor comprobó el destino final y rechazó redirecciones inesperadas. Verificar la URL no fue suficiente para acreditar que la interfaz autenticada terminara de cargar.

| Perfil | Rutas solicitadas | Puntaje reportado |
| --- | ---: | --- |
| Público | 4 | 100/100 en cada vista |
| Alumno | 8 | 100/100 con aviso de carga incompleta |
| Docente | 15 | 100/100 con aviso de carga incompleta |
| Administración | 3 | 100/100 con aviso de carga incompleta |

Las 30 rutas solicitadas incluyen acceso, recuperación, ayuda, mapa, inicio por rol, catálogo, progreso, soporte estudiantil, los cuatro formatos de actividad, materiales, carga, revisión de fuente, preparación, editor, publicación, resultados, informe, cursos, invitaciones, gestión de actividades y administración de usuarios.

Hubo tres comprobaciones preliminares de autenticación, una pasada de 30 rutas y **ocho repeticiones después de recargar los recursos corregidos**: los cuatro formatos estudiantiles, Materiales, Preparación, Editor y Publicación. No son 41 pantallas distintas. Las ocho repeticiones también presentan avisos de carga incompleta y no completan esa cobertura. Los reportes originales se conservan como evidencia parcial.

## Errores corregidos

| Problema observado | Corrección y verificación |
| --- | --- |
| Cuatro botones de una secuencia solo se identificaban como «Ampliar figura». | El nombre accesible incorpora la descripción, conservando el texto visible: «Ampliar figura: Grupo de 2 fichas.». Se comprobó la distinción entre las tres cantidades y la secuencia completa en el árbol accesible. Una regresión falló antes del arreglo y pasó después; también cubre imágenes. |
| Los pasos de Preparación, Editor y Publicación llegaban a 349 px en un área disponible de 305 px, con viewport de 320 px y texto al 300 %. | Se eliminó el mínimo intrínseco de las columnas y se dispuso una sola columna en pantallas estrechas. Las tres vistas quedaron en 305 px. La previsualización docente también quedó en 305 px. Los seis accesos permanecen disponibles. |

Se versionaron las referencias a los recursos modificados para renovar la caché del navegador. No cambiaron modelos, permisos ni la publicación de actividades.

## Redistribución e interacción

Se registraron **34 observaciones DOM de 31 combinaciones distintas de vista y perfil**, incluida la previsualización docente adicional y las tres repeticiones que verifican el arreglo del desbordamiento. El viewport fue de 320 × 800 px; el área disponible observada fue de 305 px por la barra vertical.

Las vistas educativas usaron OpenDyslexic, espaciado ampliado, alto contraste y texto de 48 px —300 %—. Las públicas y administrativas usaron 16 px. Las 31 muestras finales conservaron un `main`, no presentaron identificadores duplicados ni referencias ARIA rotas y no desbordaron horizontalmente el documento. Las tablas administrativas conservan su desplazamiento interno. Esta comprobación de fuente ampliada no constituye una nueva prueba del zoom del navegador ni de teléfonos físicos.

Se comprobó con teclado:

- Salto al contenido en alumno y administración, con foco en el destino.
- Configuración: apertura, Escape y retorno al botón que la abrió.
- Figuras: apertura con Enter, descripción de la cantidad, cierre con Escape y retorno al botón correspondiente.
- Soporte: rechazo de texto compuesto por espacios, resumen de error, campo marcado como inválido y enlace que enfoca el mensaje. No se envió correo.
- Crear curso: rechazo del nombre de espacios, asociación del error y enlace que enfoca el nombre. No se guardó un curso.

Se restablecieron las preferencias y el viewport al terminar. La consulta final de errores del navegador temporal no mostró excepciones capturadas. No se presenta esta observación como garantía sobre todos los estados posibles.

## Pruebas e integridad

Pasaron **36 pruebas Django/PostgreSQL**, 7,642 s, de accesibilidad, editor y publicación, y **tres suites JavaScript**: figuras, preparación y puente visual. Django, comprobación de sintaxis del renderizador y `git diff --check` resultaron correctos. No se repitió la suite completa del backend: el cambio afecta presentación y nombres accesibles.

La verificación conservó las tres cuentas ficticias y sus roles, los originales y sus hashes, el borrador en revisión 1, los tres eventos previos, cero envíos de soporte y las dos solicitudes previas de proveedor. La recuperación de la sesión del reproductor abrió **una práctica ficticia vacía adicional**, sin respuestas ni eventos; se registra expresamente y no se presenta la base como idéntica. No se aprobaron informes ni se publicaron actividades.

Gemini estuvo deshabilitado en la copia de auditoría y el correo usó transporte local. No hubo llamadas reales al proveedor, correos externos, cambios de `.env`, credenciales o roles reales, commit ni push. Se cerraron las pestañas temporales y se detuvo el servidor QA del puerto 8002. La vista previa del puerto 8001 quedó disponible con los recursos actualizados. La fixture y los informes detallados permanecen privados para reproducir la revisión.

## Límites

El 100/100 corresponde a las reglas automáticas aplicables al DOM observado; no acredita certificación ni conformidad integral WCAG. La revisión técnica del Canvas/WASM conserva su evidencia independiente. No hubo una nueva confirmación audible de Narrador durante esta pasada. Siguen pendientes dispositivos físicos, otras plataformas y lectores, usabilidad con personas usuarias y validación docente/PIE.

Evidencia resumida sin sesiones ni credenciales: [resultados de la auditoría](evidencia-auditoria-diseno-final-resumen.json).
