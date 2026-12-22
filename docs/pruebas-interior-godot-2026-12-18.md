# Pruebas del interior de Godot

Seguimiento técnico solicitado tras las [pruebas con Narrador](pruebas-narrador-2026-12-18.md). La exportación final es **1.1.13**, sobre Godot **4.7.2 estable**. Sin commit ni push.

## Entorno y método

Se utilizó el motor real mediante pruebas nativas sin interfaz y su exportación WebAssembly en el navegador integrado Chromium. Edge no estaba disponible para esta pasada; la comprobación previa de Escape y Narrador en Edge queda registrada por separado. Se usaron tres cuentas ficticias verificadas, la base independiente `qa_inside18_20261218` y originales ficticios. Gemini estuvo deshabilitado y el correo se dirigió a archivos locales.

La revisión del navegador utilizó teclado real sobre el Canvas, capturas y los mensajes del servidor. Se comprobaron el tamaño habitual y anchuras emuladas de 320, 390 y 768 px; no equivalen a teléfonos o tabletas físicas. El tamaño interior disponible para el juego fue menor que el de la página debido a sus márgenes y herramientas laterales.

## Errores reproducidos y correcciones

| Problema | Corrección y comprobación |
| --- | --- |
| El diseño fijo de 960 × 680 reducía el texto y dejaba bandas; también se observó un Canvas mayor que su iframe. | Se deshabilitó el estiramiento del diseño fijo y se entrega al puente el tamaño interior real del marco. La política de redimensionado es controlada por la página. Se comprobaron Canvas y marco coincidentes y continuidad de la selección al cambiar de tamaño. |
| Filas horizontales y mínimos de anchura recortaban elementos. | Filas verticales, etiquetas/botones con ajuste de líneas e imágenes y fichas sin mínimo horizontal fijo. Se probaron recuadros nativos de 320 y 200 px, además del navegador estrecho. |
| La figura ampliada no conservaba tema/tamaño, podía superar el recuadro y no se recorría con teclado. | Diálogo acotado, tema heredado, representación ampliada, área desplazable y botón «Cerrar». Flechas, AvPág, RePág, Inicio y Fin permiten recorrerla; cerrar devuelve el foco al botón que la abrió. Se comprobó una secuencia larga hasta su final a 320 px. |
| Ordenar podía comenzar o detener Tab en movimientos deshabilitados. | El foco inicial busca un control habilitado y los movimientos imposibles quedan fuera de la tabulación. Se ordenó 2, 3, 1 hasta 1, 2, 3 con teclado, conservando el foco tras cada movimiento. |
| Comprobar sin elegir no daba explicación; los avisos de varias líneas podían verse parcialmente. | Se muestra una orientación sin enviar respuesta. El desplazamiento espera al cálculo de altura de los contenedores y muestra el aviso completo. Se verificó en el navegador a 390 px. |
| Una imagen no disponible podía imponer una línea demasiado ancha. | El mensaje de reserva también ajusta líneas. La prueba nativa distingue PNG con hash válido de otro con hash incorrecto y comprueba la anchura. |

El contenedor actualiza su recurso JavaScript con una versión de caché nueva. El nuevo mensaje `viewport` exige ventana padre, protocolo, nonce y dimensiones enteras acotadas; no se transforma en contenido educativo ni en una respuesta. Se conservan la evaluación en el servidor, CSRF, los límites de archivos y `sandbox="allow-scripts allow-pointer-lock"`.

La política anterior adaptaba el Canvas a la ventana del navegador. La nueva utiliza el modo de tamaño controlado descrito en la [referencia oficial de exportación web de Godot](https://docs.godotengine.org/en/latest/tutorials/platform/web/html5_shell_classref.html#canvasresizepolicy). El ajuste del diseño sigue la distinción entre estiramiento y tamaño real de la [documentación de resoluciones](https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html).

## Recorrido comprobado

| Formato | Prueba dentro del Canvas |
| --- | --- |
| Relacionar | Elegir 3 para un grupo de dos produjo retroalimentación de reintento; 2 y la correspondencia del grupo de tres produjeron acierto. Se repitieron ambas correspondencias en 1.1.13. |
| Clasificar | Círculo en Círculos fue correcto; cuadrado en Círculos fue incorrecto y en Cuadrados correcto. Se repitieron ambas clasificaciones en 1.1.13. |
| Elegir | En la secuencia 2, 4, 6, elegir 6 fue incorrecto y 8 correcto. En 1.1.13 se comprobó selección vacía, elección correcta, cambio de tamaño sin perder selección y ampliación de la secuencia con teclado. |
| Ordenar | Se comprobó una secuencia incorrecta y después se movieron los elementos hasta 1, 2, 3. La secuencia correcta se repitió en 1.1.13 sin detenerse en botones deshabilitados. |

En las pruebas finales de elegir y ordenar, Escape devolvió el foco a «Usar controles de la página»; activarlo detuvo el iframe y recuperó el formulario HTML. Se observaron los resultados dentro del juego y en la página. La consulta final de errores de consola no devolvió entradas.

## Validación automática

- El build ejecutó las cuatro escenas y sus señales, posiciones/secuencias gráficas y `test_layout.gd` con **cero fallos**, e importó correctamente los cuatro ZIP reales de la versión 1.1.13. Una prueba de imágenes se ajustó para inspeccionar la representación concreta y excluir texturas internas de los controles del motor.
- Pasaron **38 pruebas Django** enfocadas de paquetes adaptables, contrato visual, publicación y respuestas. La base automática se eliminó al finalizar. No se repitió la suite completa de 700 pruebas; esa pasada corresponde al bloque 7 anterior.
- Pasaron los **18 archivos de pruebas JavaScript** y las **23 comprobaciones del protocolo**. Cubren el puente, rechazo de ventana/nonce/dimensiones inválidas, tamaño de píxeles, alternancia de motor, lectura y actualización de tamaño, además de las regresiones existentes de sesión, ayudas y formularios.

## Alcance de la corrección

Las nuevas generaciones seleccionan la exportación corregida con o sin figuras. Los registros y archivos anteriores permanecen inmutables. **Una actividad publicada con una versión antigua conserva esa versión**; requiere una nueva copia, revisión humana y publicación para adoptar los cambios. No se migraron ni republicaron actividades de la base habitual.

Esta pasada verifica interacción visual y por teclado. La exportación web sigue exponiendo un Canvas sin los nombres semánticos de sus controles internos al lector de pantalla. La [referencia de DisplayServer](https://docs.godotengine.org/en/latest/classes/class_displayserver.html) enumera el soporte de lector de pantalla para Linux, macOS y Windows, sin incluir Web. Por eso el modo HTML se mantiene como opción inicial y se indica expresamente su uso con lector de pantalla. No se presenta una opción de AccessKit como solución al Canvas web.

Quedan dispositivos físicos y tacto, otros navegadores/lectores, paquetes de Godot ajenos a estas plantillas y validación con personas usuarias y el equipo PIE. Esta evidencia no acredita conformidad integral WCAG ni aprobación pedagógica.

## Integridad y cierre

La base temporal terminó con **18 respuestas**: dos de preparación y 16 enviadas desde los controles del Canvas. El servidor guardó 13 resultados correctos y cinco incorrectos, cero pistas y tres cuentas ficticias. Los intentos sin selección no añadieron eventos. Los originales conservaron sus hashes y Gemini permaneció deshabilitado.

Se restauró la anchura habitual del navegador, se cerró la pestaña creada para QA y se detuvo el servidor del puerto 8001. Se retiraron exclusivamente la base temporal y su directorio de archivos, comprobando también la ausencia de la base automática y de los puertos QA 8001/8002. La evidencia sin cookies queda en `private/qa-inside18-20261218-evidence.json`. No se cambiaron cuentas ni materiales de la base habitual ni se enviaron correos.

Las comprobaciones de Django y sincronización de migraciones terminaron sin errores ni cambios pendientes.
