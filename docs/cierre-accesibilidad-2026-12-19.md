# Cierre técnico de accesibilidad del DOM

Fecha: 19 de diciembre de 2026. Continuación solicitada por el usuario después de las [pruebas del interior de Godot](pruebas-interior-godot-2026-12-18.md). **Matriz final: 30 pantallas con 100/100 en Lighthouse, sin infracciones automáticas en los casos evaluados.** Se corrigió un problema semántico del editor. Sin commit ni push.

## Método y límites del puntaje

Se utilizó Lighthouse **13.6.0**, categoría Accesibilidad, modo Navegación y perfil de escritorio de **1350 × 940 píxeles**. La pasada completa se ejecutó con Microsoft Edge sin ventana, un perfil de pruebas independiente y cuentas ficticias. Se verificó la URL final de cada auditoría para evitar atribuir a una pantalla protegida el resultado de una redirección al acceso. Los informes guardados excluyen las credenciales de sesión.

La base fue `qa_closure19_20261219`, con tres cuentas verificadas, cuatro actividades y material ficticio. Gemini estuvo deshabilitado. El correo de QA utiliza archivos locales, sin entrega externa. Lighthouse y sus dependencias se instalaron únicamente en `private/a11y-closure19-tools`, fuera de las dependencias de producción.

El acceso y dos pantallas de alumno también obtuvieron 100/100 mediante el panel Lighthouse de Edge. La medición restante y su matriz homogénea proceden del ejecutor aislado. Los intentos de preparación del instrumento que no llegaron a la página prevista no se cuentan como pruebas aprobadas. La comprobación de interacción se realizó en Edge y, después, en el navegador integrado para continuar sin depender de la ventana habitual del usuario.

El objetivo académico de al menos 80/100 queda alcanzado **en esta muestra del DOM**. El puntaje no significa conformidad integral WCAG ni permite valorar por sí solo el uso con lector de pantalla. La [documentación de Lighthouse](https://developer.chrome.com/docs/lighthouse/accessibility/scoring) explica la ponderación de las comprobaciones automáticas y la exclusión de las manuales del puntaje.

## Error reproducido y corregido

El editor mostraba seis contenedores de previsualización como:

```html
<div class="visual-editor-preview" aria-label="Vista previa de la figura">
```

El contenedor genérico no admitía ese nombre accesible. Lighthouse registró `aria-prohibited-attr` y **96/100** en el editor, aunque las otras 29 pantallas obtuvieron 100/100.

Se añadió **`role="group"`** en `templates/adaptations/visual_widget.html`. La vista previa conserva su nombre y sus contenidos. Tras reiniciar el servidor QA, Lighthouse obtuvo **100/100**, sin la infracción. El navegador reconoció los seis grupos por el nombre «Vista previa de la figura».

El cambio solo afecta a la semántica de ese componente. No modifica campos, contenido, revisión, permisos o publicación. No se cambió el exportado de Godot. Las trece pruebas del editor pasaron después de la corrección.

## Matriz de auditoría

| Perfil | Pantallas evaluadas | Cantidad | Resultado final |
| --- | --- | ---: | --- |
| Público | Acceso, recuperación de contraseña, ayuda y mapa del sitio. | 4 | 100/100 |
| Alumno | Inicio, catálogo, Mi progreso, Soporte y los cuatro formatos HTML de actividad. | 8 | 100/100 |
| Docente | Inicio, materiales, carga, fuente, preparación, editor, publicación, resultados, informe, listado de cursos, creación, detalle y edición de curso, invitaciones y gestión de actividades. | 15 | 100/100 |
| Administración | Inicio administrativo, listado de usuarios y formulario de usuario. | 3 | 100/100 |
| **Total** | | **30** | **Mínimo y máximo: 100/100** |

Hubo 30 auditorías en la pasada completa y una adicional del editor corregido. **La matriz final combina los 29 resultados no afectados con la repetición del editor**; no se repitieron las otras 29 auditorías tras el cambio localizado. Los informes finales no registraron advertencias. La página 404 se comprobó por separado y no forma parte de estas 30 auditorías de carga.

El [resumen estructurado](evidencia-cierre-accesibilidad-resumen.json) enumera las rutas con identificadores ficticios sustituidos por marcadores. Los JSON completos de Lighthouse y el resultado anterior del editor se conservan en `private/a11y-closure19-reports/cli/`.

## Reflujo y estructura

Se realizaron **32 muestras** a **320 × 800 píxeles**:

- Nueve de alumno: ocho pantallas y el error de Soporte, con fuente OpenDyslexic al 300 %, espaciado ampliado y alto contraste.
- Dieciséis de docente: quince pantallas y el error de creación de curso, con el mismo perfil de lectura.
- Tres de administración y cuatro públicas, con fuente normal.

En las 32 muestras se observó un `main` y un encabezado principal visible. No se detectaron desbordamientos horizontales del documento, controles del contenido principal fuera del ancho disponible, identificadores duplicados ni referencias rotas en `aria-labelledby`, `aria-describedby` o `aria-controls`. El ancho desplazable observado fue 305 px para un viewport de 320 px con barra vertical. **25 muestras usaron fuente raíz de 48 px; siete usaron 16 px.**

Estos controles DOM no sustituyen una inspección visual completa de cada estado ni una auditoría de todas las combinaciones de preferencias. Ampliar el texto de la plataforma tampoco equivale al zoom del navegador; la comprobación previa de zoom real al 200 % en Edge sigue registrada en el [seguimiento de accesibilidad](seguimiento-accesibilidad-dispositivos-2026-12-18.md).

## Interacción comprobada

| Caso | Evidencia observada |
| --- | --- |
| Salto al contenido | Tab alcanzó «Ir al contenido»; Enter dejó el foco en `contenido`. |
| Figura HTML | El diálogo expuso «Figura ampliada» y enfocó «Cerrar figura». Tab permaneció dentro del diálogo. Escape lo cerró y devolvió el foco al botón de ampliación. |
| Configuración | Nombre del diálogo y etiquetas de fuente, tamaño, espaciado, movimiento, paleta y volumen presentes. Se aplicaron las preferencias mediante los controles; Escape cerró y devolvió el foco a Configuración. Se restablecieron los valores al terminar. No se cambió el volumen del sistema. |
| Error de Soporte | El resumen recibió foco con `role="alert"`; el campo tenía `aria-invalid` y referencia a ayuda/error. Enter en el enlace llevó a `id_message`. El mensaje inválido no se envió. |
| Confirmación de Soporte | Un mensaje ficticio válido se capturó mediante el transporte de correo local. El diálogo «Mensaje enviado» enfocó «Cerrar»; Escape devolvió el foco a Enviar mensaje. No se envió correo externo. |
| Error de curso | Un nombre compuesto por espacios se rechazó. El resumen recibió foco y el enlace enfocó `id_name`, identificado como inválido y asociado a su error. No se creó un curso. |
| Invitación inválida | La validación nativa mostró la explicación de la ausencia de `@` y enfocó el campo de correo. No se creó ni se envió una invitación. |
| Secciones del informe | Enter en los enlaces internos enfocó `interpretacion` y `revision`. No se confirmó la revisión del informe. |
| Administración | Buscar `student` devolvió un usuario ficticio y estado «Sí». Tab entre grupos alcanzó el siguiente control dentro del grupo etiquetado «Grupos:». No se cambiaron casillas ni se guardaron permisos. |
| Acceso inválido | El resumen con el error genérico recibió foco; la contraseña no se reprodujo en el formulario. |
| Página 404 | Encabezado principal y estructura presentes, sin desbordamiento ni referencias ARIA rotas en la muestra. |

## Pruebas, integridad y cierre

Pasaron **10 pruebas Django de accesibilidad** y **13 del editor**, 23 en total. Django no detectó problemas de configuración. No hay cambios de modelos ni migraciones. No se repitió la suite completa del backend ni las suites JavaScript por este cambio de un atributo semántico; los resultados anteriores permanecen identificados en sus informes.

La comprobación final conservó tres usuarios y sus grupos originales, un curso, cero invitaciones, las dos respuestas ficticias iniciales, cero pistas, el informe en `draft` y el borrador editable en revisión 1. Los originales conservaron sus hashes. El único envío de Soporte fue el capturado en archivos de QA. No se publicaron actividades, aprobaron informes ni realizaron llamadas a Gemini.

Se restauró el viewport y se cerraron las dos pestañas creadas para las pruebas. La consulta final no encontró procesos del navegador aislado. Se retiraron la base QA, su directorio y sus sesiones privadas; la verificación posterior confirmó la ausencia de ambas bases temporales y de servidores en los puertos QA 8001/8002. Se conservaron el resumen, los informes saneados y `private/qa-closure19-20261219-evidence.json`, sin cookies de sesión.

## Lo que sigue pendiente

El usuario indicó que **no podía escuchar durante esta pasada**. No se inició una nueva sesión de Narrador ni se atribuyeron anuncios audibles a las comprobaciones del árbol accesible. Las ocho [confirmaciones previas con Narrador](pruebas-narrador-2026-12-18.md) permanecen válidas para sus casos; faltan nuevas sesiones de escucha si se quiere ampliar esa cobertura.

También quedan dispositivos físicos, interacción táctil, otras plataformas y lectores, evaluación con personas usuarias y validación del equipo PIE. Lighthouse examinó el DOM y la alternativa HTML; **el puntaje no se extiende al interior del Canvas/WASM**. La [revisión técnica de Godot](pruebas-interior-godot-2026-12-18.md) mantiene sus propios resultados y límites. No se declara certificación WCAG ni aceptación pedagógica.
