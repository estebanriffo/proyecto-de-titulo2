"""Empaqueta e instala solo las dos versiones vigentes del registro de confianza.

No incluye documentos, base de datos, cuentas ni el resto de private/.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def selected_files(registry):
    versions = {registry["default_version"], registry["visual_version"]}
    files = {}
    for records in registry["templates"].values():
        for version in versions:
            record = records[version]
            for filename, digest in record["files"].items():
                name = record["directory"] + "/" + filename
                path = PurePosixPath(name)
                if (path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name
                        or len(path.parts) < 2 or not re.fullmatch(r"[a-f0-9]{64}", digest)):
                    raise ValueError("Ruta o hash inválidos en el registro.")
                if name in files and files[name] != digest:
                    raise ValueError("Registros incompatibles para un mismo archivo.")
                files[name] = digest
    return files


def checked_path(root, name):
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("La ruta sale del directorio autorizado.")
    current = path
    while current != root:
        if current.is_symlink():
            raise ValueError("No se admiten enlaces simbólicos.")
        current = current.parent
    return path


def pack(registry, source, archive):
    files = selected_files(registry)
    # Verificar todo antes de crear un paquete publicable.
    for name, digest in files.items():
        if sha256(checked_path(source, name).read_bytes()) != digest:
            raise ValueError("Artefacto diferente del registro: " + name)
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            data = checked_path(source, name).read_bytes()
            if sha256(data) != files[name]:
                raise ValueError("El artefacto cambió mientras se empaquetaba.")
            output.writestr(info, data, compresslevel=9)
    metadata = {"archive_sha256": sha256(archive.read_bytes()),
                "versions": sorted({registry["default_version"], registry["visual_version"]}),
                "files": len(files), "contains_user_data": False}
    archive.with_suffix(".json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def install(registry, archive, target):
    files = selected_files(registry)
    metadata = json.loads(archive.with_suffix(".json").read_text(encoding="utf-8"))
    if sha256(archive.read_bytes()) != metadata["archive_sha256"]:
        raise ValueError("El ZIP no coincide con su hash.")
    # Límite de las exportaciones conocidas; evita una extracción descontrolada.
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        if (len(entries) != len(files) or {item.filename for item in entries} != set(files)
                or sum(item.file_size for item in entries) > 200 * 1024 * 1024):
            raise ValueError("El ZIP no contiene exactamente las plantillas autorizadas.")
        for item in entries:
            if sha256(source.read(item)) != files[item.filename]:
                raise ValueError("Archivo diferente del registro: " + item.filename)
        target.mkdir(parents=True, exist_ok=True)
        # Rechazar conflictos antes de instalar; nunca sobrescribir versiones.
        for name, digest in files.items():
            path = checked_path(target, name)
            if path.exists() and sha256(path.read_bytes()) != digest:
                raise ValueError("Existe un artefacto distinto: " + name)
        for directory in sorted({PurePosixPath(name).parts[0] for name in files}):
            destination = checked_path(target, directory)
            if destination.exists():
                if not all(checked_path(target, name).is_file() for name in files if name.startswith(directory + "/")):
                    raise ValueError("Existe una instalación incompleta: " + directory)
                continue
            with tempfile.TemporaryDirectory(prefix=".godot-install-", dir=target) as temporary:
                staging = Path(temporary) / directory
                for name in files:
                    if not name.startswith(directory + "/"):
                        continue
                    path = Path(temporary) / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(source.read(name))
                    path.chmod(0o640)
                staging.rename(destination)
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pack", "install"))
    parser.add_argument("--archive", type=Path, default=ROOT / "deploy/artifacts/godot-templates.zip")
    parser.add_argument("--source", type=Path, default=ROOT / "private/godot-templates")
    parser.add_argument("--target", type=Path)
    args = parser.parse_args()
    registry = json.loads((ROOT / "godot/adaptive-activities/templates.json").read_text(encoding="utf-8"))
    if args.action == "pack":
        result = pack(registry, args.source.resolve(), args.archive.resolve())
    else:
        if args.target is None:
            parser.error("install requiere --target con el directorio privado de destino.")
        result = {"installed_files": install(registry, args.archive.resolve(), args.target.resolve())}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
