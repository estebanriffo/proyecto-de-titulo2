# Plantillas adaptables de actividades

La SPEC 09 añadió la exportación visual **1.1.3** para fichas, secuencias e imágenes
privadas en los cuatro formatos. `visual_version` selecciona la revisión vigente,
mientras que `default_version` conserva la importación textual **1.0.2**. Los registros y
artefactos anteriores no se sobrescriben. El build ejecuta también
`test_visuals.gd`, que carga los scripts gráficos y verifica posiciones y foco.
Ver [validación de la SPEC 09](../../docs/spec-09-validacion.md).

La revisión del interior de Godot utiliza ahora **1.1.14** para nuevas generaciones,
con o sin figuras. Ajusta el dibujo al tamaño interior real del iframe, conserva
texto legible y permite desplazarse por las figuras ampliadas mediante teclado.
Los controles deshabilitados se omiten al tabular; una selección vacía muestra
orientación y los resultados completos se desplazan a la vista tras ajustar sus
líneas. El build ejecuta `test_scenes.gd`, `test_visuals.gd` y `test_layout.gd` antes
de exportar e importar los cuatro ZIP. La última prueba incluye anchuras de 320 y
200 px, diálogo, foco y PNG con hash válido e inválido.

La revisión 1.1.14 añade el estado combinado `hover_pressed` al fondo y texto
de botones y opciones. Evita que la respuesta seleccionada desaparezca bajo
el puntero. La regresión consulta los estilos efectivos de un CheckBox dentro
del motor y exige fondo opaco y contraste de texto de al menos 4,5:1 en los
cuatro estados activos. Falló con la revisión anterior y pasó tras el cambio.
La distinción entre `pressed` y `hover_pressed` está documentada en
[Button](https://docs.godotengine.org/en/stable/classes/class_button.html#class-button-theme-style-hover-pressed).

`canvas_resize_policy=0` deja el tamaño bajo control del contenedor. Este envía
`viewport` al recibir `ready` y mediante `ResizeObserver`/`resize`; el puente exige
la ventana padre, protocolo y nonce, dimensiones enteras entre 1 y 8192 y limita
la escala de píxeles a 3. No añade respuestas ni acceso al servidor. Se conserva
el sandbox sin `allow-same-origin`. Las publicaciones anteriores mantienen sus
archivos: para adoptar la corrección necesitan una nueva copia revisada y publicada.
Véanse [pruebas y límites](../../docs/pruebas-interior-godot-2026-12-18.md).

Proyecto editable de Godot para relacionar, clasificar, elegir una respuesta y
ordenar secuencias. El código es propio y controlado; la IA futura únicamente
propondrá contenido estructurado para revisión docente.

## Exportar en Windows

Desde la raíz del repositorio, con las dependencias de Python instaladas:

```powershell
.\.venv\Scripts\python.exe godot/adaptive-activities/install_toolchain.py
.\.venv\Scripts\python.exe godot/adaptive-activities/build.py
```

El instalador descarga el editor portable y las plantillas de **Godot
4.7.2 estable** desde el [repositorio oficial](https://github.com/godotengine/godot-builds/releases/tag/4.7.2-stable),
comprueba sus SHA-512 oficiales y extrae únicamente el editor y las plantillas
Web necesarias. El paquete temporal de plantillas de todas las plataformas
ocupa aproximadamente 1,28 GB durante la instalación. Los temporales se retiran
al terminar. Los ejecutables quedan en `private/toolchain/godot/`; `_sc_`
mantiene los datos del editor portable en ese directorio. `toolchain.json`
registra versión exacta, URLs, verificaciones y configuración comprobadas.

La compilación ejecuta primero `test_scenes.gd` con el motor real y prueba las
señales de controles de las cuatro escenas, incluido el primer elemento de
clasificación y los botones de ordenación. Después copia una lista explícita de
fuentes a `private/godot-build/`, exporta Web en modo Compatibility sin hilos,
PWA ni extensiones, registra SHA-256 e importa los cuatro ZIP mediante el mismo
importador de Django. Un error de script aborta incluso si el motor devuelve 0.

El proyecto exportado no contiene los JSON de ejemplo con soluciones ni los
scripts de pruebas. Los binarios, caché del editor y ZIP se excluyen de Git.
Se conservan en el repositorio fuentes, escenas, ejemplos ficticios, registro
de hashes y metadatos del conjunto de herramientas.

## Artefactos y contrato

La exportación textual histórica es `1.0.2`. Los cuatro identificadores apuntan a un solo
artefacto que contiene sus cuatro escenas, evitando duplicar WASM:

- `private/godot-templates/aprendo-1.0.2/`: exportación controlada instalada.
- `private/adaptable-examples/relacionar-1.0.2.zip`.
- `private/adaptable-examples/clasificar-1.0.2.zip`.
- `private/adaptable-examples/elegir-1.0.2.zip`.
- `private/adaptable-examples/ordenar-1.0.2.zip`.

Cada ZIP agrega estos documentos privados al conjunto exacto de archivos de
`templates.json`:

```json
{
  "format": "aprendo-adaptable",
  "schema_version": 1,
  "template_id": "clasificar",
  "template_version": "1.0.2",
  "entrypoint": "index.html"
}
```

El ejemplo anterior va en `aprendo/manifest.json`; `aprendo/content.json` sigue
el esquema estricto `aprendo.activity.v1` de `adaptations/schemas.py`. El
importador exige correspondencia de formato, nombres y hashes; no extrae ni
ejecuta código de usuario. La fuente conserva el ZIP y el contenido normalizado
en almacenamiento privado. Para cambiar código se incrementa `TEMPLATE_VERSION`
en `build.py`; el script rechaza sobrescribir una versión con otros hashes y
conserva los registros de versiones anteriores. Esas versiones deben seguir
instaladas mientras existan fuentes o actividades que las referencien.

La segunda exportación de `1.0.2` produjo los mismos hashes. Esto comprueba la
repetición en este entorno, sin prometer identidad binaria en cualquier sistema.

## Intercambio y evaluación

La [exportación Web](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)
se carga en un iframe sin `allow-same-origin`. `bridge.js` y la página validan
ventana emisora, protocolo `aprendo.v1`, nonce y estructura/tamaño del mensaje.
`controller.gd` conserva la referencia al callback de
[JavaScriptBridge](https://docs.godotengine.org/en/stable/tutorials/platform/web/javascript_bridge.html).

El iframe recibe título, tipo y ejercicio sin soluciones. Emite identificadores
de la selección; la página realiza el POST con sesión y CSRF, y el servidor
calcula la corrección. No hay claves, cookies de autenticación o URLs elegidas
por el hijo en el protocolo. No se aceptan resultados booleanos del navegador.
Las pruebas docentes no crean ejecuciones ni eventos estudiantiles.

La exportación oficial intenta consultar `navigator.serviceWorker` aunque PWA
esté desactivada y produce un error en un origen opaco. `build.py` modifica una
única coincidencia esperada del wrapper JS para omitir esa consulta cuando
`globalThis.origin === "null"`. La compilación falla si cambia ese fragmento.
Los hashes del registro corresponden al wrapper final; los SHA-512 descargados
permanecen documentados por separado. Se conserva el sandbox y no se habilita
un service worker.

## Verificación y límites

El 19 de noviembre de 2026 se comprobaron en el navegador integrado, con un
viewport de escritorio de 1280 × 900, los cuatro formatos en HTML y Godot:
elección con teclado, respuesta correcta e incorrecta, relación «oveja →
animales» y secuencia de sembrar mediante botones sin arrastre. Además se
importó y ejecutó el ZIP de clasificación desde el formulario docente. Los
ejemplos son ficticios. La revisión final del protocolo corrigió una plantilla
HTML retenida por el servidor sin recarga; hay que reiniciar `runserver
--noreload` después de cambios de Python o plantillas.

Las pruebas puras de `adaptations/tests/protocol.test.js` comprueban mensajes
ajenos, nonce, campos extra, tamaño, ciclos y selecciones inválidas. Pueden
ejecutarse con Node si está disponible:

```powershell
node -e "require('./adaptations/static/adaptations/protocol.js'); require('./adaptations/tests/protocol.test.js'); console.log(runAprendoProtocolTests(AprendoProtocol));"
```

Las comprobaciones del DOM y Canvas son distintas. La operación por teclado en
escritorio no acredita WCAG completa, uso móvil o validación pedagógica. Esas
revisiones corresponden al paso 32 y a la contraparte educativa. Los pasos 18 y
19 añadieron ejemplos, pistas, repetición y voz en el controlador de la página,
compartidos por HTML y Godot. Se verificaron generación simulada, apoyos y
alternancia en el navegador el 19 de noviembre. La voz se inicia solo a petición
y puede detenerse; si no existe una voz española, permanece el texto. No se
modificó el sandbox ni la exportación `1.0.2`. El registro estudiantil,
publicación y análisis están implementados en los módulos Django de la SPEC 04.

## Integración y revisión del 7 de diciembre de 2026

El mismo controlador HTML/Godot registra respuestas y pistas mediante el servidor
con sesión, CSRF y UUID idempotentes. El cierre prepara un informe sin esperar al
proveedor. La previsualización docente no registra resultados. Los paquetes de
Godot habituales sin este contrato siguen funcionando y se señalan como no
compatibles con el registro, sin fabricar métricas. Los detalles del trabajador,
cuotas y retención están en [`learning/README.md`](../../learning/README.md).

Se repitió la carga de clasificación en el iframe aislado y una respuesta con
Enter/Flechas/Tab. El Canvas expone una imagen al árbol de accesibilidad y no se
afirma accesibilidad de sus controles internos mediante lector de pantalla. El
modo HTML permanece como opción inicial semántica. La revisión de anchura emulada
no demuestra uso táctil o legibilidad en dispositivos físicos. Ver el
[registro de validación](../../docs/validacion-spec04.md).

La preparación local detectó que faltaba `index.wasm` en la exportación registrada.
Se recuperó el miembro `godot.wasm` de la plantilla oficial local
`private/toolchain/godot/web_nothreads_release.zip`, verificando antes de escribir
que SHA-256 coincidiera con `templates.json`. Se mantuvieron versión 1.0.2 y todos
los hashes. No se recompiló ni se redujo la validación para aceptar archivos
distintos. Los binarios privados no viajan en Git: al preparar otra instalación
hay que instalar/exportar la herramienta y comprobar todos los archivos.

Desde la raíz, verificar la integridad del registro local antes de publicar:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from adaptations.services.godot import default_template_version,template_record,trusted_file; v=default_template_version(); r,_=template_record('clasificar',v); print([trusted_file('clasificar',v,n).name for n in r['files']])"
```

Una versión registrada no se sobrescribe con otros hashes. Si faltan componentes
de la herramienta o se cambia su versión, volver al instalador/exportador
documentado al inicio y publicar otra versión cuando corresponda.

La SPEC 10 registra `1.1.4` para corregir el contraste de las opciones `CheckBox`
en estados normal, hover, pulsado y foco. La prueba del motor comprueba el color
explícito. Las nuevas generaciones y el guardado explícito de borradores del
nuevo prompt usan esa revisión; las publicaciones anteriores y el registro de
importación predeterminado 1.0.2 se conservan. Véase la
[validación de la SPEC 10](../../docs/spec-10-validacion.md).
