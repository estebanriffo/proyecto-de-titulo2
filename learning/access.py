from allauth.account.models import EmailAddress

from accounts.access import can_manage_accounts
from activities.access import is_student


def can_record_results(user):
    return (
        is_student(user) and not can_manage_accounts(user)
        and EmailAddress.objects.filter(user=user, primary=True, verified=True).exists()
    )


def visible_runs(user):
    """Historial vigente con asignación actual, incluso sin un informe generado."""
    from django.contrib.auth import get_user_model
    from django.db.models import F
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
        activity__students=F("student_id"), student__is_active=True,
        student__is_superuser=False, student__groups__name="estudiante",
        student__emailaddress__primary=True, student__emailaddress__verified=True,
    ).exclude(student__groups__name__in=["docente", "administrador"]).distinct()


def visible_analyses(user):
    from django.contrib.auth import get_user_model
    from django.db.models import Exists, F, OuterRef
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
        activity__students=F("student_id"),
    )
    unauthorised = LearningAnalysisEvidence.objects.filter(analysis_id=OuterRef("pk")).exclude(
        run__in=allowed_runs, run__student_id=OuterRef("student_id"),
        run__completed_at__lte=OuterRef("cutoff_at"), run__expires_at__gt=timezone.now(),
    )
    return analyses.filter(evidence_links__run_id=F("trigger_run_id")).annotate(
        _unauthorised_evidence=Exists(unauthorised),
    ).filter(_unauthorised_evidence=False)
