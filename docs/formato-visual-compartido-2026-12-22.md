# Formato visual compartido

Seguimiento: la [revisión funcional posterior](regresion-formato-visual-2026-12-22.md) completó otra suite de 705 pruebas y corrigió un aviso de salida de Soporte que seguía activo al vaciar el formulario.

Fecha: 22 de diciembre de 2026. Cambio solicitado para unificar las pantallas de alumnos, docentes y administradores.

## Presentación aplicada

Todas las páginas que heredan de la plantilla general y del administrador cargan `accounts/view-system.css`. El contenido principal tiene un contenedor con borde, fondo, margen interior y ancho máximo comunes. Se enmarcan también las secciones principales, encabezados de página, formularios, ayudas y párrafos independientes con contenido; los mensajes vacíos no dibujan recuadros.

Los enlaces con destino tienen apariencia de botón: borde visible, espacio interior, texto que admite varias líneas y altura mínima de 44 px. Se incluyen menú, pie de página, paginación, enlaces dentro del texto, acciones de tarjetas y saltos a secciones de la misma página. Se mantiene su semántica de enlace y su `href`, de modo que siguen funcionando con teclado, lectores y apertura en otra pestaña. El salto inicial al contenido conserva su tratamiento accesible específico.

La dirección visual utiliza el azul `#164f89`, tinta `#17334c`, fondo `#eef4f8` y superficies con contorno. Se conservan los acentos existentes y los colores elegidos por cada usuario. El administrador comparte contornos, espaciados y botones, con sus temas claro/oscuro conservados. Sus tablas pueden desplazarse dentro de su contenedor en vez de ensanchar toda la página.

Se retiró el botón duplicado de Configuración del menú principal; el acceso del encabezado y del pie sigue disponible. No se cambiaron destinos, permisos, formularios de negocio, asignaciones ni contenido educativo.

## Archivos

- `templates/base.html`: clase raíz y carga del estilo compartido.
- `templates/admin/base_site.html`: la misma clase y hoja de estilo, además de las reglas administrativas existentes.
- `templates/shared/site_header.html`: menú sin el acceso duplicado y sin separador textual entre los botones públicos.
- `accounts/static/accounts/view-system.css`: contenedores, enlaces, estados de navegación, preferencias y adaptación administrativa.

## Comprobaciones

La revisión utilizó una base y almacenamiento aislados, tres cuentas ficticias y ejemplos preparados exclusivamente para comprobar las vistas. Gemini estaba deshabilitado y el correo se capturaba en memoria. El informe de esta fixture es simulado y no corresponde al informe real del PDF de las pruebas anteriores.

Se efectuaron **68 muestras DOM durante la iteración**, incluidas **18 a 320 × 800 px**. Se revisaron inicio, ayuda, mapa, cursos, materiales, carga, preparación, editor, publicación, resultados, informe, invitaciones y soporte; catálogo, progreso y los cuatro formatos estudiantiles; e inicio administrativo, usuarios, formulario de usuario, direcciones de correo y formulario de contraseña. Los formularios administrativos se consultaron sin guardar cambios.

En las muestras aceptadas se comprobaron contenedor principal con borde, clase compartida, enlaces visibles enmarcados y con altura operable, y ausencia de desbordamiento horizontal del documento. Las primeras lecturas y las repeticiones tras ajustes locales se distinguen de una auditoría integral: no se declara que fueran 68 páginas distintas ni 68 auditorías WCAG. La lectura inicial de calibración con un umbral incorrecto para bordes fraccionarios no se incluye.

Se verificaron mediante los controles reales OpenDyslexic, texto al 300 % (48 px), espaciado ampliado y alto contraste en muestras de alumno y en Resultados/Ayuda. No se modificó el volumen. Al terminar se restablecieron las preferencias de las cuentas ficticias y el tamaño del navegador.

La navegación interna de Ayuda mediante Enter enfocó el encabezado «Navegar con teclado». El aspecto de botón no convirtió los enlaces en controles con otro comportamiento.

### Corrección de contraste

Durante la iteración, los botones de Resultados heredaban texto oscuro de su módulo mientras recibían un fondo azul del estilo común. La muestra calculó **1,56:1**. Se corrigió la cascada y se les aplicó una pareja coherente de texto y fondo para el botón con contorno, respetando las preferencias.

La comprobación final de **168 enlaces en nueve muestras** no encontró relaciones inferiores a 4,5:1; el mínimo observado fue **11,36:1**. Esto corresponde al texto de esos enlaces y sus fondos efectivos, no a una certificación de contraste de todos los componentes. Las muestras finales incluyeron Resultados, Ayuda, Soporte, editor, publicación, preparación, administración y las dos páginas ampliadas con alto contraste.

## Regresiones y estado

- Suite completa: **705 pruebas Django/PostgreSQL correctas**, 288,683 s.
- Tras el ajuste final del menú: **42 pruebas de accesibilidad, acceso y tutoriales correctas**, 21,299 s.
- Los últimos ajustes exclusivamente CSS se verificaron en navegador, incluido el contraste corregido; no se atribuye otra suite completa posterior a ellos.
- Django y `git diff --check`: correctos. Sin migraciones ni dependencias nuevas.

La preparación inicial de la fixture encontró un bloqueo transitorio de renombrado de archivos en Windows. Se continuó con los registros existentes y la publicación de la fixture terminó correctamente; no se cambió el servicio de publicación por ese incidente.

El servidor aislado del puerto 8002 se detuvo después de cerrar su pestaña. Su base y archivos ficticios se conservan privados para reproducir las comprobaciones. La plataforma local del puerto 8001 se reinició para cargar las plantillas nuevas, conservando sus cuentas, sesión, actividad e informe del recorrido real. No se alteraron `.env` o credenciales, no se enviaron mensajes, y no se hizo commit ni push.

Las pruebas físicas, la evaluación con lectores/personas usuarias y la validación pedagógica pendientes del proyecto conservan su alcance. Este cambio de presentación no acredita por sí solo conformidad integral WCAG.
