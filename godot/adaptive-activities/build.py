"""Exporta solo fuentes de confianza, registra hashes e importa los cuatro ejemplos."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.core.files.uploadedfile import SimpleUploadedFile
from activities.packages import ALLOWED_EXTENSIONS
from adaptations.services.godot import import_adaptable_zip

TEMPLATE_VERSION = "1.1.14"


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    output = result.stdout + result.stderr
    if result.returncode or "SCRIPT ERROR" in output or "ERROR:" in output:
        raise RuntimeError(output[-12000:])
    return output


def build():
    tools = ROOT / "private/toolchain/godot"
    installed = json.loads((tools / "installation.json").read_text(encoding="utf-8"))
    editor = next(tools.glob("*_console.exe"))
    version = run([str(editor), "--headless", "--version"]).strip()
    if not version.startswith(installed["version"].replace("-stable", ".stable")):
        raise RuntimeError("El editor no coincide con las plantillas descargadas.")
    run([str(editor), "--headless", "--path", str(PROJECT), "--script", "res://test_scenes.gd"])
    run([str(editor), "--headless", "--path", str(PROJECT), "--script", "res://test_visuals.gd"])
    run([str(editor), "--headless", "--path", str(PROJECT), "--script", "res://test_layout.gd"])
    staging = ROOT / "private/godot-build"
    staging.mkdir(parents=True, exist_ok=True)
    # No copiar ejemplos JSON ni scripts Python al proyecto que se empaqueta.
    for source in PROJECT.iterdir():
        if source.name in {"project.godot", "bridge.js"} or (source.suffix in {".gd", ".tscn", ".uid"} and not source.name.startswith("test_")):
            shutil.copy2(source, staging / source.name)
    destination = ROOT / "private/godot-templates" / ("aprendo-" + TEMPLATE_VERSION)
    destination.parent.mkdir(parents=True, exist_ok=True)
    preset = (PROJECT / "export_presets.cfg").read_text(encoding="utf-8")
    for name in ("web_nothreads_debug.zip", "web_nothreads_release.zip"):
        preset = preset.replace("../../private/toolchain/godot/" + name, (tools / name).as_posix())
    (staging / "export_presets.cfg").write_text(preset, encoding="utf-8")
    run([str(editor), "--headless", "--path", str(staging), "--editor", "--import", "--quit"])
    with tempfile.TemporaryDirectory(prefix="export-", dir=destination.parent) as temporary:
        exported = Path(temporary)
        run([str(editor), "--headless", "--path", str(staging), "--export-release", "Web", str(exported / "index.html")])
        shutil.copy2(PROJECT / "bridge.js", exported / "bridge.js")
        runtime = exported / "index.js"
        javascript = runtime.read_text(encoding="utf-8")
        original = 'function _godot_js_pwa_cb(p_update_cb){if("serviceWorker"in navigator)'
        replacement = 'function _godot_js_pwa_cb(p_update_cb){if(globalThis.origin!=="null"&&"serviceWorker"in navigator)'
        if javascript.count(original) != 1:
            raise RuntimeError("La guarda PWA requiere revisión para esta versión del motor.")
        runtime.write_text(javascript.replace(original, replacement), encoding="utf-8", newline="")
        files = {}
        for path in sorted(exported.iterdir()):
            if not path.is_file() or path.suffix not in ALLOWED_EXTENSIONS:
                raise RuntimeError("La exportación contiene un archivo inesperado: " + path.name)
            files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        if destination.exists():
            existing = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.iterdir() if path.is_file()}
            if existing != files:
                raise RuntimeError("La versión ya existe con otros hashes. Incrementa TEMPLATE_VERSION para publicar otra exportación.")
        else:
            for path in (exported.resolve(), destination.resolve()):
                if not path.is_relative_to((ROOT / "private/godot-templates").resolve()):
                    raise RuntimeError("La exportación salió del directorio controlado.")
            exported.rename(destination)
    registry_path = PROJECT / "templates.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"schema_version": 1, "templates": {}}
    if registry.get("schema_version") != 1:
        raise RuntimeError("El registro existente requiere una migración explícita.")
    registry.setdefault("default_version", "1.0.2")
    registry["visual_version"] = TEMPLATE_VERSION
    for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
        versions = registry["templates"].setdefault(kind, {})
        record = {"directory": destination.name, "entrypoint": "index.html", "files": files,"visual_protocol":1}
        if TEMPLATE_VERSION in versions and versions[TEMPLATE_VERSION] != record:
            raise RuntimeError("La versión registrada es inmutable; publica otra versión.")
        versions[TEMPLATE_VERSION] = record
    registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    examples = ROOT / "private/adaptable-examples"
    examples.mkdir(parents=True, exist_ok=True)
    for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
        target = examples / f"{kind}-{TEMPLATE_VERSION}.zip"
        content = (PROJECT / "examples" / f"{kind}.json").read_bytes()
        with ZipFile(target, "w", ZIP_DEFLATED) as archive:
            for filename in files:
                archive.write(destination / filename, filename)
            archive.writestr("aprendo/manifest.json", json.dumps({"format": "aprendo-adaptable", "schema_version": 1,
                "template_id": kind, "template_version": TEMPLATE_VERSION, "entrypoint": "index.html"}))
            archive.writestr("aprendo/content.json", content)
        imported = import_adaptable_zip(SimpleUploadedFile(target.name, target.read_bytes()))
        if imported["content"]["activity_type"] != kind:
            raise RuntimeError("La importación no conservó el formato.")
        print(json.dumps({"template": kind, "package_bytes": target.stat().st_size, "import": "ok"}), flush=True)
    (PROJECT / "toolchain.json").write_text(json.dumps({"godot": version, "release": installed["release"],
        "downloads": installed["downloads"], "threads": False, "pwa": False, "extensions": False,
        "export_command": "python godot/adaptive-activities/build.py", "template_version": TEMPLATE_VERSION,
        "sandbox_pwa_guard": "Evitar la consulta serviceWorker cuando globalThis.origin es null; conservar sandbox sin allow-same-origin."}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
