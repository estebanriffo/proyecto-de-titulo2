"""Registro local de exportaciones de confianza e importación sin ejecutar cargas."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

from django.conf import settings
from django.core.exceptions import ValidationError

from activities.packages import ALLOWED_EXTENSIONS, MAX_EXPANDED, MAX_UPLOAD
from adaptations.schemas import ACTIVITY_MODELS, validate_activity_content
from .archives import open_archive, read_entry

INCOMPATIBLE = "Este ZIP no es adaptable: falta un contrato compatible o sus archivos difieren de la plantilla registrada. Puedes usar la carga habitual de Godot si cumple sus requisitos."


def default_template_version():
    registry_path = Path(getattr(settings, "GODOT_TEMPLATE_REGISTRY", settings.BASE_DIR / "godot/adaptive-activities/templates.json"))
    try:
        return read_json(registry_path.read_bytes()).get("default_version", "1.0.0")
    except OSError:
        raise ValidationError(INCOMPATIBLE) from None


def visual_template_version():
    registry_path=Path(getattr(settings,"GODOT_TEMPLATE_REGISTRY",settings.BASE_DIR/"godot/adaptive-activities/templates.json"))
    version=read_json(registry_path.read_bytes()).get("visual_version")
    if not version:raise ValidationError("La plantilla visual aún no está registrada.")
    return version


def generation_template_version(*,visual=False):
    """Nueva creación usa la revisión corregida; importaciones antiguas no cambian."""
    if visual:return visual_template_version()
    registry_path=Path(getattr(settings,"GODOT_TEMPLATE_REGISTRY",settings.BASE_DIR/"godot/adaptive-activities/templates.json"))
    registry=read_json(registry_path.read_bytes())
    return registry.get("visual_version") or registry.get("default_version","1.0.0")


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def read_json(data):
    try:
        if len(data) > 256 * 1024:
            raise ValueError
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        if not isinstance(value, dict):
            raise ValueError
        return value
    except (UnicodeError, ValueError, RecursionError):
        raise ValidationError("El JSON del contrato es inválido, repetido o demasiado grande.") from None


def template_record(template_id, version):
    if template_id not in ACTIVITY_MODELS or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", version):
        raise ValidationError(INCOMPATIBLE)
    registry_path = Path(getattr(settings, "GODOT_TEMPLATE_REGISTRY", settings.BASE_DIR / "godot/adaptive-activities/templates.json"))
    try:
        registry = read_json(registry_path.read_bytes())
        if type(registry.get("schema_version")) is not int or registry["schema_version"] != 1:
            raise ValueError
        record = registry["templates"][template_id][version]
        directory = (Path(settings.GODOT_TEMPLATE_ROOT) / record["directory"]).resolve()
        if not directory.is_relative_to(Path(settings.GODOT_TEMPLATE_ROOT).resolve()):
            raise ValueError
        if record["entrypoint"] not in record["files"] or not record["files"]:
            raise ValueError
        for name, digest in record["files"].items():
            path = PurePosixPath(name)
            if (path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name
                    or path.suffix.lower() not in ALLOWED_EXTENSIONS or not re.fullmatch(r"[0-9a-f]{64}", digest)):
                raise ValueError
        return record, directory
    except (OSError, KeyError, TypeError, ValueError):
        raise ValidationError(INCOMPATIBLE) from None


def trusted_file(template_id, version, filename):
    record, directory = template_record(template_id, version)
    if filename not in record["files"]:
        raise ValidationError(INCOMPATIBLE)
    path = (directory / filename).resolve()
    if not path.is_relative_to(directory) or not path.is_file():
        raise ValidationError(INCOMPATIBLE)
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    if digest.hexdigest() != record["files"][filename]:
        raise ValidationError(INCOMPATIBLE)
    return path


def import_adaptable_zip(upload):
    if not upload.name.lower().endswith(".zip"):
        raise ValidationError(INCOMPATIBLE)
    try:
        with open_archive(upload, max_upload=MAX_UPLOAD, max_expanded=MAX_EXPANDED, max_files=300) as archive:
            manifest = read_json(read_entry(archive, "aprendo/manifest.json", 256 * 1024))
            if (set(manifest) != {"format", "schema_version", "template_id", "template_version", "entrypoint"}
                    or manifest["format"] != "aprendo-adaptable" or type(manifest["schema_version"]) is not int
                    or manifest["schema_version"] != 1 or not isinstance(manifest["template_id"], str)
                    or not isinstance(manifest["template_version"], str)):
                raise ValidationError(INCOMPATIBLE)
            record, _ = template_record(manifest["template_id"], manifest["template_version"])
            if manifest["entrypoint"] != record["entrypoint"]:
                raise ValidationError(INCOMPATIBLE)
            files = {entry.filename for entry in archive.infolist() if not entry.is_dir()}
            if files != set(record["files"]) | {"aprendo/manifest.json", "aprendo/content.json"}:
                raise ValidationError(INCOMPATIBLE)
            for name, expected in record["files"].items():
                data = read_entry(archive, name, MAX_EXPANDED)
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValidationError(INCOMPATIBLE)
            content = validate_activity_content(read_entry(archive, "aprendo/content.json", 256 * 1024), activity_type=manifest["template_id"])
            return {"content": content, "template_id": manifest["template_id"], "template_version": manifest["template_version"], "warnings": []}
    except (KeyError, OSError, TypeError):
        raise ValidationError(INCOMPATIBLE) from None
    finally:
        upload.seek(0)
