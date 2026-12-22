from allauth.account.decorators import verified_email_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.conf import settings
from uuid import uuid4
from django.db import transaction, IntegrityError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from activities.access import can_publish

from .access import visible_sources, visible_adaptations
from .models import AdaptationSource, ActivityAdaptation, GeminiRequest
from .forms import SourceConfigurationForm, SourceUploadForm, PublicationPreparationForm, PublicationReviewForm
from .schemas import SUPPORT_KEYS
from .services.docx import normalize_docx, normalized_text
from .services.evaluation import public_content


@never_cache
@require_safe
@verified_email_required
def adaptation_list(request):
    if not can_publish(request.user):
        raise PermissionDenied
    from .services.generation import expire_requests
    expire_requests(request.user)
    return render(request, "adaptations/list.html", {"sources": visible_sources(request.user), "adaptations": visible_adaptations(request.user),"copy_key":uuid4()})


@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def draft_editor(request, adaptation_id):
    from .editor_forms import DraftEditorForm
    from .services.editing import save_draft
    from django.contrib import messages
    if not can_publish(request.user):
        raise PermissionDenied
    draft = get_object_or_404(visible_adaptations(request.user).select_related("source"), pk=adaptation_id)
    if not visible_sources(request.user).filter(pk=draft.source_id).exists():
        raise Http404
    if draft.status != ActivityAdaptation.Status.DRAFT:
        return render(request, "adaptations/not_editable.html", {"draft": draft}, status=409)
    form = DraftEditorForm(request.POST if request.method == "POST" else None, draft=draft)
    status = 200
    if request.method == "POST":
        # Detecta también un conflicto cuando el contenido enviado tiene otros errores.
        try:
            revision = int(request.POST.get("revision", ""))
        except ValueError:
            revision = None
        valid = form.is_valid()
        if revision is not None and revision != draft.revision:
            form.add_error(None, "El borrador cambió en otra sesión. Tus cambios no se guardaron. Abre la versión actual en otra pestaña para comparar.")
            status = 409
        elif valid:
            try:
                save_draft(user=request.user, adaptation_id=draft.pk, revision=form.cleaned_data["revision"],
                    content=form.cleaned_data["content"], educational_level=form.cleaned_data["educational_level"])
            except ValidationError as error:
                form.add_error(None, error)
                status = 409 if getattr(error, "code", None) in ("revision_conflict", "not_editable") else 400
            else:
                messages.success(request, "Borrador guardado. La propuesta queda pendiente de revisión pedagógica.")
                return redirect("adaptations:editor", adaptation_id=draft.pk)
        else:
            status = 400
    source = draft.source
    from .visual_views import visual_urls
    catalog={"img_"+asset.pk.hex:{"description":asset.description,"url":reverse("adaptations:visual_candidate",args=[asset.pk])} for asset in source.visual_candidates.all()}
    for attachment in draft.visual_attachments.select_related("asset"):
        catalog[attachment.resource_key]={"description":attachment.asset.description,"url":reverse("adaptations:visual_candidate",args=[attachment.asset_id])}
    if source.kind == AdaptationSource.Kind.DOCX:
        source_text = normalized_text(source.normalized_content)
        source_objective = ""
    else:
        original = source.normalized_content.get("content", {})
        source_text = "\n".join([original.get("title", ""), original.get("instructions", ""), original.get("worked_example", "")] + [item["prompt"] for item in original.get("items", [])])
        for item in original.get("items", []):
            for collection in ("left", "right", "elements", "categories", "options"):
                source_text += "\n" + " · ".join(element["label"] for element in item.get(collection, []))
            source_text += "\n" + "\n".join(item.get("hints", []))
        source_objective = original.get("learning_objective", "")
    return render(request, "adaptations/editor.html", {"draft": draft, "form": form, "source_text": source_text,
        "reviewed_text": draft.input_snapshot.get("reviewed_text", ""),
        "reference_objective": draft.input_snapshot.get("learning_objective", source_objective or draft.learning_objective),
        "visual_catalog":catalog,"preview_content":public_content(draft.content),
        "has_unsaved_changes": request.method == "POST"}, status=status)


@transaction.non_atomic_requests
@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def publication(request, adaptation_id):
    from .services.publishing import prepare_publication, publish_adaptation
    from .models import review_keys
    if not can_publish(request.user):
        raise PermissionDenied
    draft = get_object_or_404(visible_adaptations(request.user), pk=adaptation_id)
    preparing = request.method == "POST" and request.POST.get("action") == "prepare"
    reviewing = request.method == "POST" and request.POST.get("action") == "publish"
    form = PublicationPreparationForm(request.POST if preparing else None, request.FILES if preparing else None, draft=draft)
    review = PublicationReviewForm(request.POST if reviewing else None, draft=draft, initial={"revision": draft.revision})
    status = 200
    if preparing and form.is_valid():
        try:
            draft = prepare_publication(user=request.user, adaptation_id=draft.pk, revision=form.cleaned_data["revision"],
                student_ids=list(form.cleaned_data["students"].values_list("pk", flat=True)), cover=form.cleaned_data["image"],
                course_ids=list(form.cleaned_data["courses"].values_list("pk", flat=True)))
        except (ValidationError, OSError) as error:
            form.add_error(None, error if isinstance(error, ValidationError) else "No se pudo guardar la portada. Inténtalo otra vez.")
            status = 409 if getattr(error, "code", None) in {"revision_conflict", "course_revision_conflict"} else 400
        else:
            return redirect("adaptations:publish", adaptation_id=draft.pk)
    elif reviewing and review.is_valid():
        try:
            activity = publish_adaptation(user=request.user, adaptation_id=draft.pk, revision=review.cleaned_data["revision"],
                    checks={key: review.cleaned_data[key] for key in review_keys(draft.content)})
        except (ValidationError, OSError) as error:
            review.add_error(None, error if isinstance(error, ValidationError) else "No se pudo publicar. Se conserva el borrador para volver a intentarlo.")
            status = 409 if getattr(error, "code", None) in {"revision_conflict", "course_revision_conflict"} else 400
        else:
            return redirect("activities:play", pk=activity.pk)
    from django.contrib.auth import get_user_model
    students = get_user_model().objects.filter(pk__in=draft.publication_settings.get("student_ids", [])).order_by("email")
    from courses.models import Course
    selected_courses = Course.objects.filter(pk__in=draft.publication_settings.get("course_ids", []), owner_id=draft.owner_id)
    return render(request, "adaptations/review.html", {"draft": draft, "form": form, "review": review, "students": students, "selected_courses": selected_courses}, status=status)


@never_cache
@require_safe
@verified_email_required
def draft_cover(request, adaptation_id):
    from .storage import PrivateSourceStorage
    if not can_publish(request.user):
        raise PermissionDenied
    draft = get_object_or_404(visible_adaptations(request.user), pk=adaptation_id)
    name = draft.publication_settings.get("cover_name")
    if not name:
        raise Http404
    try:
        return FileResponse(PrivateSourceStorage().open(name, "rb"), content_type="image/png")
    except OSError:
        raise Http404 from None


@transaction.non_atomic_requests
@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def source_upload(request):
    if not can_publish(request.user):
        raise PermissionDenied
    form = SourceUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        material = form.cleaned_data["material"]
        try:
            if material.name.lower().endswith(".docx"):
                kind, normalized = AdaptationSource.Kind.DOCX, normalize_docx(material)
            else:
                from .services.godot import import_adaptable_zip
                kind, normalized = AdaptationSource.Kind.GODOT_ZIP, import_adaptable_zip(material)
            source = AdaptationSource.objects.create(owner=request.user, kind=kind, original_file=material, normalized_content=normalized)
        except ValidationError as error:
            form.add_error("material", error)
        except OSError:
            form.add_error("material", "No se pudo conservar el original. Vuelve a intentar la carga.")
        else:
            if request.GET.get("guided")=="1":return redirect("adaptations:prepare",source_id=source.pk)
            return redirect("adaptations:source", pk=source.pk)
    return render(request, "adaptations/upload.html", {"form": form})


@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
@transaction.non_atomic_requests
def source_review(request, pk):
    if not can_publish(request.user):
        raise PermissionDenied
    source = get_object_or_404(visible_sources(request.user), pk=pk)
    if source.kind == AdaptationSource.Kind.DOCX:
        text = normalized_text(source.normalized_content)
    else:
        content = source.normalized_content.get("content", {})
        lines = [content.get(key, "") for key in ("title", "learning_objective", "instructions", "worked_example")]
        for item in content.get("items", []):
            lines.append(item["prompt"])
            for collection in ("left", "right", "elements", "categories", "options"):
                lines.extend(element["label"] for element in item.get(collection, []))
            lines.extend(item["hints"])
        text = "\n".join(line for line in lines if line)
    from .services.document_preparation import has_visual_content, request_preparation
    from .services.pdf_conversion import PreparationFailure
    from .models import AdaptationSourceRepresentation
    representations = AdaptationSourceRepresentation.objects.filter(source=source).order_by("-created_at")
    representation = representations.first()
    preparation_message = None
    if request.method == "POST" and request.POST.get("action") == "prepare_pdf":
        try:
            request_preparation(user=request.user, source=source)
            return redirect("adaptations:source", pk=source.pk)
        except PreparationFailure as error:
            preparation_message = str(error)
        except ValidationError:
            preparation_message = "No se puede preparar este material como PDF."
    initial = {"reviewed_text": text, "supports": list(SUPPORT_KEYS), "request_key": uuid4(),
        "input_mode": "pdf" if has_visual_content(source) else "text",
        "representation_id": representation.pk if representation and representation.status == "ready" else None}
    if source.kind == AdaptationSource.Kind.GODOT_ZIP:
        initial.update({"activity_type": content.get("activity_type", "relacionar"),
            "learning_objective": content.get("learning_objective", ""), "educational_level": content.get("educational_level", "")})
    generation_message = None
    job_id = request.GET.get("request")
    if job_id:
        from .services.generation import expire_requests
        from .services.gemini import MESSAGES
        expire_requests(request.user)
        try:
            job = get_object_or_404(GeminiRequest, pk=job_id, requested_by=request.user, adaptation__source=source)
        except ValidationError:
            raise Http404 from None
        initial.update(job.adaptation.input_snapshot)
        initial.update(request_key=job.request_key, parent_id=job.adaptation.parent_id,
            supports=[key for key, enabled in job.adaptation.supports.items() if enabled])
        generation_message = MESSAGES.get(job.error_code, "Solicitud guardada. Puedes consultar su estado reenviando el mismo formulario.")
    retry_id = request.GET.get("retry")
    if retry_id:
        try:
            parent = get_object_or_404(visible_adaptations(request.user), pk=retry_id, source=source, status="error")
        except ValidationError:
            raise Http404 from None
        initial.update(parent.input_snapshot)
        initial["supports"] = [key for key, enabled in parent.supports.items() if enabled]
        initial["parent_id"] = parent.pk
    form = SourceConfigurationForm(request.POST if request.method == "POST" and request.POST.get("action") != "prepare_pdf" else None, initial=initial)
    prepared = form.cleaned_data if request.method == "POST" and form.is_valid() else None
    if prepared and request.POST.get("action") in {"generate", "simulate"}:
        from .services.generation import prepare_adaptation, generate_adaptation
        from .services.gemini import MESSAGES
        if not prepared["request_key"]:
            form.add_error(None, "Recarga el formulario para obtener una clave de solicitud.")
        else:
            try:
                job = prepare_adaptation(user=request.user, source=source, configuration=prepared,
                    request_key=prepared["request_key"], simulated=request.POST["action"] == "simulate", parent_id=prepared["parent_id"])
                job, code = generate_adaptation(job.pk, user=request.user)
                if job.status == GeminiRequest.Status.SUCCEEDED:
                    return redirect("adaptations:draft_preview", adaptation_id=job.adaptation_id)
                generation_message = MESSAGES.get(code, "Generando adaptación. La solicitud está guardada; un reenvío conserva su estado.")
            except IntegrityError:
                form.add_error(None, "La clave ya está en uso. Recarga el formulario.")
            except ValidationError as error:
                form.add_error(None, error)
    return render(request, "adaptations/source.html", {"source": source, "form": form, "prepared": prepared,
        "generation_message": generation_message, "allow_simulated": settings.ADAPTATION_ALLOW_SIMULATED_PROVIDER,
        "has_visual_content": has_visual_content(source), "representations": representations,
        "representation": representation, "preparation_message": preparation_message,
        "preparation_error": PreparationFailure.MESSAGES.get(representation.error_code, "No se pudo preparar el PDF.") if representation and representation.status == "error" else None})


@never_cache
@require_safe
@verified_email_required
def source_pdf(request, pk, representation_id):
    from .models import AdaptationSourceRepresentation
    if not can_publish(request.user):
        raise PermissionDenied
    source = get_object_or_404(visible_sources(request.user), pk=pk)
    item = get_object_or_404(AdaptationSourceRepresentation, pk=representation_id, source=source, status="ready")
    try:
        response = FileResponse(item.file.open("rb"), as_attachment=True, filename="material-revisado.pdf", content_type="application/pdf")
    except OSError:
        raise Http404 from None
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return response


@never_cache
@require_safe
@verified_email_required
def source_original(request, pk):
    if not can_publish(request.user):
        raise PermissionDenied
    source = get_object_or_404(visible_sources(request.user), pk=pk)
    is_docx = source.kind == AdaptationSource.Kind.DOCX
    try:
        file = source.original_file.open("rb")
    except FileNotFoundError:
        raise Http404("El material original no está disponible.") from None
    return FileResponse(
        file, as_attachment=True,
        filename="material-original.docx" if is_docx else "material-original.zip",
        content_type=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if is_docx else "application/zip"
        ),
    )
