# Validación de la SPEC 04 — 7 de diciembre de 2026

Actualización al integrar la SPEC 05: se comprobó el editor con OpenDyslexic
cargada, texto al 200 % mediante el panel (raíz de 32 píxeles), paleta oscura,
guardado de revisión 1 a 2 y persistencia al pasar a la previsualización. En
anchura emulada de 390 píxeles el documento midió 375, sin controles del editor
fuera del ancho visible o sin etiqueta. La lectura de consigna respeta volumen
cero con las versiones actualizadas de los recursos JavaScript. La ampliación
de texto no verifica el zoom del navegador. Se conservan los límites de lectores
de pantalla, usabilidad, Canvas y dispositivos físicos descritos abajo.

La implementación funcional y la documentación llegan hasta el paso 33. La
revisión del paso 32 es parcial: falta una sesión con lector de pantalla real,
ampliación confirmada y dispositivos físicos. La SPEC conserva el estado
**Aprobado** y no se declara conformidad WCAG ni validación pedagógica completa.

## Comprobaciones automatizadas

- **472 pruebas completas correctas en PostgreSQL**, incluidas 17 nuevas de los
  pasos 30–31 y del mantenimiento entre solicitudes. La pasada anterior confirmó
  471 antes del último ajuste del trabajador. Los modelos no cambiaron.
- `manage.py check` y `makemigrations --check --dry-run`: correctos, sin migraciones nuevas.
- Pruebas JavaScript de apoyos/voz/alternancia, editor y ejecución: correctas.
- Pruebas previas de la SPEC continúan incluidas: permisos, CSRF, cuotas,
  concurrencia, respuesta tardía, revisión, publicación, eventos y cierre.
- Retención: límite exacto, ejecuciones abiertas/abandonadas, evidencia antigua
  en un informe más reciente, conservación de datos vigentes, cascadas, rollback,
  doble limpieza, modo de consulta y limpieza durante una respuesta del proveedor.
- El reloj y las bases de prueba controlan la caducidad. En la base de desarrollo
  se ejecutó únicamente `purge_learning_data --dry-run`: cero registros vencidos.

## Recorrido manual en el navegador integrado

Se usaron cuentas, originales DOCX, borradores y publicaciones ficticias
temporales. Los informes se generaron con el proveedor simulado, sin llamadas
reales a Gemini. Las dos fixtures y sus archivos y sesiones se retiraron después.

| Superficie | Comprobación | Resultado observado |
| --- | --- | --- |
| Inicio docente | Accesos a adaptación, catálogo y resultados | Enlaces habilitados |
| Editor | Etiquetas, grupo de apoyos y ejercicios en el árbol de accesibilidad | Controles con nombre; grupos con leyenda |
| Editor | Tab desde el título y guardado con Enter | Foco en descripción; guardado de revisión 1 a 2 |
| Editor | Título con etiquetas HTML, envío y recuperación | Rechazo sin guardar; foco en el resumen de errores; contenido conservado |
| HTML: elegir | Espacio, Tab y Enter | Selección y respuesta correcta |
| HTML: relacionar/clasificar | Flechas, Tab y Enter | Dos respuestas correctas mediante selectores etiquetados |
| HTML: ordenar | Bajar/Subir con Enter y comprobar | Cambia la posición, conserva foco y anuncia el movimiento; respuesta correcta sin arrastre |
| Historial | Encabezados, listas de definición y enlace al informe con Enter | Dos ejecuciones distinguibles y acceso al informe |
| Informe | Referencias de evidencia y revisión con Espacio/Tab/Enter | Referencias existentes; estado cambia de pendiente de revisión a revisado |
| Móvil emulado | Editor, HTML e informe a 320 × 720; editor/historial a 390 × 844 | Ancho de documento 305 y 375 respectivamente, con scrollbar; sin desbordamiento horizontal |
| Contraste muestreado | Colores calculados de texto, etiquetas, enlaces y controles del editor | Mínimo observado 6,36:1; botón 8,35:1. No cubre cada estado/componente de la plataforma |

El ejercicio actual se identifica con `aria-current="step"`. Las opciones de
respuesta única y los apoyos usan agrupaciones con leyenda. Los avisos de errores
del editor, del modo HTML y del informe tienen destino de foco; las pistas,
retroalimentación y estados conservan anuncios mediante regiones vivas.

Se observaron contornos de foco en los controles usados. No se midió su contraste
en todos los estados, ni se ejecutó una auditoría automática con puntaje.
Se intentó el atajo de ampliación del navegador integrado, pero no cambió el ancho
CSS ni la relación de píxeles: **no se acredita una prueba de zoom al 200 %**.
La emulación de anchura no equivale a un dispositivo móvil físico o a ampliación.

## Godot / Canvas, comprobación independiente

En escritorio de 1280 × 900 se cargó la clasificación en el iframe aislado.
Después de enfocar el Canvas, Enter/Flecha abajo/Enter/Tab/Enter seleccionó
«Animales» para «Oveja» y mostró retroalimentación correcta, también en la página
contenedora. Se conserva `sandbox="allow-scripts allow-pointer-lock"`, sin
`allow-same-origin`. El HTML continúa siendo la opción inicial.

El árbol de accesibilidad expuso el Canvas como imagen y no los controles
internos observados visualmente. Esa interacción por teclado **no acredita uso
con lector de pantalla dentro de Godot**. Se mantiene la alternativa HTML
semántica. No se repitieron aquí los cuatro formatos dentro de Godot: existe
el registro previo de noviembre. Se probó el ajuste del iframe a una anchura
emulada de 390 píxeles; no se acredita legibilidad, interacción táctil o fluidez
en teléfonos de gama media-baja ni en Safari/Firefox/Android/iOS.

La publicación de prueba detectó la ausencia local de `index.wasm`. Se restauró
desde `private/toolchain/godot/web_nothreads_release.zip` y su SHA-256 coincidió
exactamente con `templates.json`. No se cambiaron el registro ni la exportación
1.0.2 y no se omitió ninguna validación. No se recompiló Godot en este incremento.

## Comprobaciones externas pendientes

1. Lectura efectiva con NVDA/Narrador u otro lector: navegación por encabezados,
   nombres y grupos, asociación de errores, anuncios dinámicos y salida del iframe.
   El árbol inspeccionado aquí aporta evidencia semántica y no sustituye esa sesión.
2. Zoom al 200 %, ampliación de texto, contraste de estados completos, alto contraste
   del sistema, móvil físico y navegación por teclado completa en otros navegadores.
3. Usabilidad y rúbrica con profesionales PIE y estudiantes bajo el modelo de
   autorización que acuerde la institución. La revisión técnica ficticia no valida
   el contenido curricular ni demuestra autonomía o mejora de aprendizaje.
4. Pruebas reales de Gemini en otros formatos y análisis; solo está confirmada una
   clasificación ficticia con `gemini-3.5-flash`. El uso con menores o datos reales,
   las condiciones del proveedor y la política institucional siguen pendientes.
5. Despliegue y supervisión persistente del trabajador/limpieza, recuperación,
   carga y registros de infraestructura. Los comandos disponibles no constituyen
   evidencia de una instalación operativa en producción.
