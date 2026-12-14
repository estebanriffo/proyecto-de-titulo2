# Revisión de GitHub y pruebas integradas — 12 de diciembre de 2026

## Revisión de GitHub

Repositorio: [estebanriffo/proyecto-de-titulo2](https://github.com/estebanriffo/proyecto-de-titulo2).

Se consultaron las ramas y las solicitudes de integración mediante el conector de GitHub y se actualizaron las referencias con `git fetch origin`. No había solicitudes de integración abiertas.

La novedad era [spec-06-interfaz-requisitos-senadis](https://github.com/estebanriffo/proyecto-de-titulo2/tree/spec-06-interfaz-requisitos-senadis), commit `951ed4c`, con 70 archivos afectados respecto de `76fea75`. Incluye navegación y ayuda compartidas, formularios, preferencias, selector lateral de lectura, control de sesión y carga/descarga de Godot.

La rama remota de SPEC 04 permanecía en `76fea75`. Tras integrar, todas las referencias remotas descargadas eran antecesoras de HEAD o coincidían con él; no quedaron commits de esas ramas pendientes de incorporar.

## Integración local

Rama activa: `codex/spec-06-pistas-docentes-tras-tres-intentos`.

Se respaldaron los 16 archivos locales de pistas en una carpeta privada ignorada por Git y en un stash identificado. Se avanzó la rama hasta `951ed4c` mediante fast-forward y se restauró el trabajo local. README, controlador de actividades y plantilla se combinaron automáticamente sin conflictos.

Se conservaron las dos especificaciones con número 06 y nombres distintos:

- [Interfaz y requisitos SENADIS](../specs/06-interfaz-requisitos-senadis.md), incorporada desde GitHub.
- [Pistas docentes tras tres intentos](../specs/06-pistas-docentes-tras-tres-intentos.md), desarrollada localmente.

Para distinguirlas, utilizar su nombre completo. No se renumeró el historial del trabajo remoto ni el documento aprobado localmente.

No se modificó `.env`, no se incluyó `.vscode`, no se crearon commits de los cambios locales ni se subió nada a GitHub. Se mantiene el respaldo privado y el stash de seguridad.

## Problema encontrado y corregido

La prueba manual detectó que «Generar adaptación» y «Generar prueba simulada» no arrancaban después de la comprobación de sesión. La guardia marcaba el formulario con `aria-busy=true` y el generador interpretaba esa marca como una generación ya iniciada.

La guardia ahora libera únicamente su propia marca antes de entregar el envío al controlador del formulario y conserva el estado ocupado que ese controlador establezca. Mientras está ocupado se rechazan envíos repetidos. La renovación CSRF y la protección frente a una cuenta diferente se conservan.

Se añadió `adaptations/tests/generation.test.cjs`, que ejecuta juntos los scripts reales de sesión y generación. La prueba falló antes de corregir el problema y pasó después. Comprueba envío simulado, CSRF renovado, una única petición en curso y enlace a la propuesta sin redirección automática. Se actualizaron las versiones del recurso en la plantilla general y administrativa.

También se ajustó la prueba del reproductor de pistas al comportamiento incorporado desde GitHub: volver a HTML descarga el iframe de Godot, conservando los eventos y el estado de pistas en el servidor. Se actualizó la versión del controlador compartido para evitar recursos antiguos en caché.

## Pruebas automáticas

- **518 pruebas Django correctas en PostgreSQL local**, ejecutadas antes y después de la corrección de integración. La pasada final terminó en 142,646 segundos y destruyó su base temporal.
- Nueve suites JavaScript: preferencias, accesibilidad, guardia de sesión, puente de audio, apoyos/voz, editor, generación con sesión, reproductor y pistas.
- **23 casos del protocolo** de mensajes entre contenedor e iframe.
- **29 comprobaciones DOM** del selector lateral, ejecutadas en el navegador integrado con síntesis de voz simulada.
- `manage.py check`, `pip check` y `git diff --check` correctos.
- `makemigrations --check --dry-run`: sin cambios. `showmigrations --plan`: todas las migraciones locales aplicadas; no se aplicó ninguna migración durante esta integración.
- `purge_learning_data --dry-run`: cero datos vencidos; consulta sin eliminación de datos de uso habitual.

## Recorridos en la aplicación real

Servidor temporal en `127.0.0.1:8002`, con Gemini desactivado y correo en memoria. Se usaron exclusivamente cuentas y materiales ficticios creados para esta auditoría.

| Recorrido | Resultado observado |
| --- | --- |
| Visitante | Inicio de sesión, ayuda y mapa del sitio disponibles. |
| Alumno | Acceso correcto y catálogo con las cuatro actividades asignadas. Gestión docente rechazada con pantalla 403. |
| Cuatro formatos HTML | Elegir, relacionar, clasificar y ordenar enviados y finalizados correctamente. En ordenar se probaron Subir/Bajar con teclado antes de responder. |
| Pistas | Ocultas antes del tercer error, desbloqueadas en el tercero, consultadas y recuperadas tras recargar. |
| Godot real | Carga a petición y respuesta de elegir por teclado. Escape devolvió el foco a HTML; volver a HTML retiró `src` del iframe. Un error Godot y dos HTML desbloquearon la misma ayuda. |
| Lectura integrada | El selector lateral incluyó la pista cargada dinámicamente. Volumen cero evitó la reproducción y Escape cerró la selección devolviendo el foco. |
| Preferencias | OpenDyslexic, alto contraste, espaciado y texto al 300 % en viewport de 320 píxeles: ancho de contenido 305, sin desbordamiento horizontal en la muestra. No equivale a zoom real del navegador. |
| Borrador docente | Edición de título y guardado de revisión 1 a 2. |
| Pérdida de sesión | Cierre de sesión desde otra pestaña; el guardado quedó bloqueado y el texto conservado. Reautenticación con la misma cuenta permitió guardar con CSRF nuevo. |
| Publicación | Carga de PNG, asignación exclusiva al alumno ficticio, portada privada visible, revisión de apoyos en previsualización y publicación confirmada. |
| Material Word | Carga de DOCX y extracción del texto ficticio. Generación simulada después de la corrección; apareció «Abrir la propuesta generada» y se abrió la previsualización. |
| Resultados | Historial con las ejecuciones e informes. Un informe se procesó con `SimulatedLearningProvider` y mostró 1 acierto, 3 errores y 1 pista, coincidentes con la ejecución de referencia. Revisión docente persistida como `reviewed`. |
| Administrador | Acceso al panel y listado de usuarios, enlaces de ayuda y cierre de sesión. No se modificaron cuentas existentes. |

La comprobación final de la fixture contó 5 ejecuciones, 13 eventos, 1 pista y 4 informes; incluyó 2 fuentes, 6 adaptaciones y 5 actividades. Se confirmó por base de datos que el informe estaba revisado y la copia publicada antes de retirarlos.

## Limpieza y límites

Se retiraron las tres cuentas ficticias y exclusivamente sus sesiones, fuentes, archivos, borradores, publicaciones, ejecuciones, solicitudes e informes. Los directorios y originales se verificaron dentro de sus raíces de almacenamiento antes de eliminarlos. Se detuvieron los servidores temporales de los puertos 8001 y 8002 y se cerraron las pestañas de prueba.

No se enviaron correos reales ni se llamó a Gemini u otro proveedor externo. El modo simulado comprueba el flujo de integración; no demuestra calidad de una adaptación ni de un análisis generados por un modelo real.

Esta revisión no acredita conformidad integral SENADIS/WCAG, pruebas con lectores de pantalla reales, zoom real, dispositivos físicos ni validación con el equipo PIE. Tampoco es una prueba de carga, disponibilidad, recuperación o despliegue de producción. Los pendientes de accesibilidad anteriores siguen en la matriz de SENADIS.

## Actualización posterior: rama del tutorial

Por nueva solicitud del usuario se descargó e integró `origin/spec-07-tutorial`, commit `1be5c33`, mediante fast-forward desde `951ed4c`. La rama activa continúa siendo `codex/spec-06-pistas-docentes-tras-tres-intentos`. Se respaldaron los 22 archivos locales pendientes en una carpeta privada y un stash antes de restaurarlos sobre el tutorial.

Los dos conflictos de restauración se resolvieron conservando ambas secciones de README y, en la plantilla base, los recursos nuevos de tutorial/lectura junto a `session-guard.js?v=3`, que incluye la corrección de generación. No quedan archivos en conflicto ni se crearon commits locales.

Se aplicó `accounts.0004_user_tutorial_intro_seen` correctamente y no hay migraciones pendientes. No se reinició manualmente ninguna marca existente del aviso ni se accedió a una página educativa con la cuenta docente: su comprobación queda reservada al usuario.

Pasaron **544 pruebas completas PostgreSQL** en 153,968 segundos y las once suites JavaScript: tutorial, introducción, preferencias, accesibilidad, sesión, audio, apoyos, editor, generación, ejecución y pistas. Django no detectó problemas y el diff no presenta errores de formato.

Se reinició la plataforma en `127.0.0.1:8000` y se confirmó HTTP 200 de la página de acceso mediante una solicitud sin cookies. El servidor queda disponible para las pruebas del usuario. La primera comprobación HTTP desde la ejecución restringida agotó su espera; la repetición con acceso ampliado respondió correctamente. No se enviaron correos ni se llamó a Gemini durante esta integración. No se modificó `.env`, no se subió código a GitHub y se conservaron los respaldos.
