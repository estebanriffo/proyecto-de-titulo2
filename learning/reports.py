"""Revisión humana y reintento explícito; nunca llaman al proveedor."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from adaptations.models import GeminiRequest
from adaptations.services.generation import expire_requests
from .access import visible_analyses
from .models import LearningAnalysis


def update_report(*, user, analysis_id, revision, retry_key=None):
    # Mismo orden que las reservas y la materialización del trabajador.
    owner_id = get_object_or_404(visible_analyses(user), pk=analysis_id).owner_id
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=owner_id)
        report = get_object_or_404(
            LearningAnalysis.objects.select_for_update(), pk=analysis_id,
        )
        expire_requests(report.owner)
        report.refresh_from_db()
        get_object_or_404(visible_analyses(user), pk=report.pk)
        if retry_key is not None:
            previous = GeminiRequest.objects.filter(request_key=retry_key).first()
            if previous is not None:
                if (previous.analysis_id == report.pk and previous.analysis_revision == revision + 1
                        and report.revision == revision + 1):
                    return report  # Doble envío del mismo formulario.
                raise ValidationError("La clave del reintento ya fue utilizada.")
        if revision != report.revision:
            raise ValidationError("El informe cambió. Recarga la página antes de confirmar.")
        if retry_key is None:
            if report.status == "reviewed":
                return report
            if report.status != "draft":
                raise ValidationError("Solo se puede revisar una interpretación generada.")
            report.status, report.reviewed_by, report.reviewed_at = "reviewed", user, timezone.now()
            report.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        else:
            job = GeminiRequest.objects.filter(analysis=report, analysis_revision=revision).first()
            if report.status != "error" or job is None or job.status not in ("error", "unknown"):
                raise ValidationError("Solo se puede reintentar un análisis fallido o de resultado desconocido.")
            # El cambio de revisión se concentra aquí, bajo bloqueo. Se conserva
            # toda la evidencia, el corte y la caducidad; la solicitud antigua queda intacta.
            LearningAnalysis.objects.filter(pk=report.pk, revision=revision).update(
                revision=revision + 1, status="pending", content={}, generated_at=None,
                reviewed_by=None, reviewed_at=None, model_id="", error_code="",
            )
            report.refresh_from_db()
            report.full_clean()
            GeminiRequest.objects.create(
                requested_by=report.owner, purpose="analysis", analysis=report,
                analysis_revision=report.revision, request_key=retry_key,
            )
        return report
