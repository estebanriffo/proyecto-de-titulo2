"""Una captura normalizada y acotada, sin metadatos ni nombre de origen."""
import io
import warnings
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
FORMATS = {"PNG": ("png", "image/png"), "JPEG": ("jpg", "image/jpeg"), "WEBP": ("webp", "image/webp")}


@dataclass(frozen=True)
class SupportImage:
    content: bytes
    filename: str
    mimetype: str


class BoundedOutput(io.BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_IMAGE_BYTES:
            raise ValidationError("La imagen normalizada supera 5 MiB. Elige una captura más pequeña.")
        return super().write(data)


def normalize_image(upload):
    if not upload or not 0 < upload.size <= MAX_IMAGE_BYTES:
        raise ValidationError("Elige una imagen de hasta 5 MiB.")
    upload.seek(0)
    data = upload.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValidationError("La imagen supera 5 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as candidate:
                image_format = candidate.format
                if image_format not in FORMATS:
                    raise ValidationError("Usa una imagen PNG, JPG o WebP.")
                if candidate.width * candidate.height > MAX_IMAGE_PIXELS:
                    raise ValidationError("La imagen supera 16 megapíxeles. Elige una captura de menor resolución.")
                if getattr(candidate, "n_frames", 1) != 1:
                    raise ValidationError("La imagen debe ser estática, sin animación.")
                candidate.verify()
            with Image.open(io.BytesIO(data)) as original:
                original.load()
                oriented = ImageOps.exif_transpose(original)
                rgba = oriented.convert("RGBA")
                clean = Image.new("RGB", rgba.size, "white")
                clean.paste(rgba, mask=rgba.getchannel("A"))
                output = BoundedOutput()
                options = {"quality": 95} if image_format in {"JPEG", "WEBP"} else {}
                clean.save(output, format=image_format, **options)
                extension, mimetype = FORMATS[image_format]
                return SupportImage(output.getvalue(), f"captura-soporte.{extension}", mimetype)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise ValidationError("No se pudo leer la imagen. Elige un PNG, JPG o WebP que puedas abrir en tu equipo.") from None
