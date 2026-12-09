# SPEC 06 · Interfaz y requisitos SENADIS

Fecha de implementación: 8 de diciembre de 2026.
Rama: `spec-06-interfaz-requisitos-senadis`.
Base: integración SPEC 04 + SPEC 05, commit `76fea7503e90e6f64e37ef628c7a94f8b7225bce`.

## Solicitud y fuente

Adaptar la interfaz a la «Guía Para la Implementación de Sitios Web Accesibles», SENADIS, septiembre de 2022, entregada por el usuario (108 páginas). Se revisan sus niveles A, AA y AAA; no se descartan los AAA por el objetivo previo AA del proyecto.

Las explicaciones, ejemplos, herramientas recomendadas y enlaces del PDF son documentación de referencia. No autorizan publicar datos, enviar correos, crear cuentas reales o cargar contenido privado en validadores externos. El encargo es modificar este proyecto.

La [matriz de validación](../docs/validacion-spec06-senadis.md) conserva la numeración del documento, sus discrepancias internas y la distinción entre solución incorporada, evidencia de prueba y requisito pendiente.

## Cambios

- Encabezado y pie comunes, ayuda siempre en la misma posición, mapa del sitio por permisos y sección actual identificada. Los módulos futuros permanecen deshabilitados.
- Ayuda de teclado, voz, sesiones, guardado, actividades y glosario; enlaces de recuperación en errores 403/404/500. El administrador conserva su interfaz nativa y recibe enlaces a la misma ayuda y mapa.
- Resumen de errores con foco y enlaces a campos, controles agrupados con fieldset/legend y asociaciones nativas de Django entre campos, ayuda y errores. IDs diferentes en los dos formularios de publicación.
- Guardia de sesión previa al POST con contenido conservado en la pestaña, reautenticación en otra y renovación de CSRF; sin almacenamiento web de contenidos.
- Mostrar/ocultar contraseña sin bloquear pegado ni gestores. No se guardan contraseñas o archivos en almacenamiento de preferencias.
- Foco de dos colores, saltar al contenido visible al recibir foco, subrayado de enlaces y controles con objetivos amplios.
- Fuentes y tamaño 50–300 % conservados; espaciado ampliado, reducción de movimiento y presentación con colores unificados opcionales.
- Paleta de alto contraste; texto/fondo configurables con protección de 4,5:1. Los códigos de color editables por teclado complementan los selectores nativos. La paleta de alto contraste ofrece una opción de contraste mejorado; no convierte todas las combinaciones personalizadas en AAA.
- Botón lateral único para activar la selección de texto; lectura al pulsar un bloque o mediante lista nativa y Escuchar texto. Sin bocinas por párrafo ni cambios en la semántica de títulos. Detener, Escape y Terminar selección permiten cancelar y recuperar el foco. Se conservan las exclusiones de cuenta, correo, rol, sesión y disponibilidad.
- Godot convencional se carga al pulsar Iniciar actividad y se descarga con Detener actividad. Escape comunica al contenedor que devuelva el foco, manteniendo el origen aislado.
- Las actividades adaptables mantienen sus controles HTML. Volver a ellos descarga Godot para detener sonido y movimiento.
- Terminar una generación ya no redirige automáticamente: muestra un enlace a la propuesta.

## Criterios de aceptación

1. Un estudiante encuentra solo sus funciones autorizadas en menú y mapa. Un docente conserva sus herramientas y las protecciones del servidor.
2. La ayuda y configuración están disponibles desde las pantallas principales y formularios.
3. Un error identifica el problema mediante texto y permite llegar al campo sin ratón.
4. Configuración funciona por teclado, Escape cierra y devuelve el foco. Ampliar texto y espaciado no recorta los formularios.
5. Los colores de poco contraste no se aplican como texto del cuerpo. No se depende exclusivamente del color para indicar la ubicación.
6. Una actividad convencional no comienza sola. Puede detenerse sin abandonar la página. La alternativa HTML de las actividades adaptables continúa operable.
7. Cada entrada de la guía tiene un estado y una explicación; no se declara cumplimiento total con requisitos aún pendientes.

## Límites para el cierre integral

El estilo de la página no cambia los textos, contrastes, sonidos, gestos ni accesibilidad semántica dibujados dentro del Canvas de un paquete convencional. Para corregirlos se necesita su proyecto original o una alternativa equivalente revisada pedagógicamente. La descripción externa del paquete y el botón de voz no sustituyen esa alternativa.

Falta validar todo el recorrido con lectores de pantalla reales, zoom de navegador, dispositivos físicos y la contraparte educativa. La recuperación previa al POST conserva el trabajo en la pestaña y permite reautenticarse con la misma cuenta; aún faltan cierre/caída, carga real interrumpida y expiración durante el envío (AAA). También falta revisar todos los contenidos educativos y las mediciones visuales de cada estado. Las recomendaciones de validadores externos requieren una instancia de auditoría apropiada; no se enviaron páginas privadas.

## Ejecución local

El entorno previo `.venv` apuntaba a un Python inexistente. Se creó `.venv-senadis` con Python 3.13 y las dependencias fijadas, excluido de Git. Para iniciar con la conexión habitual del archivo .env:

```powershell
.venv-senadis/Scripts/python.exe manage.py runserver
```

La revisión utilizó PostgreSQL temporal separado porque el usuario de la conexión habitual no podía crear la base de pruebas. No se alteró .env ni se concedieron privilegios al usuario habitual. Los datos ficticios y la instancia temporal se retiran al finalizar.
