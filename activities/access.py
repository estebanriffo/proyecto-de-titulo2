from accounts.access import can_invite, can_manage_accounts, get_educational_roles, get_roles

from .models import Activity


def is_student(user, roles=None):
    return (
        user.is_authenticated
        and user.is_active
        and get_educational_roles(get_roles(user) if roles is None else roles) == {"estudiante"}
    )


def can_publish(user, roles=None):
    return can_invite(user, roles)


def visible_activities(user):
    activities = Activity.objects.all()
    roles = get_roles(user) if user.is_authenticated and user.is_active else []
    if can_manage_accounts(user, roles):
        return activities
    if can_publish(user, roles):
        return activities.filter(owner=user)
    if is_student(user, roles):
        from learning.access import can_record_results
        from .assignments import assigned_to
        if not can_record_results(user, roles=roles):
            return activities.none()
        return assigned_to(activities.filter(is_active=True), user.pk)
    return activities.none()


def with_recording_support(activities):
    from django.db.models import Exists, OuterRef
    from adaptations.models import ActivityAdaptation
    return activities.annotate(records_results=Exists(ActivityAdaptation.objects.filter(
        activity_id=OuterRef("pk"), status="published",
    ).exclude(template_version="")))
