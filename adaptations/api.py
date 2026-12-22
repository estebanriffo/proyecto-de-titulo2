"""API docente de generación, autenticada con sesión y CSRF de DRF."""
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .access import visible_adaptations, visible_sources
from .forms import SourceConfigurationForm
from .models import GeminiRequest, ActivityAdaptation
from .services.gemini import MESSAGES
from .services.generation import _user, prepare_adaptation, generate_adaptation, expire_requests


def job_response(job, code=""):
    from .diagnostics import diagnostic_messages
    draft = ActivityAdaptation.objects.get(pk=job.adaptation_id)
    return {"id": str(draft.pk), "request_key": str(job.request_key), "status": draft.status,
        "validation_diagnostics": job.validation_diagnostics,
        "validation_messages": diagnostic_messages(job.validation_diagnostics),
        "retry_url": reverse("adaptations:source", args=[draft.source_id])+f"?retry={draft.pk}" if draft.status == "error" else None,
        "request_status": job.status, "error_code": code or job.error_code,
        "message": MESSAGES.get(code or job.error_code, "Propuesta pendiente de revisión." if job.status == "succeeded" else "Generando adaptación."),
        "next_eligible_at": job.next_eligible_at.isoformat() if job.next_eligible_at else None,
        "preview_url": reverse("adaptations:draft_preview", args=[draft.pk]) if draft.status == "draft" else None}


@transaction.non_atomic_requests
@never_cache
@api_view(["POST"])
def generate(request):
    user = _user(request.user.pk)
    data = request.data
    if (not isinstance(data, dict) or set(data) - {"source_id", "request_key", "parent_id", "simulated",
            "reviewed_text", "learning_objective", "educational_level", "activity_type", "supports",
            "input_mode", "representation_id", "representation_reviewed", "visual_mode"}
            or type(data.get("simulated", False)) is not bool):
        return Response({"error": "Envía únicamente la configuración educativa y la clave de solicitud."}, status=400)
    form = SourceConfigurationForm(data)
    if not form.is_valid() or not form.cleaned_data.get("request_key"):
        return Response({"error": "Revisa los campos y la clave de solicitud.", "fields": list(form.errors)}, status=400)
    try:
        source = get_object_or_404(visible_sources(user), pk=data.get("source_id"))
    except (ValidationError, ValueError, TypeError):
        return Response({"error": "Material no disponible."}, status=404)
    try:
        job = prepare_adaptation(user=user, source=source, configuration=form.cleaned_data,
            request_key=form.cleaned_data["request_key"], simulated=data.get("simulated", False), parent_id=form.cleaned_data["parent_id"])
        job, code = generate_adaptation(job.pk, user=user)
    except (ValidationError, IntegrityError):
        return Response({"error": "La solicitud no es válida o su clave ya está en uso. Revisa el formulario."}, status=409)
    return Response(job_response(job, code), status=200 if job.status == "succeeded" else 202)


@never_cache
@api_view(["GET", "POST"])
def state(request, adaptation_id):
    user = _user(request.user.pk)
    adaptation = get_object_or_404(visible_adaptations(user), pk=adaptation_id)
    if not visible_sources(user).filter(pk=adaptation.source_id).exists():
        raise PermissionDenied
    if request.method == "POST":
        if request.content_type != "application/json":
            return Response({"error": "Envía la propuesta como JSON."}, status=415)
        from .services.editing import save_draft
        from .services.godot import read_json
        try:
            data = read_json(request.body)
            if set(data) != {"revision", "content", "educational_level"}:
                raise ValidationError("Envía la revisión, la propuesta y el nivel educativo.")
            draft = save_draft(user=user, adaptation_id=adaptation.pk, revision=data["revision"],
                content=data["content"], educational_level=data["educational_level"])
        except ValidationError as error:
            code = getattr(error, "code", None) or "invalid_content"
            return Response({"error": error.messages[0], "code": code}, status=409 if code in ("revision_conflict", "not_editable") else 400)
        return Response({"id": str(draft.pk), "status": draft.status, "revision": draft.revision,
            "editor_url": reverse("adaptations:editor", args=[draft.pk]),
            "preview_url": reverse("adaptations:draft_preview", args=[draft.pk])})
    expire_requests(adaptation.owner)
    adaptation.refresh_from_db()
    job = GeminiRequest.objects.filter(adaptation_id=adaptation.pk).first()
    metadata = {"id": str(adaptation.pk), "status": adaptation.status, "revision": adaptation.revision,
        "editor_url": reverse("adaptations:editor", args=[adaptation.pk]) if adaptation.status == "draft" else None}
    if not job:
        return Response(metadata)
    from .services.gemini import configured
    code = "configuration_pending" if job.status == "pending" and adaptation.input_snapshot.get("provider", "gemini") == "gemini" and not configured() else ""
    return Response({**job_response(job, code), **metadata})
