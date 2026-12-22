from pathlib import Path, PurePosixPath
from zipfile import BadZipFile

from allauth.account.decorators import verified_email_required
from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .access import can_publish, is_student, visible_activities, with_recording_support
from .forms import ActivityReviewForm, ActivityUploadForm
from .models import Activity
from .packages import ALLOWED_EXTENSIONS, publish_activity
from .audio import AUDIO_BRIDGE_NAME, package_response

TOKEN_SALT = "activities.web-package"


@never_cache
@require_safe
@verified_email_required
def activity_list(request):
    if not is_student(request.user):
        raise PermissionDenied
    from django.db.models import Prefetch, F
    from courses.models import CourseActivityAssignment
    links = CourseActivityAssignment.objects.filter(is_active=True, course__is_active=True,
        course__owner_id=F("activity__owner_id"),
        course__memberships__student=request.user, course__memberships__is_active=True,
        course__owner__is_active=True, course__owner__groups__name="docente",
        course__owner__emailaddress__verified=True, course__owner__emailaddress__primary=True,
        course__owner__emailaddress__email__iexact=F("course__owner__email")).exclude(
        course__owner__groups__name="estudiante").select_related("course").distinct()
    activities = with_recording_support(visible_activities(request.user)).prefetch_related(
        Prefetch("course_assignments", queryset=links, to_attr="student_course_links"))
    page = Paginator(activities, 12).get_page(request.GET.get("page"))
    return render(request, "activities/list.html", {"activities": page, "page": page})


@never_cache
@require_safe
@verified_email_required
def manage(request):
    if not can_publish(request.user):
        raise PermissionDenied
    page = Paginator(with_recording_support(visible_activities(request.user)), 12).get_page(request.GET.get("page"))
    return render(request, "activities/manage.html", {"activities": page, "page": page})


@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def upload(request):
    if not can_publish(request.user):
        raise PermissionDenied
    form = ActivityUploadForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            activity = publish_activity(
                owner=request.user, title=data["title"], description=data["description"],
                students=data["students"], package=data["package"], image=data["image"], courses=data["courses"],
            )
        except ValidationError as error:
            form.add_error("package", error)
        except (OSError, BadZipFile):
            form.add_error(None, "No se pudo guardar la actividad. Vuelve a seleccionar los archivos e inténtalo otra vez.")
        else:
            messages.success(request, "Actividad guardada. Pruébala y completa la revisión para publicarla.")
            return redirect("activities:play", pk=activity.pk)
    return render(request, "activities/upload.html", {"form": form})


@transaction.non_atomic_requests
@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def play(request, pk):
    activity = get_object_or_404(visible_activities(request.user), pk=pk)
    from adaptations.models import ActivityAdaptation
    adaptation = ActivityAdaptation.objects.filter(activity=activity).first()
    if adaptation is not None:
        if can_publish(request.user) and adaptation.content.get("schema_version") == 2:
            return redirect("adaptations:publish" if request.method == "POST" else "adaptations:draft_preview", adaptation_id=adaptation.pk)
        if request.method == "POST":
            from adaptations.forms import PublicationReviewForm
            from adaptations.models import REVIEW_KEYS
            from adaptations.services.publishing import publish_adaptation
            if not can_publish(request.user) or "revision" not in request.POST:
                raise PermissionDenied
            review = PublicationReviewForm(request.POST)
            if not review.is_valid():
                raise PermissionDenied
            try:
                publish_adaptation(user=request.user, adaptation_id=adaptation.pk, revision=review.cleaned_data["revision"],
                    checks={key: review.cleaned_data[key] for key in REVIEW_KEYS})
            except ValidationError as error:
                return render(request, "adaptations/not_editable.html", {"draft": adaptation}, status=409)
            return redirect("activities:play", pk=activity.pk)
        if can_publish(request.user):
            return redirect("adaptations:draft_preview", adaptation_id=adaptation.pk)
        from learning.runtime import player
        return player(request, activity=activity, adaptation=adaptation)
    # Las copias adaptadas requieren la revisión versionada de la SPEC 04.
    legacy_publication_allowed = can_publish(request.user) and not hasattr(activity, "adaptation")
    from courses.models import CourseActivityAssignment
    course_links = CourseActivityAssignment.objects.filter(activity=activity, is_active=True).select_related("course")
    course_snapshot = {str(link.course_id): link.course.revision for link in course_links}
    audience_token = signing.dumps({"activity": str(activity.pk), "courses": course_snapshot}, salt="activities.course-review")
    review_form = ActivityReviewForm(request.POST or None, initial={"audience_token": audience_token})
    if request.method == "POST":
        with transaction.atomic():
            from activities.assignments import assignment_gate
            from courses.services import publication_courses
            assignment_gate(write=True)
            activity = get_object_or_404(visible_activities(request.user).select_for_update(), pk=pk)
            if not can_publish(request.user) or hasattr(activity, "adaptation"):
                raise PermissionDenied
            if review_form.is_valid():
                try:
                    current_links = CourseActivityAssignment.objects.filter(activity=activity, is_active=True)
                    keys = list(current_links.values_list("course_id", flat=True))
                    if keys:
                        data = signing.loads(review_form.cleaned_data["audience_token"], salt="activities.course-review", max_age=3600)
                        if data.get("activity") != str(activity.pk) or set(data.get("courses", {})) != {str(k) for k in keys}:
                            raise ValidationError("Los cursos destinatarios cambiaron. Revisa esta página antes de publicar.")
                        publication_courses(owner_id=activity.owner_id, course_ids=keys, revisions=data["courses"])
                    elif not activity.students.exists() and activity.course_assignments.exists():
                        raise ValidationError("Selecciona un curso activo o alumnos individuales antes de publicar.")
                except (signing.BadSignature, ValidationError) as error:
                    review_form.add_error(None, error if isinstance(error, ValidationError) else "La revisión venció. Actualiza esta página para revisar los cursos.")
                else:
                    activity.is_active = True
                    activity.save(update_fields=["is_active"])
                    messages.success(request, "Actividad publicada para los destinatarios seleccionados.")
                    return redirect("activities:play", pk=activity.pk)
    from accounts.tutorials import legacy_activity_tutorial, tutorial_role
    token = signing.dumps({"activity": str(activity.pk), "user": request.user.pk}, salt=TOKEN_SALT)
    return render(request, "activities/play.html", {
        "tutorial": legacy_activity_tutorial(tutorial_role(request.user), legacy_publication_allowed and not activity.is_active),
        "activity": activity,
        "review_form": review_form,
        "course_destinations": [link.course for link in course_links],
        "can_publish_activity": legacy_publication_allowed,
        "game_url": reverse("activities:asset", kwargs={"token": token, "filename": activity.entrypoint}),
    })


@never_cache
@require_safe
@verified_email_required
def cover(request, pk):
    activity = get_object_or_404(visible_activities(request.user), pk=pk)
    path = Path(settings.GODOT_ACTIVITIES_ROOT) / str(activity.pk) / "cover.png"
    try:
        return FileResponse(path.open("rb"), content_type="image/png")
    except FileNotFoundError:
        # Una copia preparada guarda su portada privada antes de publicar el paquete.
        # visible_activities ya excluyó las copias inactivas para estudiantes/otros docentes.
        if not activity.is_active:
            from adaptations.models import ActivityAdaptation
            from adaptations.storage import PrivateSourceStorage
            adaptation = ActivityAdaptation.objects.filter(activity=activity).first()
            name = adaptation.publication_settings.get("cover_name") if adaptation else None
            if name:
                try:
                    return FileResponse(PrivateSourceStorage().open(name, "rb"), content_type="image/png")
                except (OSError, ValueError):
                    pass
        raise Http404 from None


@never_cache
@require_safe
def asset(request, token, filename):
    # El iframe tiene un origen opaco y descarga los archivos sin cookies.
    # El enlace firmado identifica al usuario; sus permisos se vuelven a consultar.
    try:
        payload = signing.loads(token, salt=TOKEN_SALT, max_age=7200)
        user = get_user_model().objects.get(pk=payload["user"], is_active=True)
        if not EmailAddress.objects.filter(user=user, verified=True, primary=True).exists():
            raise PermissionDenied
        activity = get_object_or_404(visible_activities(user), pk=payload["activity"])
        from adaptations.models import ActivityAdaptation
        from adaptations.services.godot import template_record
        adaptation = ActivityAdaptation.objects.filter(activity=activity).first()
        if adaptation:
            record, _ = template_record(adaptation.activity_type, adaptation.template_version)
            if filename != AUDIO_BRIDGE_NAME and filename not in record["files"]:
                raise Http404
    except (signing.BadSignature, KeyError, ValueError, ValidationError, get_user_model().DoesNotExist):
        raise Http404 from None
    root = Path(settings.GODOT_ACTIVITIES_ROOT).resolve() / str(activity.pk) / "package"
    path = (root / filename).resolve()
    if (
        not path.is_relative_to(root) or path.suffix.lower() not in ALLOWED_EXTENSIONS
        or (path.suffix.lower() == ".html" and PurePosixPath(filename) != PurePosixPath(activity.entrypoint))
    ):
        raise Http404
    bridge_url = reverse("activities:asset", kwargs={"token": token, "filename": AUDIO_BRIDGE_NAME})
    try:
        response = package_response(path, filename=filename, bridge_url=bridge_url)
    except (OSError, ValueError):
        raise Http404 from None
    package_url = request.build_absolute_uri(reverse("activities:asset", kwargs={"token": token, "filename": activity.entrypoint}))
    package_source = package_url.rsplit("/", 1)[0] + "/"
    response["Access-Control-Allow-Origin"] = "*"
    response["Cross-Origin-Resource-Policy"] = "cross-origin"
    response["Referrer-Policy"] = "no-referrer"
    response["X-Frame-Options"] = "SAMEORIGIN"
    response["Content-Security-Policy"] = (
        "sandbox allow-scripts allow-pointer-lock; default-src 'none'; "
        f"script-src {package_source} {request.build_absolute_uri(bridge_url)} 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'; "
        f"connect-src {package_source}; img-src {package_source} data: blob:; "
        "style-src 'unsafe-inline'; worker-src blob:; media-src blob:; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
    )
    return response
