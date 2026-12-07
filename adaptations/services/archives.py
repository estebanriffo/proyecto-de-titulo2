"""Lectura acotada de ZIP; no extrae ni ejecuta archivos cargados."""
import stat
from pathlib import PurePosixPath
import unicodedata
import zlib
from zipfile import BadZipFile, ZipFile

from django.core.exceptions import ValidationError


def open_archive(upload, *, max_upload, max_expanded, max_files):
    archive = None
    try:
        upload.seek(0)
        if getattr(upload, "size", 0) > max_upload or upload.read(4) != b"PK\x03\x04":
            raise ValidationError("El archivo no es un ZIP válido o supera el tamaño permitido.")
        upload.seek(0)
        archive = ZipFile(upload)
        entries = archive.infolist()
        files = [entry for entry in entries if not entry.is_dir()]
        if not files or len(files) > max_files or len(entries) > max_files * 2:
            raise ValidationError("El contenedor supera la cantidad de archivos permitida.")
        if sum(entry.file_size for entry in files) > max_expanded:
            raise ValidationError("El contenedor descomprimido supera el límite permitido.")
        names = set()
        for entry in entries:
            name = entry.orig_filename
            path = PurePosixPath(name)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (not name or path.is_absolute() or any(part in ("", ".", "..") for part in name.rstrip("/").split("/"))
                    or any(character in name for character in ("\\", ":", "\x00")) or len(name) > 220
                    or mode not in (0, stat.S_IFREG, stat.S_IFDIR) or entry.flag_bits & 1):
                raise ValidationError("El contenedor incluye rutas, enlaces o archivos no permitidos.")
            normalized = unicodedata.normalize("NFC", name.rstrip("/")).casefold()
            if normalized in names:
                raise ValidationError("El contenedor contiene nombres duplicados.")
            names.add(normalized)
            if entry.file_size > 1024 * 1024 and entry.file_size / max(entry.compress_size, 1) > 500:
                raise ValidationError("El contenedor tiene una expansión excesiva.")
        return archive
    except ValidationError:
        if archive is not None:
            archive.close()
        raise
    except (BadZipFile, OSError, ValueError, RuntimeError):
        if archive is not None:
            archive.close()
        raise ValidationError("No se pudo leer el contenedor ZIP.") from None


def read_entry(archive, name, maximum):
    try:
        info = archive.getinfo(name)
        if info.file_size > maximum:
            raise ValidationError("Un archivo del contenedor supera el límite permitido.")
        with archive.open(info) as source:
            data = source.read(maximum + 1)
        if len(data) > maximum or len(data) != info.file_size:
            raise ValidationError("El tamaño real del contenido no coincide con el declarado.")
        return data
    except (KeyError, BadZipFile, OSError, RuntimeError, ValueError, EOFError, zlib.error):
        raise ValidationError("El contenedor está incompleto o dañado.") from None
