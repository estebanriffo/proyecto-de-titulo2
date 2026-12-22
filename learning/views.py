from allauth.account.decorators import verified_email_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, get_object_or_404, redirect
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Prefetch
from django.http import Http404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_POST
from uuid import uuid4

from activities.access import can_publish, visible_activities, with_recording_support
from .access import visible_analyses, visible_runs
from .forms import ReviewAnalysisForm, RetryAnalysisForm
from .metrics import run_metrics
from .reports import update_report
from adaptations.forms import SUPPORT_LABELS


def _result_rows(page):
    from .models import StudentInteractionEvent
    runs = page.object_list.prefetch_related(Prefetch(
        "events", queryset=StudentInteractionEvent.objects.order_by("sequence"), to_attr="result_events"))
    return [{"run": run, "position": page.start_index() + index,
             "metrics": run_metrics(run, events=run.result_events)} for index, run in enumerate(runs)]


@never_cache
@require_safe
@verified_email_required
def student_progress(request):
    from django.contrib.auth import get_user_model
    from django.db.models import Count, Q
    from .access import can_record_results, own_visible_runs
    current = get_user_model().objects.get(pk=request.user.pk)
    if not can_record_results(current):
        raise PermissionDenied
    runs = own_visible_runs(current).select_related("activity")
    totals = runs.aggregate(completed=Count("pk", filter=Q(status="completed")),
        in_progress=Count("pk", filter=Q(status="in_progress")))
    page = Paginator(runs.order_by("-created_at", "id"), 10).get_page(request.GET.get("page"))
    return render(request, "learning/student_progress.html", {"page": page,
        "rows": _result_rows(page), "totals": totals})


@never_cache
@require_safe
@verified_email_required
def results(request):
    if not can_publish(request.user):
        raise PermissionDenied
    reports = visible_analyses(request.user).select_related("student", "trigger_run__activity")
    runs = visible_runs(request.user).select_related("student", "activity")
    activity = None
    if request.GET.get("activity"):
        try:
            from uuid import UUID
            activity_id = UUID(request.GET["activity"])
        except (ValueError, TypeError):
            raise Http404 from None
        activity = get_object_or_404(with_recording_support(visible_activities(request.user)), pk=activity_id)
        runs = runs.filter(activity=activity)
        reports = reports.filter(trigger_run__activity=activity)
    page = Paginator(runs, 25).get_page(request.GET.get("page"))
    return render(request, "learning/results.html", {
        "page": page, "rows": _result_rows(page),
        "reports": Paginator(reports, 25).get_page(request.GET.get("report_page")),
        "selected_activity": activity,
    })


@never_cache
@require_safe
@verified_email_required
def student_history(request, student_id):
    if not can_publish(request.user):
        raise PermissionDenied
    runs = visible_runs(request.user).filter(student_id=student_id).select_related("student", "activity")
    first = runs.first()
    if first is None:
        raise Http404
    page = Paginator(runs, 25).get_page(request.GET.get("page"))
    rows = _result_rows(page)
    return render(request, "learning/student_history.html", {"student": first.student,
        "page": page, "rows": rows,
        "reports": Paginator(visible_analyses(request.user).filter(student_id=student_id).select_related("student", "trigger_run__activity"), 25).get_page(request.GET.get("report_page"))})


@never_cache
@require_safe
@verified_email_required
def analysis_status(request, analysis_id):
    return _analysis_page(request, analysis_id)


def _analysis_page(request, analysis_id, *, action_form=None, action=None, status=200):
    from adaptations.models import GeminiRequest
    if not can_publish(request.user):
        raise PermissionDenied
    report = get_object_or_404(visible_analyses(request.user), pk=analysis_id)
    from adaptations.services.generation import expire_requests
    expire_requests(report.owner)
    report.refresh_from_db()
    report = get_object_or_404(visible_analyses(request.user).select_related("student", "trigger_run__activity", "reviewed_by"), pk=analysis_id)
    from adaptations.services.gemini import configured, MESSAGES
    job = GeminiRequest.objects.filter(analysis=report, analysis_revision=report.revision).first()
    code = report.error_code
    if report.status == "pending" and not configured() and not code:
        code = "configuration_pending"
    messages = {**MESSAGES, "configuration_pending": "El análisis está pendiente: Gemini está deshabilitado o sin configurar.",
        "insufficient_data": "La ejecución no contiene respuestas evaluables. No se llamó al proveedor."}
    sections = [(label, report.content.get(key, [])) for key, label in (
        ("observations", "Observaciones"), ("strengths", "Fortalezas"),
        ("observed_difficulties", "Dificultades observadas"), ("suggestions", "Sugerencias de apoyos"))]
    from adaptations.models import ActivityAdaptation
    format_labels = dict(ActivityAdaptation.ActivityType.choices)
    evidence = [{**entry, "format_label": format_labels.get(entry.get("format"), entry.get("format")),
        "support_labels": [(SUPPORT_LABELS[key], enabled)
        for key, enabled in entry.get("supports", {}).items() if key in SUPPORT_LABELS]}
        for entry in report.evidence_snapshot.get("runs", [])]
    return render(request, "learning/analysis_status.html", {"report": report,
        "technical_status": job.get_status_display() if job else "Sin solicitud",
        "message": messages.get(code, "La interpretación generada queda pendiente de revisión docente." if report.status == "draft" else "El procesamiento conserva los resultados de la actividad."),
        "sections": sections, "projection": report.evidence_snapshot.get("projection", {}),
        "evidence": evidence, "metrics": run_metrics(report.trigger_run),
        "review_form": action_form if action == "review" else ReviewAnalysisForm(initial={"revision": report.revision}),
        "retry_form": action_form if action == "retry" else RetryAnalysisForm(initial={"revision": report.revision, "request_key": uuid4()}),
        "action_form": action_form,
    }, status=status)


def _update(request, analysis_id, *, retry=False):
    if not can_publish(request.user):
        raise PermissionDenied
    get_object_or_404(visible_analyses(request.user), pk=analysis_id)
    form = (RetryAnalysisForm if retry else ReviewAnalysisForm)(request.POST)
    status = 400
    if form.is_valid():
        try:
            update_report(user=request.user, analysis_id=analysis_id,
                revision=form.cleaned_data["revision"], retry_key=form.cleaned_data.get("request_key"))
            return redirect("learning:analysis_status", analysis_id=analysis_id)
        except ValidationError as error:
            form.add_error(None, error)
            status = 409
        except IntegrityError:
            form.add_error(None, "Otra solicitud reservó el reintento. Recarga el informe.")
            status = 409
    return _analysis_page(request, analysis_id, action_form=form,
        action="retry" if retry else "review", status=status)


@never_cache
@require_POST
@verified_email_required
def review_analysis(request, analysis_id):
    return _update(request, analysis_id)


@never_cache
@require_POST
@verified_email_required
def retry_analysis(request, analysis_id):
    return _update(request, analysis_id, retry=True)
