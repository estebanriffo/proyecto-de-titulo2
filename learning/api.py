"""API estudiantil: sesión, CSRF, identidad del servidor y entradas acotadas."""
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view
from rest_framework.response import Response

from activities.access import visible_activities
from adaptations.models import ActivityAdaptation
from adaptations.services.evaluation import public_content
from adaptations.services.godot import read_json
from .services import _student_from_request, start_or_resume_run, submit_answer, request_hint, finish_run, get_hint_state
from .metrics import run_metrics


def _data(request, required, optional=()):
    if request.content_type != "application/json" or len(request.body) > 8192:
        raise ValidationError("Envía un objeto JSON acotado.")
    data = read_json(request.body)
    if not set(required) <= set(data) or set(data) - set(required) - set(optional):
        raise ValidationError("La solicitud contiene campos incompletos o no permitidos.")
    return data


def _error(error):
    code = getattr(error, "code", None) or "invalid_request"
    return Response({"error": error.messages[0], "code": code}, status=409 if code.endswith("conflict") or code in {"run_closed", "run_content_changed"} else 400)


@never_cache
@api_view(["GET"])
def content(request, pk):
    student = _student_from_request(request)
    activity = get_object_or_404(visible_activities(student), pk=pk)
    adaptation = get_object_or_404(ActivityAdaptation, activity=activity, status="published")
    return Response(public_content(adaptation.content))


@never_cache
@api_view(["POST"])
def runs(request, pk):
    try:
        data = _data(request, ["request_key"])
        run, created = start_or_resume_run(request=request, activity_id=pk, request_key=data["request_key"])
        return Response({"run_id": str(run.pk), "status": run.status, "created": created, "metrics": run_metrics(run),
            "hint_state": get_hint_state(request=request, activity_id=pk, run_id=run.pk)})
    except ValidationError as error:
        return _error(error)


@never_cache
@api_view(["POST"])
def attempt(request, pk):
    try:
        data = _data(request, ["run_id", "event_id", "item_id", "selection"], ["element_id"])
        return Response(submit_answer(request=request, activity_id=pk, **data))
    except ValidationError as error:
        return _error(error)


@never_cache
@api_view(["POST"])
def hint(request, pk):
    try:
        data = _data(request, ["run_id", "event_id", "unit_key", "hint_index"])
        return Response(request_hint(request=request, activity_id=pk, **data))
    except ValidationError as error:
        return _error(error)


@never_cache
@api_view(["GET"])
def hint_state(request, pk, run_id):
    try:
        return Response(get_hint_state(request=request, activity_id=pk, run_id=run_id))
    except ValidationError as error:
        return _error(error)


@never_cache
@api_view(["POST"])
def finish(request, pk, run_id):
    try:
        _data(request, [])
        run, created = finish_run(request=request, activity_id=pk, run_id=run_id)
        metrics = run_metrics(run)
        return Response({"run_id": str(run.pk), "status": run.status, "created": created, "metrics": metrics,
            "message": "Actividad finalizada. Resolviste todas las unidades." if metrics["fully_resolved"] else "Actividad finalizada. Quedaron unidades sin resolver; puedes volver a practicar."})
    except ValidationError as error:
        return _error(error)
