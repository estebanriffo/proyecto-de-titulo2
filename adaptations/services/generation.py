"""Reserva compartida PostgreSQL; la llamada externa nunca mantiene bloqueos."""
from datetime import timedelta
from copy import deepcopy
from uuid import UUID

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from activities.access import can_publish
from adaptations.access import visible_adaptations, visible_sources
from adaptations.models import ActivityAdaptation, GeminiRequest
from adaptations.schemas import SUPPORT_KEYS
from .gemini import GeminiProvider, SimulatedProvider, ProviderFailure, PROMPT_VERSION, configured, validate_proposal
from .godot import default_template_version, template_record


def _user(user_id):
    user = get_user_model().objects.get(pk=user_id)
    if not can_publish(user) or not EmailAddress.objects.filter(user=user, primary=True, verified=True).exists():
        raise PermissionDenied
    return user


def _authorized(job, user):
    if job.purpose == GeminiRequest.Purpose.ADAPTATION:
        return (visible_adaptations(user).filter(pk=job.adaptation_id).exists()
            and visible_sources(user).filter(pk=job.adaptation.source_id).exists()
            and job.adaptation.status == ActivityAdaptation.Status.GENERATING)
    from learning.access import visible_analyses
    return visible_analyses(user).filter(pk=job.analysis_id, revision=job.analysis_revision).exists()


def _expire(user_id, now):
    for job in GeminiRequest.objects.select_for_update().filter(requested_by_id=user_id,
            status=GeminiRequest.Status.PROCESSING, lease_expires_at__lte=now):
        job.status, job.error_code, job.finished_at = GeminiRequest.Status.UNKNOWN, "expired", now
        job.save()
        if job.adaptation_id:
            adaptation = ActivityAdaptation.objects.select_for_update().get(pk=job.adaptation_id)
            if adaptation.status == ActivityAdaptation.Status.GENERATING:
                # El cambio técnico no requiere que el permiso docente siga vigente.
                ActivityAdaptation.objects.filter(pk=adaptation.pk).update(status="error", error_code="expired", generation_finished_at=now)
        elif job.analysis_id:
            from learning.models import LearningAnalysis
            LearningAnalysis.objects.filter(pk=job.analysis_id, revision=job.analysis_revision, status__in=["pending", "processing"]).update(status="error", error_code="expired")


def expire_requests(user):
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=user.pk)
        _expire(user.pk, timezone.now())


def reserve_request(request_id):
    """Reutilizable por el futuro trabajador de análisis. Cuotas móviles de 60 s y 24 h."""
    owner_id = GeminiRequest.objects.values_list("requested_by_id", flat=True).get(pk=request_id)
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=owner_id)
        now = timezone.now()
        _expire(owner_id, now)
        job = GeminiRequest.objects.select_for_update().get(pk=request_id)
        if job.status != GeminiRequest.Status.PENDING:
            return job, False
        user = _user(owner_id)
        if not _authorized(job, user):
            raise PermissionDenied
        running = GeminiRequest.objects.filter(requested_by_id=owner_id, status="processing").first()
        if running:
            job.error_code, job.next_eligible_at = "busy", running.lease_expires_at
            job.save()
            return job, False
        started = GeminiRequest.objects.filter(requested_by_id=owner_id, started_at__isnull=False)
        waits = []
        for seconds, limit in ((60, settings.GEMINI_REQUESTS_PER_MINUTE), (86400, settings.GEMINI_REQUESTS_PER_DAY)):
            dates = list(started.filter(started_at__gt=now - timedelta(seconds=seconds)).order_by("started_at").values_list("started_at", flat=True))
            if len(dates) >= limit:
                waits.append(dates[len(dates) - limit] + timedelta(seconds=seconds))
        if waits:
            job.error_code, job.next_eligible_at = "quota_reached", max(waits)
            job.save()
            return job, False
        job.status, job.started_at = GeminiRequest.Status.PROCESSING, now
        lease = 90 if job.purpose == GeminiRequest.Purpose.ADAPTATION else settings.LEARNING_ANALYSIS_LEASE_SECONDS
        job.lease_expires_at = now + timedelta(seconds=lease)
        job.next_eligible_at, job.error_code = None, ""
        job.save()
        if job.adaptation_id:
            ActivityAdaptation.objects.filter(pk=job.adaptation_id).update(generation_started_at=now)
        return job, True


def prepare_adaptation(*, user, source, configuration, request_key, simulated=False, parent_id=None):
    key = UUID(str(request_key))
    if simulated and not settings.ADAPTATION_ALLOW_SIMULATED_PROVIDER:
        raise PermissionDenied
    snapshot = {name: configuration[name] for name in ("reviewed_text", "learning_objective", "educational_level", "activity_type")}
    selected = configuration["supports"]
    snapshot["supports"] = {key: (selected[key] if isinstance(selected, dict) else key in selected) for key in SUPPORT_KEYS}
    snapshot["provider"] = "simulated" if simulated else "gemini"
    from .document_preparation import preparation_snapshot
    preparation = preparation_snapshot(user=user, source=source, configuration=configuration)
    snapshot.update(preparation)
    visual_mode = configuration.get("visual_mode") or "text"
    if visual_mode not in {"text", "visual", "mixed"}:raise ValidationError("Selecciona una modalidad visual válida.")
    catalog = {}
    if visual_mode != "text":
        from adaptations.models import AdaptationVisualAsset
        selected_assets = configuration.get("selected_assets", [])
        if not isinstance(selected_assets,list) or len(selected_assets)>20 or len(set(map(str,selected_assets)))!=len(selected_assets):
            raise ValidationError("Selecciona hasta 20 imágenes distintas.")
        assets=list(AdaptationVisualAsset.objects.filter(source=source,pk__in=selected_assets).order_by("id"))
        if len(assets)!=len(selected_assets):raise ValidationError("Una imagen seleccionada no pertenecece a este material.")
        catalog={f"img_{index+1}":{"id":str(asset.pk),"sha256":asset.sha256,"width":asset.width,
            "height":asset.height,"description":asset.description,"mime_type":"image/png"} for index,asset in enumerate(assets)}
        snapshot.update(visual_mode=visual_mode,visual_asset_catalog=catalog)
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=user.pk)
        user = _user(user.pk)
        if not visible_sources(user).filter(pk=source.pk).exists():
            raise PermissionDenied
        previous = GeminiRequest.objects.filter(request_key=key).first()
        if previous:
            comparable = snapshot
            if previous.adaptation_id and "preparation_version" not in previous.adaptation.input_snapshot and snapshot["input_mode"] == "text":
                comparable = {key: value for key, value in snapshot.items() if key not in {"preparation_version", "input_mode"}}
            if (previous.requested_by_id != user.pk or not previous.adaptation_id
                    or previous.adaptation.source_id != source.pk or previous.adaptation.input_snapshot != comparable
                    or str(previous.adaptation.parent_id or "") != str(parent_id or "")):
                raise ValidationError("La clave ya identifica otra solicitud. Recarga el formulario para generar otra.")
            return previous
        if ActivityAdaptation.objects.filter(request_key=key).exists():
            raise ValidationError("La clave ya identifica otra adaptación.")
        if parent_id and not visible_adaptations(user).filter(pk=parent_id, source=source, status="error").exists():
            raise ValidationError("El reintento debe referirse a una adaptación fallida de esta fuente.")
        from .godot import visual_template_version
        version = visual_template_version() if visual_mode != "text" else default_template_version()
        template_record(snapshot["activity_type"], version)
        adaptation = ActivityAdaptation.objects.create(owner=user, source=source, parent_id=parent_id, request_key=key,
            activity_type=snapshot["activity_type"], learning_objective=snapshot["learning_objective"],
            educational_level=snapshot["educational_level"], supports=snapshot["supports"], input_snapshot=snapshot,
            template_version=version, prompt_version=PROMPT_VERSION)
        from adaptations.models import AdaptationVisualAttachment
        for resource_key,metadata in catalog.items():
            AdaptationVisualAttachment.objects.create(adaptation=adaptation,asset_id=metadata["id"],resource_key=resource_key,sha256=metadata["sha256"])
        return GeminiRequest.objects.create(request_key=key, requested_by=user, purpose="adaptation", adaptation=adaptation)


def generate_adaptation(job_id, *, user, provider=None):
    job = GeminiRequest.objects.get(pk=job_id)
    if job.requested_by_id != user.pk or job.purpose != GeminiRequest.Purpose.ADAPTATION:
        raise PermissionDenied
    user = _user(user.pk)
    if not visible_sources(user).filter(pk=job.adaptation.source_id).exists() or not visible_adaptations(user).filter(pk=job.adaptation_id).exists():
        raise PermissionDenied
    expire_requests(user)
    job.refresh_from_db()
    if job.status != GeminiRequest.Status.PENDING:
        return job, job.error_code
    simulated = job.adaptation.input_snapshot["provider"] == "simulated"
    if simulated and not settings.ADAPTATION_ALLOW_SIMULATED_PROVIDER:
        raise PermissionDenied
    if not simulated and not configured() and provider is None:
        return job, "configuration_pending"
    job, claimed = reserve_request(job_id)
    if not claimed:
        return job, job.error_code
    expected_revision = job.adaptation.revision
    configuration = deepcopy(job.adaptation.input_snapshot)
    # La llamada de red queda fuera de la transacción de reserva.
    failure, proposal = None, None
    try:
        call_configuration = deepcopy(configuration)
        if configuration.get("input_mode") == "pdf":
            from .document_preparation import pdf_for_generation
            from .pdf_conversion import PreparationFailure
            try:
                call_configuration["_pdf_bytes"] = pdf_for_generation(job.adaptation.source, configuration)
            except (PreparationFailure, OSError):
                raise ProviderFailure("pdf_invalid") from None
        proposal = (provider or (SimulatedProvider() if simulated else GeminiProvider())).generate(call_configuration)
        validated_content = validate_proposal(proposal.content, configuration)
    except ProviderFailure as error:
        failure = error
    except Exception:
        # No se registran mensajes ni respuestas crudas del proveedor.
        failure = ProviderFailure("provider_unavailable", unknown=True)
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=user.pk)
        now = timezone.now()
        _expire(user.pk, now)
        job = GeminiRequest.objects.select_for_update().get(pk=job_id)
        if job.status != GeminiRequest.Status.PROCESSING:
            return job, job.error_code  # La respuesta tardía no revive una solicitud vencida.
        adaptation = ActivityAdaptation.objects.select_for_update().get(pk=job.adaptation_id)
        try:
            authorized = _authorized(job, _user(user.pk))
        except PermissionDenied:
            authorized = False
        if not authorized:
            failure = ProviderFailure("permission_revoked")
        elif adaptation.revision != expected_revision or adaptation.input_snapshot != configuration:
            failure = ProviderFailure("invalid_structure")
        job.finished_at = now
        if not failure and validated_content.get("schema_version")==2:
            from .visual_assets import verify_attachments
            try:
                adaptation.visual_attachments.exclude(resource_key__in=validated_content["visual_assets"]).delete()
                verify_attachments(adaptation,content=validated_content)
            except (ValidationError,OSError):failure=ProviderFailure("invalid_structure")
        if failure:
            job.status = GeminiRequest.Status.UNKNOWN if failure.unknown else GeminiRequest.Status.ERROR
            job.error_code = failure.code
            job.validation_diagnostics = failure.diagnostics
            ActivityAdaptation.objects.filter(pk=adaptation.pk).update(status="error", error_code=failure.code, generation_finished_at=now)
        else:
            adaptation.content, adaptation.status = validated_content, ActivityAdaptation.Status.DRAFT
            adaptation.model_id = proposal.model_id
            adaptation.input_tokens, adaptation.output_tokens = proposal.input_tokens, proposal.output_tokens
            adaptation.generation_started_at, adaptation.generation_finished_at = job.started_at, now
            adaptation.save()
            job.status = GeminiRequest.Status.SUCCEEDED
            job.input_tokens, job.output_tokens = proposal.input_tokens, proposal.output_tokens
        job.save()
    return job, job.error_code
