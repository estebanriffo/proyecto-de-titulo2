from allauth.account.models import EmailAddress

from accounts.access import can_manage_accounts, get_roles
from activities.access import is_student


def recording_students(*, using="default"):
    """Elegibilidad vigente en una consulta; no guarda permisos en memoria."""
    from django.contrib.auth import get_user_model
    from django.db.models import F
    user_model = get_user_model()
    return user_model.objects.using(using).filter(is_active=True, is_superuser=False,
        groups__name="estudiante", emailaddress__primary=True, emailaddress__verified=True,
        emailaddress__email__iexact=F("email"),
    ).exclude(groups__name__in=["docente", "administrador"]).distinct()


def can_record_results(user, *, roles=None):
    # Una lectura por decisión; no se guarda en usuario, sesión ni petición.
    if not user.is_authenticated or not user.is_active:
        return False
    roles = get_roles(user) if roles is None else roles
    return (
        is_student(user, roles) and not can_manage_accounts(user, roles)
        and EmailAddress.objects.filter(user=user, primary=True, verified=True, email__iexact=user.email).exists()
    )


def own_visible_runs(user):
    """Progreso propio y vigente, conservando los permisos actuales de actividad."""
    from django.contrib.auth import get_user_model
    from activities.access import visible_activities
    from .models import StudentActivityRun
    query = StudentActivityRun.objects.unexpired()
    if not user.is_authenticated:
        return query.none()
    current = get_user_model().objects.filter(pk=user.pk).first()
    if current is None or not can_record_results(current):
        return query.none()
    return query.filter(student_id=current.pk, activity__in=visible_activities(current))


def visible_runs(user):
    """Historial vigente con asignación actual, incluso sin un informe generado."""
    from django.contrib.auth import get_user_model
    from django.db.models import OuterRef
    from activities.assignments import access_condition
    from activities.access import visible_activities
    from .models import StudentActivityRun, analysis_staff_member

    runs = StudentActivityRun.objects.unexpired()
    if not user.is_authenticated:
        return runs.none()
    current = get_user_model().objects.filter(pk=user.pk).first()
    if current is None or not analysis_staff_member(current):
        return runs.none()
    return runs.filter(
        activity__in=visible_activities(current), activity__is_active=True,
        student__is_active=True,
        student__is_superuser=False, student__groups__name="estudiante",
        student__emailaddress__primary=True, student__emailaddress__verified=True,
    ).filter(access_condition(OuterRef("activity_id"), OuterRef("student_id"))).exclude(student__groups__name__in=["docente", "administrador"]).distinct()


def visible_analyses(user):
    from django.contrib.auth import get_user_model
    from django.db.models import Exists, F, OuterRef
    from activities.assignments import access_condition
    from django.utils import timezone
    from activities.access import visible_activities
    from .models import LearningAnalysis, LearningAnalysisEvidence, StudentActivityRun, analysis_staff_member

    analyses = LearningAnalysis.objects.unexpired().exclude(status=LearningAnalysis.Status.INVALIDATED)
    if not user.is_authenticated:
        return analyses.none()
    user = get_user_model().objects.filter(pk=user.pk).first()
    if user is None or not analysis_staff_member(user):
        return analyses.none()
    if not can_manage_accounts(user):
        analyses = analyses.filter(owner=user)
    analyses = analyses.filter(student__is_active=True, student__is_superuser=False,
        student__groups__name="estudiante", student__emailaddress__primary=True, student__emailaddress__verified=True
    ).exclude(student__groups__name__in=["docente", "administrador"])
    allowed_runs = StudentActivityRun.objects.unexpired().filter(
        status=StudentActivityRun.Status.COMPLETED, activity__in=visible_activities(user), activity__is_active=True,
    ).filter(access_condition(OuterRef("activity_id"), OuterRef("student_id")))
    unauthorised = LearningAnalysisEvidence.objects.filter(analysis_id=OuterRef("pk")).exclude(
        run__in=allowed_runs, run__student_id=OuterRef("student_id"),
        run__completed_at__lte=OuterRef("cutoff_at"), run__expires_at__gt=timezone.now(),
    )
    return analyses.filter(evidence_links__run_id=F("trigger_run_id")).annotate(
        _unauthorised_evidence=Exists(unauthorised),
    ).filter(_unauthorised_evidence=False)
