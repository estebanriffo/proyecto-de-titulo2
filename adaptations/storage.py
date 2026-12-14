import logging
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)


@deconstructible
class PrivateSourceStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(file_permissions_mode=0o600, directory_permissions_mode=0o700)

    @property
    def base_location(self):
        return settings.ADAPTATION_STORAGE_ROOT

    @property
    def location(self):
        return str(Path(self.base_location).resolve())

    def url(self, name):
        raise ValueError("Los originales solo se descargan mediante una vista autorizada.")

    def _save(self, name, content):
        target = Path(self.path(name))
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
        try:
            return super()._save(name, content)
        except Exception:
            try:
                target.unlink(missing_ok=True)
                target.parent.rmdir()
            except OSError:
                logger.warning("No se pudo limpiar una fuente incompleta: %s", target.parent.name)
            raise


def source_upload_path(instance, filename):
    extension = {"docx": "docx", "godot_zip": "zip"}[instance.kind]
    return f"sources/{instance.pk}/original.{extension}"


def representation_upload_path(instance, filename):
    from uuid import uuid4
    return f"representations/{instance.pk}/{uuid4()}/material.pdf"


def visual_upload_path(instance, filename):
    from uuid import uuid4
    return f"visuals/{instance.pk}/{uuid4()}/image.png"
