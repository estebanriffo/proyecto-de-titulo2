# Narrador sobre el diseño final — cierre de esta pasada

El 22 de diciembre de 2026 el usuario autorizó continuar las pruebas y confirmó que estaba en el PC y podía escuchar. Esta sesión complementa la [auditoría técnica del diseño final](auditoria-diseno-final-2026-12-22.md). No se trasladan a esta pasada las confirmaciones de escucha de las pruebas anteriores.

## Entorno y método

Narrador de Windows iniciado para esta revisión y su bienvenida minimizada. Se utiliza una ventana de Edge y la copia aislada del puerto 8002, con cuentas ficticias. Gemini está deshabilitado y el transporte de correo es local. El volumen y el silencio del sistema no se modificaron. No se guardaron contraseñas en el navegador.

Los nombres y relaciones observados en la interfaz no se consideran confirmaciones de audio. Cada caso necesita la respuesta de escucha del usuario. No hay aprobación pedagógica ni prueba con estudiantes reales.

## Registro

| Caso | Comprobación técnica | Escucha del usuario |
| --- | --- | --- |
| Figura de dos fichas | Edge expone «Ampliar figura: Grupo de 2 fichas.». Se abrió el diálogo «Figura ampliada», con cierre y descripción de dos fichas. Escape cerró el diálogo y el foco visible regresó al botón de ampliación. | Confirmado por el usuario: «si se escucho la cantidad de dos fichas». |
| Otras cantidades de las figuras | No se amplió la muestra audible a las otras cantidades. | No confirmadas en esta pasada. |
| Configuración | Se abrió «Configuración» como diálogo, con foco en «Cerrar configuración». Tab alcanzó el cuadro combinado «Fuente de texto», con valor «Fuente de la página». Escape cerró el diálogo y el foco visible volvió a Configuración. No se cambiaron preferencias ni volumen. | Confirmado por el usuario junto con Soporte: «si se escucharon bien las dos pruebas». |
| Errores de Soporte | Se eligió «Problema técnico» y se introdujeron solo espacios. Tab pasó del mensaje al adjunto opcional y a «Enviar mensaje». Enter produjo el resumen «Revisa el formulario» con «Tu mensaje: Este campo es requerido.». Tab y Enter sobre el enlace enfocaron el mensaje inválido. No se envió un mensaje válido ni se adjuntó archivo. | Confirmado por el usuario junto con Configuración: «si se escucharon bien las dos pruebas». |
| Editor docente | Los seis pasos se expusieron como navegación. Se activó «Ver vista previa sin perder los cambios»; el foco llegó a «Así lo verá el alumno». Tab y Enter sobre el regreso enfocaron «Propuesta editable». No se editaron ni guardaron campos. | Confirmado: «Sí, identificó ambos apartados y el regreso». La confirmación corresponde a esos saltos, no a una lectura de todos los campos. |
| Resultados docentes | Se abrió «Ver intentos y apoyos» de la práctica finalizada con una de dos unidades respondidas. Se inició la lectura de Narrador desde el cursor. Las métricas expusieron etiquetas y valores, incluidos intentos correctos e incorrectos. | Confirmado: «Sí, se entendieron las etiquetas y sus valores». |
| Informe docente | Se conservó «Pendiente de revisión». Se recorrieron «Resultados registrados» e «Interpretación propuesta por IA» mediante sus enlaces y Shift+Tab/Enter. El contenido era simulado y no se marcó como revisado. | Confirmado: «Sí, se distinguieron el estado y las secciones». |
| Administración | Se inspeccionaron el listado, la etiqueta «Buscar» y las celdas «Sí». Se preparó el término `student`, pero la búsqueda final y el formulario de permisos no se completaron antes del cierre solicitado. | Sin confirmación audible independiente; no se da por aprobada esta parte. |

## Corrección encontrada

Se reprodujo un conflicto de colores en la navegación administrativa: el diseño común daba fondo claro a los enlaces, pero las reglas de Django mantenían texto blanco en el encabezado y en la sección activa del menú lateral. Los nombres seguían presentes para Narrador, aunque las etiquetas casi no se veían.

`view-system.css` conserva ahora juntos el fondo, texto y borde de esos enlaces mediante selectores que prevalecen sobre las reglas nativas. Se versionó la referencia al recurso como `v=3` en la base general y administrativa. Se comprobó en Edge el encabezado con temas claro y oscuro y la sección activa del menú lateral con tema claro. El modo automático original quedó restaurado. No cambiaron rutas ni permisos.

## Pruebas y rectificación de evidencia automática

Después del ajuste final pasaron **10 pruebas Django/PostgreSQL de accesibilidad**, en 2,573 segundos. Django y `git diff --check` resultaron correctos. No se repitió la suite completa de backend; el cambio es de presentación y caché del recurso.

La revisión de los informes de Lighthouse encontró un límite omitido en el resumen anterior: **26 de las 30 mediciones iniciales**, todas las autenticadas, tenían avisos de carga incompleta. También los ocho reintentos y los tres nuevos reportes administrativos. Aunque el puntaje reportado fue 100/100, **no se acepta como cierre automático completo**. Las cuatro rutas públicas iniciales no tenían ese aviso. Se rectificaron el informe, el resumen JSON y README; el ejecutor privado marca ahora las mediciones con avisos como incompletas y termina con error. Falta resolver la carga y repetir las 26 rutas autenticadas; no se atribuye una causa técnica aún no comprobada.

Esto no invalida las seis confirmaciones de escucha del usuario ni las observaciones manuales de foco y redistribución. Los comandos de lectura de Narrador se contrastaron con la [referencia oficial de Microsoft](https://support.microsoft.com/en-us/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures). No se utilizó síntesis de la app como sustituto de Narrador.

## Integridad y alcance del cierre

Se verificaron tres cuentas ficticias con sus roles originales, tres ejecuciones y tres eventos, cero mensajes de Soporte y las dos solicitudes de proveedor previas. El borrador permaneció en revisión 1 y `draft`; el informe simulado permaneció en `draft`, sin revisión humana registrada. Los originales coincidieron con sus hashes. No hubo correo externo, llamadas reales a Gemini, cambios de `.env`, credenciales, roles reales, commit ni push.

La pasada se cierra a solicitud del usuario con **seis casos audibles confirmados** y la corrección visual administrativa comprobada. La última escucha de administración, dispositivos físicos y validación docente/PIE siguen pendientes. La repetición automática se completó posteriormente: las [26 nuevas mediciones](auditoria-autenticada-26-2026-12-22.md) terminaron con carga completa y 100/100. No se declara conformidad integral WCAG ni lectura del interior del Canvas/WASM.

En el inventario final Narrador ya no estaba activo. Se conservó el estado de las ventanas del usuario y la copia privada de QA para repetir la parte pendiente; no se inició otra escucha ni se retiraron datos de la fixture.

Evidencia: [resumen de Narrador y verificación de integridad](evidencia-narrador-diseno-final-resumen.json).
