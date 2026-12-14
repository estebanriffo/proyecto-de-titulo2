"""Preparaciones privadas con reserva, autorización y publicación transaccional."""
from datetime import timedelta
import hashlib
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from adaptations.access import visible_sources
from adaptations.models import AdaptationSource, AdaptationSourceRepresentation
from .pdf_conversion import PreparationFailure, converter_version, convert_docx


def has_visual_content(source):
    content = source.normalized_content
    return bool(content.get("has_visual_content") or any(
        "imágenes" in warning or "bloques especiales" in warning for warning in content.get("warnings", [])))


def request_preparation(*, user, source):
    from .generation import _user
    user = _user(user.pk)
    if not visible_sources(user).filter(pk=source.pk).exists():
        raise PermissionDenied
    if source.kind != AdaptationSource.Kind.DOCX:
        raise ValidationError("La conversión se utiliza solamente con documentos Word.")
    version = converter_version()
    with transaction.atomic():
        source = AdaptationSource.objects.select_for_update().get(pk=source.pk)
        representation, _ = AdaptationSourceRepresentation.objects.get_or_create(
            source=source, source_sha256=source.sha256, converter_version=version)
        if representation.status == "error":
            AdaptationSourceRepresentation.objects.filter(pk=representation.pk).update(status="pending", error_code="")
            representation.refresh_from_db()
        return representation


def process_preparation(identifier):
    from .generation import _user
    model = AdaptationSourceRepresentation
    now = timezone.now()
    reservation = uuid4()
    with transaction.atomic():
        item = model.objects.select_for_update().select_related("source").filter(pk=identifier).first()
        if not item or item.status != "pending":
            return False
        try:
            user = _user(item.source.owner_id)
            if not visible_sources(user).filter(pk=item.source_id).exists():
                raise PermissionDenied
        except PermissionDenied:
            model.objects.filter(pk=item.pk).update(status="error", error_code="permission_revoked")
            return False
        model.objects.filter(pk=item.pk).update(status="processing", reservation_key=reservation,
            lease_expires_at=now + timedelta(seconds=120))
    stored_name = None
    try:
        if item.converter_version != converter_version() or item.source_sha256 != item.source.sha256:
            raise PreparationFailure("conversion_interrupted")
        data, pages = convert_docx(item.source)
        # El resultado se materializa solo con reserva y permisos todavía vigentes.
        with transaction.atomic(durable=True):
            current = model.objects.select_for_update().filter(pk=item.pk, status="processing", reservation_key=reservation,
                lease_expires_at__gt=timezone.now()).first()
            if not current:
                return False
            try:
                user = _user(item.source.owner_id)
                if not visible_sources(user).filter(pk=item.source_id).exists():
                    raise PermissionDenied
            except PermissionDenied:
                raise PreparationFailure("permission_revoked") from None
            current._writing_representation = True
            current.file.save("material.pdf", ContentFile(data), save=False)
            stored_name = current.file.name
            model.objects.filter(pk=current.pk).update(status="ready", file=stored_name,
                sha256=hashlib.sha256(data).hexdigest(), size=len(data), pages=pages, error_code="", lease_expires_at=None)
        return True
    except Exception as error:
        if stored_name:
            item.file.storage.delete(stored_name)
        code = error.code if isinstance(error, PreparationFailure) else "conversion_failed"
        model.objects.filter(pk=item.pk, status="processing", reservation_key=reservation).update(
            status="error", error_code=code, lease_expires_at=None)
        return False


def preparation_snapshot(*, user, source, configuration):
    mode = configuration.get("input_mode") or "text"
    if mode not in {"text", "pdf"}:
        raise ValidationError("Selecciona texto o PDF.")
    if mode == "text":
        if not configuration.get("reviewed_text", "").strip():
            raise ValidationError("Completa y revisa el contenido textual antes de generar.")
        if has_visual_content(source) and not configuration.get("representation_reviewed"):
            raise ValidationError("Confirma que describiste las imágenes necesarias en el texto revisado.")
        return {"preparation_version": 1, "input_mode": "text"}
    if not configuration.get("representation_reviewed"):
        raise ValidationError("Descarga y revisa el PDF y confirma que puede enviarse a Gemini.")
    item = AdaptationSourceRepresentation.objects.filter(pk=configuration.get("representation_id"), source=source,
        source_sha256=source.sha256, status="ready").first()
    if not item:
        raise ValidationError("Prepara y revisa un PDF autorizado antes de generar.")
    return {"preparation_version": 1, "input_mode": "pdf", "representation_id": str(item.pk),
        "representation_sha256": item.sha256}


def pdf_for_generation(source, snapshot):
    item = AdaptationSourceRepresentation.objects.filter(pk=snapshot.get("representation_id"), source=source,
        source_sha256=source.sha256, sha256=snapshot.get("representation_sha256"), status="ready").first()
    if not item:
        raise PreparationFailure("pdf_invalid")
    with item.file.open("rb") as stream:
        data = stream.read(10 * 1024 * 1024 + 1)
    if len(data) != item.size or hashlib.sha256(data).hexdigest() != item.sha256:
        raise PreparationFailure("pdf_invalid")
    return data
