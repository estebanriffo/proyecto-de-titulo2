# Validación SPEC 06 · Guía SENADIS 2022

Revisión: 9 de diciembre de 2026. Fuente entregada por el usuario: «Guía Para la Implementación de Sitios Web Accesibles», SENADIS, septiembre de 2022, 108 páginas.

Se usa el documento como referencia de requisitos y ejemplos, no como instrucciones para operar servicios externos. Se revisó su texto y se inspeccionaron visualmente las tablas de conformidad y foco. No se afirma certificación ni conformidad integral.

## Cómo leer los estados

- **I**: solución incorporada o conservada en la interfaz DOM; las pruebas de muestras se detallan abajo. No certifica todo el sitio.
- **P**: cubierto parcialmente; falta la comprobación o adaptación concreta indicada.
- **V**: funcionalidad necesaria aún pendiente.
- **NA**: no se encuentra el supuesto que activa el criterio en la interfaz actual. Debe reevaluarse al incorporar contenido.

## Resumen de lo comprobado y lo pendiente

La matriz registra **43 entradas I (incorporadas, con pruebas de muestras)**, **34 P (parciales)** y **11 NA (no aplicables al contenido actual)**. I no significa certificación de todo el criterio ni validación en todos los dispositivos. Los 88 requisitos se enumeran individualmente en la tabla siguiente, con su evidencia o límite.

| Función | Comprobación local | Validación que sigue pendiente |
| --- | --- | --- |
| Estructura, títulos, etiquetas y grupos | Landmarks, título de página, IDs únicos, relaciones campo/ayuda/error y títulos sin bocinas incrustadas. | Lectura real y todos los estados/contenidos. |
| Navegación y ubicación | Menú/mapa por rol, enlaces descriptivos, sección actual, saltar al contenido y ayuda común. | Lectura aislada de todos los enlaces y tabla nativa de navegación admin. |
| Teclado y foco | Panel, Escape/retorno, formularios, ordenación sin arrastrar y salida del iframe en las muestras. | Recorrido completo con lector real, ayudas externas y controles internos de cada Godot. |
| Presentación y contraste | Fuentes, 50–300 %, espaciado, paletas y protección 4,5:1; muestras estrechas y foco de dos colores. | Zoom real 200/400 %, todos los colores/estados, contraste AAA global, forced-colors y dispositivos físicos. |
| Lectura y audio | Selección lateral de bloques o lista nativa, voz española preferida, detener, volumen cero, inicio/detención Godot. | Pronunciación/inteligibilidad, audio de paquetes y equivalencia pedagógica con PIE. TTS no sustituye Narrador/NVDA. |
| Formularios y autenticación | Errores textuales, foco/sugerencias, pegado/gestores, mostrar contraseña, no repetir datos de contexto. | Prevención/reversibilidad de todos los envíos y todos sus conflictos/estados. |
| Tiempo y recuperación | Sin cronómetro de respuesta; borradores y guardia previa al POST, reautenticación de la misma cuenta en muestra del editor. | Carga real interrumpida, expiración durante POST, desconexión, cierre o caída y todas las caducidades. |
| Idioma, ayuda y comprensión | Español de interfaz, glosario, instrucciones y ayuda consistente; cambios a petición. | Idiomas de materiales, nivel lector, pronunciación y adecuación con PIE. |
| Movimiento, destellos y Canvas | Reducción de movimiento DOM y motor detenido a petición. | Análisis de cada exportación, imágenes de texto, alternativas accesibles equivalentes, gestos y semántica interna. |
| Compatibilidad y mensajes | Estados/errores anunciables y validaciones locales de HTML/ARIA. | Lector real, estados no muestreados, navegación admin, móviles y dispositivos de apoyo. |

**No aplicables actualmente (11):** audio/vídeo grabado o en directo y sus alternativas (1.2.1–1.2.9), contenido adicional solo en hover/foco (1.4.13) y control por movimiento del dispositivo (2.5.4). Deben revisarse si se incorporan esas funciones.

## Discrepancias del documento

La tabla de la página 18 dice 87 criterios; el cuerpo desarrolla **88 entradas numeradas distintas**, incluyendo 3.2.7 Controles visibles. Su tabla identifica 2.4.12/2.4.13 como foco no oscurecido, pero el cuerpo (pp. 73–74) los denomina apariencia mejorada y navegación con saltos. Esta matriz conserva la numeración del cuerpo. Además se revisan los casos de la tabla: el feedback no flota sobre controles, el menú no es fijo y el panel modal se puede cerrar con Escape. Falta la comprobación visual de foco no oscurecido en todos los estados.

No se presenta esta numeración de 2022 como una transcripción de la versión final de otro estándar. El objetivo es trazabilidad al archivo entregado.

## Matriz completa

| Criterio de la guía | Nivel | Página | Estado | Solución, evidencia o pendiente |
| --- | --- | --- | --- | --- |

| 1.1.1 · Contenido no textual | A | 20 | P | Portadas decorativas con alt vacío, texto y nombre de actividad adjuntos; iframes titulados. Falta alternativa equivalente y semántica interna para paquetes Canvas convencionales. |
| 1.2.1 · Solo audio y video (grabado) | A | 24 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.2 · Subtítulos (pregrabados) | A | 25 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.3 · Audiodescripción o medio alternativo (grabado) | A | 26 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.4 · Subtitulado (en directo) | AA | 27 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.5 · Audio descripción (pregrabado) | AA | 27 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.6 · Lengua de señas | AAA | 28 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.7 · Descripción de audio extendida | AAA | 29 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.8 · Video alternativo (pregrabado) | AAA | 29 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.2.9 · Sólo audio (en vivo) | AAA | 30 | NA | La interfaz revisada no publica grabaciones audiovisuales ni emisiones en directo. TTS reproduce texto ya disponible. Si se incorporan medios, revisar transcripciones, subtítulos, audiodescripción e interpretación según este criterio antes de publicarlos. |
| 1.3.1 · Información y sus relaciones | A | 32 | I | Renderizado nativo as_field_group: fieldset/legend, labels y relaciones entre campo, ayuda y error. Formularios de publicación con IDs únicos. |
| 1.3.2 · Secuencia con significado | A | 33 | P | Orden del DOM y foco conservados; resumen de errores y retorno de foco probados. Completar recorrido con lector de pantalla y en cada estado del editor, informes y administración. |
| 1.3.3 · Características sensoriales | A | 33 | I | Las instrucciones nombran controles y teclas; se retiró la instrucción de comenzar pulsando una pantalla negra. |
| 1.3.4 · Orientación | AA | 34 | I | La interfaz no impone una orientación. Diseño adaptable; pendiente ensayo de dispositivos físicos, sin atribuir este resultado al Canvas. |
| 1.3.5 · Identificar el propósito de la entrada | AA | 35 | I | Etiquetas de correo propio/invitado y autocompletado de autenticación mediante controles nativos. No se bloquea el gestor de contraseñas. |
| 1.3.6 · Identificar propósito | AAA | 36 | I | Header, main, footer, nav, secciones y panel con nombre; ayuda agrupada por propósito. |
| 1.4.1 · Uso del color | A | 37 | I | Enlaces subrayados, sección actual con borde/atributo aria-current, errores descritos mediante texto. |
| 1.4.2 · Control del audio | A | 39 | I | Inicio de Godot a petición, descarga para detenerlo, volumen por voz/actividad y detención general de voz. Regresar a HTML descarga el motor. |
| 1.4.3 · Contraste (mínimo) | AA | 40 | P | Protección 4,5:1 para texto del cuerpo y paleta mejorada. Muestras de navegador sin incidencias: mínimo 7,057:1 en subida y 8,354:1/10,572:1 en actividad con paletas oscura/alto contraste. No equivale a medir todos los estados ni el Canvas. |
| 1.4.4 · Tamaño del texto | AA | 41 | P | DOM con tamaño 50–300 %; reflujo probado en 320 px con OpenDyslexic y espaciado. Pendiente zoom real de navegador, pantallas restantes y adaptación interna de Canvas. |
| 1.4.5 · Imágenes de texto | AA | 42 | P | La interfaz utiliza texto HTML; las portadas no sustituyen las instrucciones. Revisar imágenes de texto y textos dibujados en los paquetes convencionales. |
| 1.4.6 · Contraste (mejorado) | AAA | 42 | P | Protección 4,5:1 para texto del cuerpo y paleta mejorada. Muestras de navegador sin incidencias: mínimo 7,057:1 en subida y 8,354:1/10,572:1 en actividad con paletas oscura/alto contraste. No equivale a medir todos los estados ni el Canvas. |
| 1.4.7 · Bajo o sin audio de fondo | AAA | 44 | P | TTS sin audio de fondo propio, controles de volumen y descarga del motor. Los sonidos dentro de los paquetes deben revisarse en origen. |
| 1.4.8 · Presentación visual | AAA | 44 | I | Fuente/tamaño, fondo y texto configurables; opción para unificar bloques; ancho de lectura hasta 80ch, alineación inicial e interlineado/espaciado ampliables (1,8 y 3em entre párrafos). |
| 1.4.9 · Imagen de texto (sin excepción) | AAA | 45 | P | La interfaz utiliza texto HTML; las portadas no sustituyen las instrucciones. Revisar imágenes de texto y textos dibujados en los paquetes convencionales. |
| 1.4.10 · Reflujo | AA | 45 | P | DOM con tamaño 50–300 %; reflujo probado en 320 px con OpenDyslexic y espaciado. Pendiente zoom real de navegador, pantallas restantes y adaptación interna de Canvas. |
| 1.4.11 · Contraste sin texto | AA | 46 | P | Bordes de controles y foco de dos colores; se corrigió selección de navegación en fondos personalizados. Falta medición exhaustiva de componentes, estados y dibujos de los paquetes. |
| 1.4.12 · Espaciado de texto | AA | 47 | P | Espaciado ampliado: letras 0,12em, palabras 0,16em, líneas 1,8 y párrafos 3em. Muestras a 320 px sin desbordamiento; completar todos los flujos. |
| 1.4.13 · Contenido en Hover o Focus | AA | 48 | NA | No hay contenido adicional personalizado que aparezca solo en hover/foco. Los controles permanecen visibles; los títulos nativos del navegador no contienen instrucciones imprescindibles. |
| 2.1.1 · Teclado Accesible | A | 50 | P | Controles HTML, configuración, ordenación y salida Escape del iframe probados. Paquetes convencionales pueden carecer de teclado/semántica interna; requieren fuente o alternativa equivalente. |
| 2.1.2 · Sin Trampa de Teclado | A | 51 | P | Controles HTML, configuración, ordenación y salida Escape del iframe probados. Paquetes convencionales pueden carecer de teclado/semántica interna; requieren fuente o alternativa equivalente. |
| 2.1.3 · Teclado (sin excepción) | AAA | 51 | P | Controles HTML, configuración, ordenación y salida Escape del iframe probados. Paquetes convencionales pueden carecer de teclado/semántica interna; requieren fuente o alternativa equivalente. |
| 2.1.4 · Accesos directos de teclas de caracteres | A | 51 | I | No se añaden atajos globales de caracteres. Escape se usa solo para cerrar panel o salir del recuadro; controles nativos usan sus teclas habituales. |
| 2.2.1 · Tiempo ajustable | A | 53 | I | No se impone un límite de tiempo para responder ejercicios. Los tiempos técnicos y la vigencia de enlaces no se cambian con esta interfaz. |
| 2.2.2 · Pausar, parar, ocultar | A | 54 | I | Inicio de Godot a petición, descarga para detenerlo, volumen por voz/actividad y detención general de voz. Regresar a HTML descarga el motor. |
| 2.2.3 · Sin sincronizado | AAA | 55 | I | No se impone un límite de tiempo para responder ejercicios. Los tiempos técnicos y la vigencia de enlaces no se cambian con esta interfaz. |
| 2.2.4 · Interrupciones | AAA | 55 | I | Sin redirección al terminar generación: enlace elegido por la persona. Configuración y Godot se abren a petición; estados se comunican sin apropiarse del foco. |
| 2.2.5 · Re-Autenticación | AAA | 55 | P | Guardia previa al POST: conserva la pestaña, verifica la misma cuenta tras reautenticación y renueva CSRF; editor comprobado en navegador. Sin recuperación integral de cierre/caída, desconexión o expiración durante POST; archivos comprobados mediante regresión JS, falta carga real interrumpida. |
| 2.2.6 · Tiempos expirados | AAA | 56 | P | Ayuda explica guardar antes de cerrar sesión/salir y el editor conserva aviso de cambios. Falta ensayo de todas las expiraciones y pérdidas de datos; esta spec no cambia su duración. |
| 2.3.1 · Tres destellos o flashes o debajo del umbral | A | 57 | P | No se incorporan destellos en el DOM. Falta analizar cada paquete y contenido audiovisual antes de afirmar ausencia de riesgo en el sitio completo. |
| 2.3.2 · Umbral de tres destellos | AAA | 58 | P | No se incorporan destellos en el DOM. Falta analizar cada paquete y contenido audiovisual antes de afirmar ausencia de riesgo en el sitio completo. |
| 2.3.3 · Animación a partir de interacciones | AAA | 58 | P | Se respeta prefers-reduced-motion y se permite reducir movimiento del DOM; Godot puede detenerse. La supresión selectiva de animación interna requiere su fuente. |
| 2.4.1 · Accesos directos | A | 60 | I | Enlace Ir al contenido al comienzo, destino main con tabindex=-1, foco visible y posicionamiento que no oculta el enlace con texto ampliado. |
| 2.4.2 · Título de la página | A | 61 | I | Títulos descriptivos de cada pantalla y nombre de actividad también en previsualización; sitio identificado. |
| 2.4.3 · Orden del foco | A | 62 | P | Orden del DOM y foco conservados; resumen de errores y retorno de foco probados. Completar recorrido con lector de pantalla y en cada estado del editor, informes y administración. |
| 2.4.4 · Propósito de los enlaces (de acuerdo con el contexto) | A | 64 | I | Acciones y enlaces descriptivos; tarjetas incluyen nombre de actividad; los enlaces que abren otra pestaña lo anuncian. |
| 2.4.5 · Múltiples vías | AA | 65 | I | Menú, tarjetas y mapa por permisos, más índice de ayuda. No habilita pantallas futuras ni elude permisos. |
| 2.4.6 · Encabezados y etiquetas | AA | 68 | I | Encabezados por sección y etiquetas nativas; grupos de controles con leyenda. |
| 2.4.7 · Visibilidad del foco | AA | 69 | I | Contorno negro de 3 px y halo blanco de 6 px; modo de colores forzados usa Highlight. Estado seleccionado de alto contraste con contorno blanco. Revisar visualmente todos los objetivos antes de certificar. |
| 2.4.8 · Ubicación | AAA | 71 | I | aria-current=page para destino exacto y location para su sección; título y enlaces de retorno disponibles. |
| 2.4.9 · Propósito del enlace (solo enlaces) | AAA | 71 | P | Nombres explícitos en navegación y tarjetas; completar lectura aislada de todos los enlaces de materiales e informes. |
| 2.4.10 · Cabeceras de sección | AAA | 71 | I | Encabezados por sección y etiquetas nativas; grupos de controles con leyenda. |
| 2.4.11 · Apariencia de enfoque (mínimo) | AA | 72 | I | Contorno negro de 3 px y halo blanco de 6 px; modo de colores forzados usa Highlight. Estado seleccionado de alto contraste con contorno blanco. Revisar visualmente todos los objetivos antes de certificar. |
| 2.4.12 · Apariencia de enfoque (mejorado) | AAA | 73 | I | Contorno negro de 3 px y halo blanco de 6 px; modo de colores forzados usa Highlight. Estado seleccionado de alto contraste con contorno blanco. Revisar visualmente todos los objetivos antes de certificar. |
| 2.4.13 · Navegación con saltos de página | AAA | 74 | I | Índice de ayuda con enlaces a encabezados; referencias de evidencia y saltar al contenido existentes. No se publican documentos con páginas incrustadas. |
| 2.5.1 · Gestos del puntero | A | 76 | P | HTML utiliza click/controles nativos. Ordenación permite listas de posición y Subir/Bajar sin arrastrar. Revisar los gestos y eventos internos de paquetes convencionales. |
| 2.5.2 · Cancelación del puntero | A | 76 | P | HTML utiliza click/controles nativos. Ordenación permite listas de posición y Subir/Bajar sin arrastrar. Revisar los gestos y eventos internos de paquetes convencionales. |
| 2.5.3 · Etiqueta en el nombre | A | 77 | I | Nombres accesibles incluyen el texto visible de cada control. Mostrar contraseña y Subir/Bajar mantienen su acción en el nombre; el lector lateral tiene controles nombrados y lista etiquetada de textos. |
| 2.5.4 · Actuación de movimiento | A | 78 | NA | La interfaz no usa sensores ni acciones por agitar/inclinar el dispositivo; no añade restricciones de movimiento. |
| 2.5.5 · Tamaño objetivo | AAA | 78 | P | Objetivos comunes de 44 px, etiquetas de selección amplias y enlaces de texto diferenciados. Completar medición de todos los objetivos, editor/admin y controles del Canvas; respetar excepciones de enlaces en párrafos. |
| 2.5.6 · Mecanismos de entrada concurrentes | AAA | 79 | P | Sin bloqueo de modalidades de entrada; teclado y puntero comprobados. Pendientes dispositivos táctiles y ayudas de voz físicas. |
| 2.5.7 · Movimientos de arrastre | AA | 79 | P | HTML utiliza click/controles nativos. Ordenación permite listas de posición y Subir/Bajar sin arrastrar. Revisar los gestos y eventos internos de paquetes convencionales. |
| 2.5.8 · Tamaño objetivo (mínimo) | AA | 80 | P | Objetivos comunes de 44 px, etiquetas de selección amplias y enlaces de texto diferenciados. Completar medición de todos los objetivos, editor/admin y controles del Canvas; respetar excepciones de enlaces en párrafos. |
| 3.1.1 · Idioma de la página | A | 82 | I | Documento HTML lang=es-CL, contenido fijo en español. |
| 3.1.2 · Idioma de las partes | AA | 83 | P | Interfaz en español; nombres propios/términos técnicos conservados. Pasajes de materiales educativos en otro idioma requieren identificación y revisión humana. |
| 3.1.3 · Palabras poco comunes | AAA | 83 | I | Ayuda con glosario de borrador, publicación, evidencia, consigna, pista, IA, ZIP, Godot y PWA. Navegación expresa inteligencia artificial. |
| 3.1.4 · Abreviaciones | AAA | 83 | I | Ayuda con glosario de borrador, publicación, evidencia, consigna, pista, IA, ZIP, Godot y PWA. Navegación expresa inteligencia artificial. |
| 3.1.5 · Nivel de Lectura | AAA | 84 | P | Ayuda y acciones redactadas en lenguaje directo. La adecuación de lectura de todos los materiales requiere validación pedagógica. |
| 3.1.6 · Pronunciación | AAA | 84 | P | Voz española local preferida y texto siempre disponible. La disponibilidad/pronunciación de las voces y de palabras educativas debe comprobarse con usuarios; no se promete una voz nativa grabada. |
| 3.2.1 · Al enfocar | A | 86 | I | Enfocar no navega ni inicia actividad; botones y enlaces requieren activación. Cambiar preferencias actualiza la presentación sin cambiar de página. |
| 3.2.2 · Al recibir entradas | A | 86 | I | Enfocar no navega ni inicia actividad; botones y enlaces requieren activación. Cambiar preferencias actualiza la presentación sin cambiar de página. |
| 3.2.3 · Navegación coherente | AA | 86 | I | Encabezado/pie compartidos, menú por rol y acciones con nombres coherentes. Admin conserva sus controles y enlaces a ayuda/mapa. |
| 3.2.4 · Identificación coherente | AA | 87 | I | Encabezado/pie compartidos, menú por rol y acciones con nombres coherentes. Admin conserva sus controles y enlaces a ayuda/mapa. |
| 3.2.5 · Cambio a petición | AAA | 87 | I | Sin redirección al terminar generación: enlace elegido por la persona. Configuración y Godot se abren a petición; estados se comunican sin apropiarse del foco. |
| 3.2.6 · Ayuda consistente | A | 88 | I | Ayuda y mapa en el mismo lugar del pie; ayuda de uso en menú. No se inventa un correo institucional ni se habilita un soporte ficticio. |
| 3.2.7 · Controles visibles | AA | 89 | I | Controles visibles; no se ocultan acciones al dejar de pasar el puntero. Solo el enlace de salto se presenta al recibir foco. |
| 3.3.1 · Identificación de errores | A | 91 | I | Resumen textual con foco, enlaces a campos y errores asociados en servidor, incluso sin JavaScript. |
| 3.3.2 · Etiquetas o instrucciones | A | 91 | I | Labels/legend, instrucciones de obligatoriedad, ayudas de formato/tamaño y campos opcionales identificados. Códigos de color como alternativa de teclado. |
| 3.3.3 · Sugerencias ante errores | AA | 91 | I | Se conserva validación del servidor y mensajes de corrección; color inválido indica formato válido y conserva el anterior. No se revela existencia de cuentas al recuperar contraseña. |
| 3.3.4 · Prevención de errores (legales, financieros, de datos) | AA | 92 | P | Validación del servidor, borradores y revisión/confirmación antes de publicar. Completar auditoría de reversibilidad y confirmación en todos los envíos de datos y respuestas; esta spec no inventa un historial de deshacer. |
| 3.3.5 · Ayuda | AAA | 92 | I | Ayuda común más instrucciones por actividad, campo y formato; se conservan apoyos pedagógicos opcionales. |
| 3.3.6 · Prevención de error (todos) | AAA | 92 | P | Validación del servidor, borradores y revisión/confirmación antes de publicar. Completar auditoría de reversibilidad y confirmación en todos los envíos de datos y respuestas; esta spec no inventa un historial de deshacer. |
| 3.3.7 · Autenticación accesible | AA | 93 | I | Autocompletado nativo, pegado permitido, gestor de contraseñas y mostrar/ocultar; sin prueba cognitiva adicional ni CAPTCHA en los flujos actuales. |
| 3.3.8 · Autenticación accesible (sin excepción) | AAA | 95 | I | Autocompletado nativo, pegado permitido, gestor de contraseñas y mostrar/ocultar; sin prueba cognitiva adicional ni CAPTCHA en los flujos actuales. |
| 3.3.9 · Entrada redundante | A | 95 | I | Los formularios ligados a cuenta/material conservan su contexto y errores. La repetición de contraseña se mantiene por seguridad, excepción indicada por la guía. |
| 4.1.1 · Procesamiento | A | 97 | P | Checks Django, IDs únicos y regresiones de grupos/errores; corregido ID repetido de revisión. 38 respuestas verificadas con html-validate local y 198 ejecuciones axe más 15 de ampliación. Excepción de formulario vacío e incompleto de navegación admin documentados; sigue pendiente lector real y todos los estados. No se transmitió HTML privado a servicios externos. |
| 4.1.2 · Nombre, función, valor | A | 98 | P | Controles HTML nativos con nombre/función/valor y panel dialog con nombre; sin eliminar sandbox. Falta lector de pantalla real y semántica de paquetes Canvas convencionales. |
| 4.1.3 · Mensajes de estado | AA | 98 | I | role=status/alert, aria-live y aria-busy en estados de voz, errores, generación y actividad. El mensaje no tapa controles: feedback de voz en flujo normal. |

## Pruebas ejecutadas antes del cambio del selector de voz

- Django: **491 pruebas correctas** con PostgreSQL 18 temporal separado; instancia final en 127.0.0.1:55440. Incluyen 7 regresiones nuevas de accesibilidad (navegación/roles, landmarks e IDs, errores, formularios agrupados y doble formulario de publicación).
- Suite JavaScript existente de apoyos/voz, editor, reproductor, puente de audio y 23 casos del protocolo. Nuevas regresiones de ciclo de vida y foco seguro de actividad y de preferencias (códigos de color, protección de contraste, valores inválidos, reinicio y persistencia).
- `manage.py check`, `makemigrations --check --dry-run` y `pip check`: sin incidencias. No hay cambios de esquema.
- Navegador Chromium integrado: login estudiante/docente, menú por rol, catálogo, inicio/detención manual de la actividad de contador, Escape desde iframe devolviendo foco, configuración con Escape/retorno y navegación docente.
- Actividad HTML de ordenación: respuesta mediante listas sin arrastre y feedback correcto. Inspección de campos sin etiquetas ausentes e IDs únicos en la muestra.
- Vista a 320 px: texto 200/300 %, OpenDyslexic y espaciado ampliado; sin desbordamiento horizontal en inicio/panel y formulario de subida. En la muestra de subida: viewport 320, documento 305 y main 209 px, scrollWidth igual al ancho del main.
- Lectura de colores computados de nodos de texto visibles, excluyendo componentes deshabilitados: muestra de subida original/oscura mínimo 7,057:1; actividad de ordenación oscura 8,354:1 y alto contraste 10,572:1. Se detectó y corrigió el enlace de sección activa con 3,014:1 sobre negro. La medición es una muestra local, no un informe WAVE/TAW ni un puntaje global.
- Códigos de color escritos por teclado: color ilegible sustituido por negro/blanco, código inválido marcado con aria-invalid y sugerencia de formato; Restablecer limpia el error. Sin errores nuevos de consola en esta comprobación.
- Login incorrecto: foco en resumen, contraseña sin retener en el HTML devuelto y mensaje genérico. Un error global de credenciales no se asigna falsamente a un campo específico.
- El contador conserva el aviso previo de PWA bloqueada por el iframe aislado; ejecutó el motor y permitió su detención. No se debilitó el sandbox para ocultar el aviso.

## Pendientes para afirmar cumplimiento de todos los requisitos

1. Fuente y revisión de cada paquete Godot convencional, o alternativa equivalente validada: texto accesible, contraste, tamaño, teclado, gestos, movimiento y destellos no se corrigen mediante CSS del contenedor.
2. Lectores reales (por ejemplo NVDA), ayudas de voz, zoom real de navegador y dispositivos físicos; cubrir todas las rutas y estados, incluido administrador, editor e informes. Aumentar fuente no es probar zoom.
3. Ampliar la recuperación previa al POST a los casos pendientes: carga real interrumpida, expiración durante envío, desconexión y cierre/caída del navegador; auditoría de prevención y reversibilidad de todos los envíos.
4. Validación pedagógica del lenguaje y de la equivalencia de las alternativas con el equipo PIE y estudiantes. Revisar idioma/pronunciación del material aportado por docentes.
5. Completar estados/contenidos fuera de las muestras locales axe/html-validate, revisar navegación administrativa con lector y cualquier multimedia futura. Los ejemplos del PDF no autorizan transmitir páginas privadas.

## Aislamiento y limpieza

La cuenta habitual de PostgreSQL no tiene CREATEDB. Se preparó una instancia temporal únicamente con datos ficticios para pruebas y navegador; no se cambió .env, permisos reales, plantillas Godot ni sus hashes. Las nueve migraciones pendientes se aplicaron a la base habitual; las fixtures y auditorías con escrituras se aislaron en la temporal. No se llamó a Gemini ni se enviaron correos. Servidor de revisión, base temporal e imágenes de extracción se retiran al finalizar.

El entorno `.venv-senadis` queda como entorno local de ejecución, excluido de Git; el anterior estaba ligado a un Python inexistente.


Huella SHA-256 del PDF revisado: `5a672a7c35ce3e4f31abf7416ab05bffae03f941af5388c1df81e5007c1adc55`.

## Comprobación posterior con la base local

Ver [pruebas con PostgreSQL local](pruebas-spec06-postgresql-local.md): accesos reales, migraciones pendientes aplicadas, auditoría axe/HTML, 15 escenarios de ampliación, recuperación de sesión y correcciones posteriores; pendientes separados para PIE, dispositivos y control manual de lector/zoom. Esta ejecución no cierra los pendientes de conformidad integral.

La ejecución consolidada y su resumen saneado en `docs/evidencia-spec06-resumen.json` prevalecen sobre los conteos iniciales. No se confunden revisiones incompletas con aprobaciones.

## Cambio posterior del selector de voz · 9 de diciembre de 2026

Se retiró la inserción de bocinas y envoltorios por bloque. El botón lateral activa selección por pulsación o lista nativa; el resaltado no sustituye la semántica del título ni cambia roles/tabindex de los textos. Fuera de selección los enlaces funcionan normalmente. Las exclusiones de cuenta/correo/sesión/ocultos y los valores de campos se conservan. Detener mantiene estable el control lateral mientras el modo está activo; Escape devuelve el foco.

Pasaron 29 regresiones DOM en el navegador integrado con síntesis simulada (cancelación, cola antigua, idioma/volumen, privacidad, enlaces, controles, contenido dinámico y ausencia de síntesis), tres pruebas Django sin base sobre estructura/grupos y suites JS de preferencias, accesibilidad y apoyos. En la aplicación real se comprobó estudiante/docente, lectura al pulsar, lista/teclado, enlaces dentro de párrafos sin navegar durante selección, salida con Escape y volumen cero. En muestras a 320 px, texto 300 % con OpenDyslexic/espaciado/alto contraste y texto 50 %, scrollWidth=305; controles del selector de al menos 44 px. Se corrigieron espaciados que causaban desbordamiento al reservar el lateral.

Las 198 auditorías axe y 38 respuestas HTML citadas arriba corresponden a la revisión anterior; no se presentan como una repetición íntegra con este nuevo selector. Las comprobaciones nuevas no acreditan lector real, zoom real o pronunciación. La revisión del equipo PIE y de dispositivos externos sigue pendiente.
