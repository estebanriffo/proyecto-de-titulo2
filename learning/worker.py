"""Trabajo persistente dentro de Django; reserva compartida, sin broker ni reintentos."""
from copy import deepcopy

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError, ObjectDoesNotExist
from django.db import transaction, connection
from django.utils import timezone

from adaptations.models import GeminiRequest
from adaptations.services.gemini import configured, ProviderFailure
from adaptations.services.generation import reserve_request, expire_requests
from .access import visible_analyses, can_record_results
from .analysis import prepare_analysis, provider_projection
from .models import LearningAnalysis
from .metrics import run_metrics
from .provider import GeminiLearningProvider, validate_narrative, PROMPT_VERSION


def _terminate(job_id, code, *, invalid=False):
    owner_id = GeminiRequest.objects.filter(pk=job_id).values_list("requested_by_id", flat=True).first()
    if owner_id is None:
        return "removed"
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=owner_id)
        job = GeminiRequest.objects.select_for_update().filter(pk=job_id).first()
        if job is None:
            return "removed"
        if job.status not in ("pending", "processing"):
            return job.status
        job.status, job.finished_at, job.error_code = "error", timezone.now(), code
        job.save()
        LearningAnalysis.objects.filter(pk=job.analysis_id, revision=job.analysis_revision).update(
            status="invalidated" if invalid else ("insufficient_data" if code == "insufficient_data" else "error"), error_code=code,
            reviewed_by=None, reviewed_at=None)
        return job.status


def process_analysis(job_id, *, provider=None):
    if not connection.get_autocommit() and not all(getattr(block, "_from_testcase", False) for block in connection.atomic_blocks):
        raise RuntimeError("El trabajador debe ejecutarse fuera de transacciones externas para no bloquear durante la llamada.")
    job = GeminiRequest.objects.select_related("requested_by").filter(pk=job_id, purpose="analysis").first()
    if job is None:
        return "removed"
    try:
        expire_requests(job.requested_by)
    except ObjectDoesNotExist:
        return "removed"
    if not GeminiRequest.objects.filter(pk=job_id).exists():
        return "removed"
    job.refresh_from_db()
    if job.status not in ("pending", "processing"):
        return job.status
    if job.status == "processing":
        return "processing"
    try:
        report = prepare_analysis(job.analysis_id)
    except ObjectDoesNotExist:
        return "removed"
    except (PermissionDenied, ValidationError):
        return _terminate(job_id, "permission_revoked", invalid=True)
    if not run_metrics(report.trigger_run)["units_answered"]:
        return _terminate(job_id, "insufficient_data")
    if provider is None and not configured():
        with transaction.atomic():
            waiting = GeminiRequest.objects.select_for_update().filter(pk=job_id).first()
            if waiting is None:
                return "removed"
            if waiting.status == "pending":
                waiting.error_code = "configuration_pending"
                waiting.save()
                LearningAnalysis.objects.filter(pk=report.pk, revision=waiting.analysis_revision, status="pending").update(error_code="configuration_pending")
        return "pending"
    try:
        job, claimed = reserve_request(job_id)
    except ObjectDoesNotExist:
        return "removed"
    except PermissionDenied:
        return _terminate(job_id, "permission_revoked", invalid=True)
    if not claimed:
        LearningAnalysis.objects.filter(pk=report.pk, revision=job.analysis_revision, status="pending").update(error_code=job.error_code)
        return job.status
    with transaction.atomic():
        current = LearningAnalysis.objects.select_for_update().filter(pk=report.pk).first()
        if current is None:
            return "removed"
        if current.revision != job.analysis_revision or not visible_analyses(job.requested_by).filter(pk=current.pk).exists() or not can_record_results(current.student):
            invalid = True
        else:
            current.status, current.error_code = "processing", ""
            current.save(update_fields=["status", "error_code"])
            invalid = False
    if invalid:
        return _terminate(job_id, "permission_revoked", invalid=True)
    projection = provider_projection(report)
    failure, proposal = None, None
    try:
        proposal = (provider or GeminiLearningProvider()).generate(deepcopy(projection))
        content = validate_narrative(proposal.content, projection)
    except (ProviderFailure, ValidationError) as error:
        failure = error if isinstance(error, ProviderFailure) else ProviderFailure("invalid_structure")
    except Exception:
        failure = ProviderFailure("provider_unavailable", unknown=True)
    with transaction.atomic():
        if not get_user_model().objects.select_for_update().filter(pk=job.requested_by_id).exists():
            return "removed"
        # No se recupera automáticamente una llamada cuyo resultado es desconocido.
        expire_requests(job.requested_by)
        job = GeminiRequest.objects.select_for_update().filter(pk=job_id).first()
        current = LearningAnalysis.objects.select_for_update().filter(pk=report.pk).first()
        if job is None or current is None:
            return "removed"
        if job.status != "processing" or current.revision != job.analysis_revision:
            return job.status
        valid = visible_analyses(job.requested_by).filter(pk=current.pk).exists() and can_record_results(current.student)
        if not valid:
            failure = ProviderFailure("permission_revoked")
        now = timezone.now()
        job.finished_at = now
        if failure:
            job.status, job.error_code = ("unknown" if failure.unknown else "error"), failure.code
            LearningAnalysis.objects.filter(pk=current.pk, revision=job.analysis_revision).update(
                status="error" if valid else "invalidated", error_code=failure.code, reviewed_by=None, reviewed_at=None)
        else:
            current.content, current.status, current.generated_at = content, "draft", now
            current.model_id, current.prompt_version, current.error_code = proposal.model_id, PROMPT_VERSION, ""
            current.save()
            job.status, job.input_tokens, job.output_tokens = "succeeded", proposal.input_tokens, proposal.output_tokens
        job.save()
        return job.status


def process_batch(*, limit=10, provider=None, maintenance=None):
    # También visita reservas vencidas; las pendientes futuras no consumen intentos.
    from django.db.models import Q
    now = timezone.now()
    query = GeminiRequest.objects.filter(purpose="analysis").filter(
        Q(status="pending") & (Q(next_eligible_at__isnull=True) | Q(next_eligible_at__lte=now))
        | Q(status="processing", lease_expires_at__lte=now)).order_by("created_at", "id")
    ids = list(query.values_list("pk", flat=True)[:limit])
    results = []
    for pk in ids:
        if maintenance is not None:
            maintenance()
        results.append(process_analysis(pk, provider=provider))
    return results
