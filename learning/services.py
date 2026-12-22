from uuid import UUID

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from activities.access import visible_activities
from activities.assignments import assignment_gate, activity_read_lock, student_start_lock

from .access import recording_students
from .hints import hint_states, run_hint_state
from .models import StudentActivityRun, StudentInteractionEvent, StudentRunStartRequest, published_snapshot


def _student_from_request(request):
    if not request.user.is_authenticated:
        raise PermissionDenied
    student = recording_students().filter(pk=request.user.pk).first()
    if student is None:
        raise PermissionDenied
    return student


def start_or_resume_run(*, request, activity_id, request_key):
    """Servicio interno. La futura API POST aportará sesión autenticada y CSRF."""
    student = _student_from_request(request)
    try:
        request_key = UUID(str(request_key))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError("Indica una clave UUID de inicio válida.", code="invalid_start_request_key") from None
    with transaction.atomic():
        assignment_gate()
        student_start_lock(student.pk, activity_id)
        activity_read_lock(activity_id)
        activity = get_object_or_404(
            visible_activities(student), pk=activity_id,
        )
        snapshot = published_snapshot(activity, using=activity._state.db)
        reservation = StudentRunStartRequest.objects.select_related("run").filter(pk=request_key).first()
        if reservation is not None:
            previous = reservation.run
            if previous.student_id != student.pk or previous.activity_id != activity.pk:
                raise ValidationError("La clave de inicio no corresponde a esta solicitud.", code="start_request_conflict")
            if previous.expires_at <= timezone.now():
                raise ValidationError("La ejecución ha caducado.", code="run_expired")
            if any(getattr(previous, field) != value for field, value in snapshot.items()):
                raise ValidationError("La revisión publicada no coincide con la ejecución.", code="run_content_changed")
            return previous, False
        now = timezone.now()
        # Libera el índice parcial sin renovar ni mostrar resultados vencidos.
        StudentActivityRun.objects.filter(
            student=student, activity=activity, status=StudentActivityRun.Status.IN_PROGRESS,
            expires_at__lte=now,
        ).update(status=StudentActivityRun.Status.ABANDONED)
        opened = StudentActivityRun.objects.unexpired().filter(
            student=student, activity=activity, content_revision=snapshot["content_revision"],
            status=StudentActivityRun.Status.IN_PROGRESS,
        ).first()
        if opened is not None:
            if any(getattr(opened, field) != value for field, value in snapshot.items()):
                raise ValidationError("La revisión publicada no coincide con la ejecución.", code="run_content_changed")
            try:
                with transaction.atomic():
                    assignment_gate()
                    StudentRunStartRequest.objects.create(id=request_key, run=opened)
            except (IntegrityError, ValidationError):
                raise ValidationError("La clave de inicio no corresponde a esta solicitud.", code="start_request_conflict") from None
            return opened, False
        try:
            with transaction.atomic():
                assignment_gate()
                run = StudentActivityRun.objects.create(
                    student=student, activity=activity, start_request_key=request_key,
                )
        except IntegrityError:
            # Una clave global usada simultáneamente para otra actividad no se reasigna.
            raise ValidationError("No se pudo reservar ese inicio. Comprueba la solicitud.", code="start_request_conflict") from None
        except ValidationError:
            if StudentRunStartRequest.objects.filter(pk=request_key).exists():
                raise ValidationError("La clave de inicio no corresponde a esta solicitud.", code="start_request_conflict") from None
            raise
        return run, True


def _replayed_event(previous, *, run, unit_key, kind, hint_index):
    if (previous.run_id != run.pk or previous.unit_key != unit_key or previous.kind != kind
            or type(previous.hint_index) is not type(hint_index) or previous.hint_index != hint_index):
        raise ValidationError("El UUID del evento ya corresponde a otra operación.", code="event_request_conflict")
    return previous, False


def record_interaction_event(*, request, run_id, event_id, unit_key, kind,
                             evaluated_correctness=None, hint_index=None):
    """Persistencia interna, posterior a la evaluación del servidor.

    evaluated_correctness es el resultado del evaluador, nunca un campo del cuerpo
    del navegador. La evaluación y la futura API no se implementan en este paso.
    """
    student = _student_from_request(request)
    try:
        event_id = UUID(str(event_id))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError("Indica un UUID de evento válido.", code="invalid_event_id") from None
    with transaction.atomic():
        assignment_gate()
        run = get_object_or_404(
            StudentActivityRun.objects.unexpired().select_for_update(), pk=run_id, student=student,
        )
        if run.expires_at <= timezone.now() or not visible_activities(student).filter(pk=run.activity_id).exists():
            raise Http404
        snapshot = run._current_snapshot(run._state.db)
        if any(getattr(run, field) != value for field, value in snapshot.items()):
            raise ValidationError("La revisión publicada no coincide con la ejecución.", code="run_content_changed")
        previous = StudentInteractionEvent.objects.filter(pk=event_id).first()
        if previous is not None:
            return _replayed_event(previous, run=run, unit_key=unit_key, kind=kind, hint_index=hint_index)
        try:
            with transaction.atomic():
                assignment_gate()
                event = StudentInteractionEvent.objects.create(
                    id=event_id, run=run, unit_key=unit_key, kind=kind,
                    is_correct=evaluated_correctness, hint_index=hint_index,
                )
        except (IntegrityError, ValidationError):
            # Una carrera entre ejecuciones distintas puede haber reservado el UUID.
            previous = StudentInteractionEvent.objects.filter(pk=event_id).first()
            if previous is None:
                raise
            return _replayed_event(previous, run=run, unit_key=unit_key, kind=kind, hint_index=hint_index)
        return event, True


def authorized_run(*, request, run_id, activity_id=None, lock=False):
    student = _student_from_request(request)
    query = StudentActivityRun.objects.unexpired()
    if lock:
        assignment_gate()
        query = query.select_for_update()
    filters = {"pk": run_id, "student": student}
    if activity_id is not None:
        filters["activity_id"] = activity_id
    run = get_object_or_404(query, **filters)
    if not visible_activities(student).filter(pk=run.activity_id).exists():
        raise Http404
    snapshot = run._current_snapshot(run._state.db)
    if any(getattr(run, field) != value for field, value in snapshot.items()):
        raise ValidationError("La revisión publicada cambió.", code="run_content_changed")
    return run


def submit_answer(*, request, activity_id, run_id, event_id, item_id, selection, element_id=None):
    from adaptations.services.evaluation import evaluate_answer
    from adaptations.models import ActivityAdaptation
    with transaction.atomic():
        assignment_gate()
        run = authorized_run(request=request, run_id=run_id, activity_id=activity_id, lock=True)
        adaptation = ActivityAdaptation.objects.get(activity_id=run.activity_id, status="published")
        result = evaluate_answer(adaptation.content, item_id=item_id, selection=selection, element_id=element_id)
        event, created = record_interaction_event(request=request, run_id=run.pk, event_id=event_id,
            unit_key=result["unit_key"], kind="answer", evaluated_correctness=result["is_correct"])
        # Un reenvío conserva el resultado original, aunque cambie la selección transitoria.
        item = next(item for item in adaptation.content["items"] if item["id"] == item_id)
        return {"event_id": str(event.pk), "created": created, "sequence": event.sequence,
            "unit_key": event.unit_key, "is_correct": event.is_correct,
            "feedback": item["feedback_correct"] if event.is_correct else item["feedback_incorrect"],
            "hint_state": run_hint_state(run, adaptation.content)}


def get_hint_state(*, request, activity_id, run_id):
    from adaptations.models import ActivityAdaptation
    with transaction.atomic():
        assignment_gate()
        run = authorized_run(request=request, run_id=run_id, activity_id=activity_id, lock=True)
        adaptation = ActivityAdaptation.objects.get(activity_id=run.activity_id, status="published")
        return run_hint_state(run, adaptation.content)


def request_hint(*, request, activity_id, run_id, event_id, unit_key, hint_index):
    from adaptations.models import ActivityAdaptation
    with transaction.atomic():
        assignment_gate()
        run = authorized_run(request=request, run_id=run_id, activity_id=activity_id, lock=True)
        unit = next((unit for unit in run.unit_manifest if unit["unit_key"] == unit_key), None)
        if unit is None or type(hint_index) is not int or not 0 <= hint_index < unit["hint_count"]:
            raise ValidationError("La pista no está habilitada para esta unidad.")
        previous = StudentInteractionEvent.objects.filter(pk=event_id).first()
        if previous is not None:
            _replayed_event(previous, run=run, unit_key=unit_key, kind="hint", hint_index=hint_index)
        else:
            if run.status != StudentActivityRun.Status.IN_PROGRESS:
                raise ValidationError("La ejecución ya está cerrada.", code="run_closed")
            state = next(state for state in hint_states(run) if state["unit_key"] == unit_key)
            if not state["unlocked"]:
                raise ValidationError("La pista estará disponible después de tres intentos fallidos en este ejercicio.",
                                      code="hint_locked")
            if hint_index != state["next_hint_index"]:
                raise ValidationError("Las pistas disponibles han cambiado. Actualiza la ayuda.",
                                      code="hint_progress_conflict")
        event, created = record_interaction_event(request=request, run_id=run.pk, event_id=event_id,
            unit_key=unit_key, kind="hint", hint_index=hint_index)
        adaptation = ActivityAdaptation.objects.get(activity_id=run.activity_id, status="published")
        item = next(item for item in adaptation.content["items"] if item["id"] == unit["item_id"])
        return {"event_id": str(event.pk), "created": created, "hint": item["hints"][event.hint_index],
            "has_more": event.hint_index + 1 < unit["hint_count"],
            "hint_state": run_hint_state(run, adaptation.content)}


def finish_run(*, request, activity_id, run_id):
    from adaptations.models import GeminiRequest
    from .models import LearningAnalysis, analysis_staff_member
    with transaction.atomic():
        assignment_gate()
        run = authorized_run(request=request, run_id=run_id, activity_id=activity_id, lock=True)
        if run.status == "completed":
            return run, False
        if run.status != "in_progress":
            raise ValidationError("La ejecución ya está cerrada.", code="run_closed")
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        # No se envía información a un destinatario que haya perdido sus facultades.
        if analysis_staff_member(run.activity.owner):
            try:
                with transaction.atomic():
                    assignment_gate()
                    analysis = LearningAnalysis.objects.create(trigger_run=run)
                    GeminiRequest.objects.create(requested_by=analysis.owner, purpose="analysis", analysis=analysis, analysis_revision=analysis.revision)
            except ValidationError:
                current_owner = get_user_model().objects.get(pk=run.activity.owner_id)
                if analysis_staff_member(current_owner):
                    raise  # Un fallo de integridad sí revierte el cierre y la solicitud juntos.
        return run, True
