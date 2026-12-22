from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.db.models import Count, F, Q

from accounts.access import can_manage_accounts, get_educational_roles, get_roles
from .models import Course


def verified(user):
    return user.is_authenticated and user.is_active and EmailAddress.objects.filter(
        user=user, primary=True, verified=True, email__iexact=user.email).exists()


def can_manage_courses(user):
    roles = get_roles(user) if user.is_authenticated else []
    return bool(verified(user) and len(get_educational_roles(roles)) <= 1
        and (can_manage_accounts(user, roles) or get_educational_roles(roles) == {"docente"}))


def can_own_course(user):
    return bool(verified(user) and get_educational_roles(get_roles(user)) == {"docente"})


def visible_courses(user):
    query = Course.objects.all()
    if not can_manage_courses(user):
        return query.none()
    return query if can_manage_accounts(user) else query.filter(owner=user)


def eligible_students():
    return get_user_model().objects.filter(is_active=True, is_superuser=False, groups__name="estudiante",
        emailaddress__primary=True, emailaddress__verified=True, emailaddress__email__iexact=F("email")).exclude(
        groups__name__in=["docente", "administrador"]).distinct()


def assignable_courses(owner_id):
    return Course.objects.filter(owner_id=owner_id, is_active=True).annotate(eligible_count=Count("memberships",
        filter=Q(memberships__is_active=True, memberships__student_id__in=eligible_students().values("pk")), distinct=True))
