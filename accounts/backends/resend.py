"""Correo por Resend. Nunca registra cuerpos, destinatarios ni credenciales."""
import base64
import io
import warnings
from smtplib import SMTPException

import httpx2
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.views.decorators.debug import sensitive_variables
from PIL import Image, UnidentifiedImageError


@sensitive_variables()
def _attachments(message):
    if len(message.attachments) > 1 or message.extra_headers:
        raise ResendDeliveryError("rejected")
    result = []
    for attachment in message.attachments:
        if not isinstance(attachment, tuple) or len(attachment) != 3:
            raise ResendDeliveryError("rejected")
        _, content, mimetype = attachment
        if not isinstance(content, bytes) or not 0 < len(content) <= 5 * 1024 * 1024:
            raise ResendDeliveryError("rejected")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(content)) as image:
                    formats = {"PNG": ("png", "image/png"), "JPEG": ("jpg", "image/jpeg"), "WEBP": ("webp", "image/webp")}
                    if image.format not in formats or image.width * image.height > 16_000_000 or getattr(image, "n_frames", 1) != 1:
                        raise ResendDeliveryError("rejected")
                    extension, expected_mime = formats[image.format]
                    if mimetype != expected_mime:
                        raise ResendDeliveryError("rejected")
                    image.verify()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombWarning, Image.DecompressionBombError):
            raise ResendDeliveryError("rejected") from None
        result.append({"filename": f"captura-soporte.{extension}", "content": base64.b64encode(content).decode("ascii")})
    return result


class ResendDeliveryError(SMTPException):
    MESSAGES = {
        "configuration": "Resend necesita una clave y un remitente autorizado. Contacta al administrador.",
        "credentials": "Resend rechazó las credenciales o el remitente. Contacta al administrador.",
        "test_recipient": "Resend permite enviar desde onboarding@resend.dev solo al correo de su propia cuenta. Usa ese destinatario de pruebas o verifica un dominio propio.",
        "sender": "El dominio del remitente no está verificado en Resend. Configura un remitente autorizado.",
        "quota": "Resend alcanzó su límite de envíos. Espera antes de reenviar.",
        "uncertain": "No se pudo confirmar el envío. El correo podría llegar; si el enlace no funciona, solicita un reenvío.",
        "rejected": "Resend no aceptó el correo. Contacta al administrador antes de reenviar.",
    }

    def __init__(self, code):
        self.code = code
        super().__init__(self.MESSAGES[code])


class EmailBackend(BaseEmailBackend):
    @sensitive_variables()
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            try:
                if not message.recipients():
                    continue
                attachments = _attachments(message)
                # Fuerza la validación de cabeceras de Django antes del transporte.
                message.message()
                if not settings.RESEND_API_KEY.strip() or not message.from_email:
                    raise ResendDeliveryError("configuration")
                data = {"from": message.from_email, "to": list(message.to),
                        "subject": message.subject, "text": message.body}
                for field in ("cc", "bcc", "reply_to"):
                    if value := getattr(message, field, None):
                        data[field] = list(value)
                for alternative in getattr(message, "alternatives", []):
                    if alternative.mimetype == "text/html":
                        data["html"] = alternative.content
                if attachments:
                    data["attachments"] = attachments
                try:
                    with httpx2.Client(timeout=settings.EMAIL_TIMEOUT, follow_redirects=False) as client:
                        response = client.post("https://api.resend.com/emails", json=data, headers={
                            "Authorization": "Bearer " + settings.RESEND_API_KEY,
                            "User-Agent": "Aprendo-a-mi-Ritmo/1.0"})
                except (httpx2.TransportError, OSError):
                    raise ResendDeliveryError("uncertain") from None
                if response.status_code in (401, 403):
                    try:
                        detail = response.json().get("message", "")
                    except (ValueError, AttributeError):
                        detail = ""
                    detail = detail.lower() if isinstance(detail, str) else ""
                    if "only send testing emails" in detail:
                        raise ResendDeliveryError("test_recipient")
                    if "domain" in detail and "not verified" in detail:
                        raise ResendDeliveryError("sender")
                    raise ResendDeliveryError("credentials")
                if response.status_code == 429:
                    raise ResendDeliveryError("quota")
                if response.status_code >= 500:
                    raise ResendDeliveryError("uncertain")
                if not 200 <= response.status_code < 300:
                    raise ResendDeliveryError("rejected")
                try:
                    identifier = response.json().get("id")
                    if not isinstance(identifier, str) or not identifier.strip():
                        raise ValueError
                except (ValueError, AttributeError):
                    raise ResendDeliveryError("uncertain") from None
                sent += 1
            except (SMTPException, ValueError):
                if not self.fail_silently:
                    raise
        return sent
