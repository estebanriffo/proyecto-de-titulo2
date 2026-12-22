# Bloque 4 — Accesibilidad e interfaz

Fecha: 17 de diciembre de 2026. El usuario confirmó que este bloque corresponde a accesibilidad e interfaz. Se conservaron los cambios locales previos y la identidad visual de la plataforma. Sin commit, push ni merge.

## Entorno

Se preparó PostgreSQL en `qa_block4_20261217`, con tres cuentas ficticias verificadas, cuatro actividades publicadas solo en QA, un borrador editable, un curso, progreso e informe simulado. El navegador integrado utilizó `localhost:8001`. La suite automática empleó `test_qa_block4_20261217`, separada del recorrido interactivo y de la base habitual.

Gemini quedó deshabilitado y el correo se configuró localmente. La interpretación de la fixture utilizó un simulador explícito; no se enviaron correos ni datos al proveedor. No se modificaron preferencias, contraseñas, roles ni marcas de tutorial de las cuentas habituales.

## Correcciones

1. **Error de Soporte con puntuación duplicada.** La respuesta de validación mostraba `Tu mensaje:: Este campo es requerido.` porque concatenaba otro separador a la etiqueta que ya terminaba en dos puntos. Ahora normaliza los espacios y el separador final. Conserva el nombre del campo, la asociación entre ayuda/error y control, el foco en el resumen y el contenido del formulario. Se versionó el recurso JavaScript para que el navegador cargue la corrección en lugar de conservar la copia anterior.
2. **Acciones de curso sin contexto en su nombre accesible.** Los botones repetidos `Retirar alumno` y `Retirar actividad` ahora incorporan, respectivamente, el correo del alumno y el título de la actividad en su nombre accesible. El texto visible se conserva y forma parte del nombre, facilitando su identificación por lector o control por voz. No se cambiaron confirmaciones, permisos ni el efecto de las acciones.

Se reprodujo el error de Soporte en el navegador y en una prueba JavaScript antes de corregirlo. La nueva prueba `support/tests/contact.test.cjs` ejecuta el controlador de envío con una respuesta de validación y comprueba texto del aviso, enlace, alerta, foco, `aria-invalid`, conservación de ayuda y contenido, recuperación del botón y una sola solicitud. Incluye etiquetas con y sin separador final.

## Comprobaciones interactivas

| Recorrido | Evidencia observada |
| --- | --- |
| Inicio de sesión | Etiquetas de correo/contraseña, botón para mostrar la contraseña y navegación por rol. Se usaron exclusivamente credenciales ficticias ya creadas para QA. |
| Bienvenida y tutorial | Aviso de bienvenida en ambas cuentas ficticias; Escape lo cierra y devuelve el foco al sombrero. La guía del curso abre su contenido y cierra con Escape. |
| Salto al contenido | Activar el enlace mediante Enter enfocó `main#contenido`; Tab avanzó al enlace de regreso del curso y su contorno de foco era visible. |
| Preferencias | Cambio mediante teclado del tamaño, OpenDyslexic, espaciado, alto contraste y reducción de movimiento; cierre con Listo y retorno al botón de Configuración. Se restablecieron los valores al terminar. |
| Lectura | La lista nativa de bloques permite elegir texto por teclado; Escuchar texto mostró el estado de lectura y Escape detuvo la selección y devolvió el foco a la bocina. Esto acredita el control y sus estados, no pronunciación ni inteligibilidad del audio. |
| Soporte inválido | Con tema elegido y mensaje compuesto solo por espacios, el servidor devolvió un error. El resumen recibió foco; Enter en su enlace enfocó el campo, marcado como inválido y asociado con su ayuda y su error. Tras la corrección el aviso contiene un solo separador. No se envió ningún correo. |
| Curso | El árbol accesible mostró los nombres completos de los botones corregidos, con alumno y actividad identificados. No se ejecutaron las retiradas. |
| Ordenar HTML | Enter en Bajar Paso 1 intercambió las posiciones y devolvió el foco a Bajar Paso 2. Comprobar respuesta mostró la retroalimentación; no fue necesario arrastrar. El contenedor de respuesta tiene `aria-live="polite"`. |
| Figuras HTML | La secuencia expuso nombres de figuras e imágenes. Ampliar figura abrió un diálogo con foco en Cerrar figura; Escape cerró el diálogo y devolvió el foco al botón de ampliación. |
| Godot | Se cargó a petición hasta el estado Actividad preparada. El iframe mantuvo su título y aislamiento. Tab alcanzó el recuadro y el Canvas tenía `tabindex="0"`. Volver a controles HTML retiró el `src`, detuvo el motor y enfocó `show-html`. |

La salida mediante Escape desde el Canvas **no quedó confirmada**: el instrumento no pudo completar la pulsación sobre el Canvas y otra vía no dio una evidencia inequívoca de retorno al botón. No se atribuye ese fallo del instrumento a un defecto demostrado de la app, ni se declara cerrada la prueba. El retorno mediante el botón exterior sí quedó comprobado.

## Pantallas y tamaño

Se guardaron **19 mediciones DOM con ruta y tamaño explícitos**:

- 11 pantallas docentes a 320 × 800 y texto al 300 % (fuente raíz de 48 px), OpenDyslexic, espaciado ampliado y alto contraste: cursos, detalle de curso, resultados, informe, materiales, fuente, preparación, editor, publicación, ayuda y mapa.
- 5 pantallas de alumno a 320 × 800 y texto al 300 %: relacionar, clasificar, elegir con figuras, ordenar y progreso.
- Informe, editor y curso a 390 × 844 y texto al 200 % (32 px). Soporte se comprobó adicionalmente a 390 px con tamaño normal.

En las 19 muestras no se detectaron elementos fuera del ancho disponible, identificadores duplicados ni controles visibles sin etiqueta o nombre accesible según la comprobación DOM utilizada. Todas expusieron un encabezado principal visible. Se excluyeron de ese conteo los elementos ocultos del lector. Una medición inicial del instrumento retenía una referencia a una pestaña anterior; se corrigió el instrumento y se repitieron las mediciones guardadas con la pestaña y la ruta explícitas.

Esto es una muestra de reflujo con preferencias de la plataforma y tamaños emulados; **no equivale a zoom real del navegador ni a un dispositivo físico**. Se inspeccionó visualmente el foco y la presentación del formulario. No se obtuvo un puntaje axe ni se afirma conformidad integral WCAG/SENADIS.

## Verificación y cierre

La pasada inicial pasó 90 pruebas Django relacionadas con accesibilidad, tutoriales, progreso, cursos y soporte. Después de los cambios pasaron **53 pruebas enfocadas**, los **17 archivos JavaScript** (incluido el nuevo de Soporte) y las **23 comprobaciones del protocolo**. Django y `git diff --check` no detectaron problemas. No se repitió la suite completa de backend para este cambio de texto y nombres accesibles; la última pasada completa anterior tenía 681 pruebas correctas. No se modificaron modelos ni migraciones.

Las capturas y mediciones se conservan en `private/qa-block4-20261217-capturas/`. Se restableció el tamaño del navegador, se cerraron las pestañas de QA y se detuvo su servidor. Se verificó la retirada de ambas bases y del directorio de la fixture, conservando el resumen en `private/qa-block4-20261217-evidence.json`. Antes de limpiar se comprobaron los tres usuarios ficticios y el hash del original. Las cuentas y los materiales habituales permanecieron intactos.

Quedan las pruebas con lector de pantalla real, audio escuchado, zoom real, dispositivos físicos, recorrido completo de administración y validación pedagógica/usabilidad con la contraparte. También permanece la comprobación inequívoca de Escape desde Canvas. Este bloque no certifica accesibilidad integral de las actividades Godot.

## Captura de la corrección

![Error de Soporte corregido en pantalla de 390 píxeles](../private/qa-block4-20261217-capturas/soporte-error.jpg)
