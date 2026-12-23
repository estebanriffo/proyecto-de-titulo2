# Exportaciones controladas para instalar desde GitHub

`godot-templates.zip` conserva solo las versiones seleccionadas por
`default_version` y `visual_version` de
[`templates.json`](../../godot/adaptive-activities/templates.json). Son 20 archivos
de 1.0.2 y 1.1.14; el ZIP ocupa aproximadamente 19,46 MiB. La compresión permite
distribuir las dos versiones sin incluir el resto del almacenamiento privado.

`godot-templates.json` registra el SHA-256 del ZIP. El instalador contrasta también
cada archivo con el registro del código, rechaza entradas adicionales y no ejecuta
el contenido durante la instalación. No incluye documentos, cuentas ni datos
estudiantiles. La integridad depende de confiar en la revisión del repositorio;
estos hashes no son una firma de un tercero.

Las fuentes, configuración de exportación, versión del motor y verificaciones de
descarga están documentadas en [Godot](../../godot/adaptive-activities/README.md).
Godot Engine se distribuye bajo [licencia MIT](https://godotengine.org/license/);
esa página contiene sus avisos de autoría, licencia y referencias a componentes
de terceros. Este enlace forma parte de la documentación de las exportaciones.

```bash
python tools/godot_bundle.py pack
python tools/godot_bundle.py install --target /var/lib/aprendo/godot-templates
python -m unittest tools.test_godot_bundle tools.test_learner_lab -v
```

La instalación en AWS necesita además los pasos de la
[guía de Learner Lab](../../docs/despliegue-aws-learner-lab.md).
