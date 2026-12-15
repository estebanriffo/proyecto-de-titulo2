"""Envío explícito y acotado, sin persistir el cuerpo de la consulta."""
import hashlib
import json
from datetime import timedelta
from smtplib import SMTPException
from uuid import UUID, uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.debug import sensitive_variables

from accounts.access import can_contact_support
from accounts.backends.resend import ResendDeliveryError
from .images import SupportImage
from .models import SupportSubmission

TOKEN_SALT = "aamr.support-submission.v1"
TOKEN_AGE = 3600
MESSAGES = {
    "processing": "El mensaje se está enviando. Comprueba el estado antes de volver a intentarlo.",
    "accepted": "Tu mensaje se envió correctamente al correo de soporte.",
    "configuration": "El correo de soporte todavía no está configurado. Contacta al administrador.",
    "credentials": "No se pudo enviar el mensaje por un problema de configuración del correo. Contacta al administrador.",
    "test_recipient": "El destinatario configurado no está permitido para estas pruebas. Contacta al administrador.",
    "sender": "El remitente del correo no está autorizado. Contacta al administrador.",
    "quota": "El servicio de correo alcanzó su límite. Espera antes de preparar otro intento.",
    "rejected": "El servicio de correo no aceptó el mensaje. Se conserva el texto para preparar otro intento.",
    "uncertain": "No se pudo confirmar el envío. El mensaje podría haber sido enviado. Comprueba el estado; no se reenviará automáticamente.",
}


def support_user(user_id, *, lock=False):
    query = get_user_model().objects
    if lock:
        query = query.select_for_update()
    user = query.filter(pk=user_id).first()
    if user is None or not can_contact_support(user):
        raise PermissionDenied
    return user


def issue_token(user):
    return signing.dumps({"key": str(uuid4()), "owner": user.pk}, salt=TOKEN_SALT)


def read_token(user, token):
    try:
        data = signing.loads(token, salt=TOKEN_SALT, max_age=TOKEN_AGE)
        if not isinstance(data, dict) or set(data) != {"key", "owner"} or data["owner"] != user.pk:
            raise ValueError
        return UUID(data["key"])
    except signing.SignatureExpired:
        raise ValidationError("Este formulario venció. Se preparó una clave nueva; revisa tu mensaje antes de enviarlo otra vez.", code="expired_token") from None
    except (signing.BadSignature, ValueError, TypeError, KeyError):
        raise ValidationError("No se pudo verificar este formulario. Revisa el mensaje y vuelve a enviarlo con la clave nueva.", code="invalid_token") from None


def configuration_error():
    try:
        validate_email(settings.SUPPORT_TO_EMAIL)
        if not settings.DEFAULT_FROM_EMAIL or settings.EMAIL_BACKEND in {
            "django.core.mail.backends.console.EmailBackend", "django.core.mail.backends.dummy.EmailBackend",
        }:
            raise ValueError
        if settings.EMAIL_BACKEND == "accounts.backends.resend.EmailBackend" and not settings.RESEND_API_KEY.strip():
            raise ValueError
    except (ValidationError, ValueError):
        return MESSAGES["configuration"]
    return None


def _expire(user_id, now):
    SupportSubmission.objects.filter(submitted_by_id=user_id, status="processing", lease_expires_at__lte=now).update(
        status="unknown", error_code="uncertain", finished_at=now)


def _boundary():
    connection = transaction.get_connection()
    if connection.in_atomic_block and not all(getattr(block, "_from_testcase", False) for block in connection.atomic_blocks):
        raise RuntimeError("El envío de soporte requiere su propia transacción; no envolver la llamada al proveedor.")
    if not connection.get_autocommit() and not connection.in_atomic_block:
        raise RuntimeError("El envío de soporte requiere autocommit.")


@sensitive_variables()
def send_support(*, user, token, category, message, image=None):
    _boundary()
    user = support_user(user.pk)
    key = read_token(user, token)
    if category not in SupportSubmission.Category.values or not isinstance(message, str) or not 10 <= len(message.strip()) <= 3000:
        raise ValidationError("Revisa el tema y el mensaje.", code="invalid_content")
    if image is not None and not isinstance(image, SupportImage):
        raise ValidationError("La imagen necesita validación.", code="invalid_image")
    message = message.strip()
    digest = salted_hmac("aamr.support-content", json.dumps({
        "category": category, "message": message,
        "image": hashlib.sha256(image.content).hexdigest() if image else None,
    }, ensure_ascii=False, sort_keys=True)).hexdigest()
    with transaction.atomic():
        user = support_user(user.pk, lock=True)
        now = timezone.now()
        _expire(user.pk, now)
        previous = SupportSubmission.objects.filter(pk=key).first()
        if previous:
            if previous.submitted_by_id != user.pk or not constant_time_compare(previous.payload_digest, digest):
                raise ValidationError("La clave ya pertenece a otro envío. No se envió el mensaje modificado.", code="submission_conflict")
            return previous
        if configuration_error():
            raise ValidationError(MESSAGES["configuration"], code="configuration")
        attempts = SupportSubmission.objects.filter(submitted_by=user)
        for hours, limit in ((1, settings.SUPPORT_REQUESTS_PER_HOUR), (24, settings.SUPPORT_REQUESTS_PER_DAY)):
            if attempts.filter(started_at__gt=now - timedelta(hours=hours)).count() >= limit:
                raise ValidationError("Alcanzaste el límite de mensajes de soporte. Espera antes de enviar otro; tu texto se conserva.", code="rate_limited")
        row = SupportSubmission.objects.create(request_key=key, submitted_by=user, payload_digest=digest,
            category=category, started_at=now, lease_expires_at=now + timedelta(seconds=max(30, settings.EMAIL_TIMEOUT + 15)),
            expires_at=now + timedelta(days=settings.SUPPORT_METADATA_RETENTION_DAYS))

    # La consulta y la imagen solo viven en esta solicitud. No hay transacción abierta al llamar al correo.
    state, error_code = "accepted", ""
    try:
        body = render_to_string("support/email/message.txt", {
            "category": SupportSubmission.Category(category).label, "message": message, "contact_email": user.email,
        })
        email = EmailMessage("[Soporte Aprendo a mi Ritmo] " + SupportSubmission.Category(category).label,
            body, settings.DEFAULT_FROM_EMAIL, [settings.SUPPORT_TO_EMAIL], reply_to=[user.email])
        if image:
            email.attach(image.filename, image.content, image.mimetype)
        if email.send(fail_silently=False) != 1:
            state, error_code = "unknown", "uncertain"
    except ResendDeliveryError as error:
        error_code = error.code if error.code in MESSAGES else "uncertain"
        state = "unknown" if error_code == "uncertain" else "failed"
    except (SMTPException, OSError):
        state, error_code = "unknown", "uncertain"
    except ValueError:
        state, error_code = "failed", "configuration"
    with transaction.atomic():
        result = SupportSubmission.objects.select_for_update().filter(pk=key, submitted_by_id=user.pk).first()
        if result is None:
            row.status, row.error_code = "unknown", "uncertain"
            return row
        now = timezone.now()
        if result.status == "processing":
            if result.lease_expires_at <= now:
                state, error_code = "unknown", "uncertain"
            result.status, result.error_code, result.finished_at = state, error_code, now
            result.save(update_fields=["status", "error_code", "finished_at"])
        return result


def submission_status(*, user, key):
    user = support_user(user.pk)
    with transaction.atomic():
        row = get_object_or_404(SupportSubmission.objects.select_for_update(), pk=key,
            submitted_by=user, expires_at__gt=timezone.now())
        if row.status == "processing" and row.lease_expires_at <= timezone.now():
            row.status, row.error_code, row.finished_at = "unknown", "uncertain", timezone.now()
            row.save(update_fields=["status", "error_code", "finished_at"])
        return row


def result_message(row):
    return MESSAGES.get(row.error_code or row.status, MESSAGES["uncertain"])
