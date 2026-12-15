from django.urls import reverse
from django.utils.crypto import salted_hmac

EDUCATIONAL_ROLES = ("estudiante", "docente")
ROLE_NAMES = (*EDUCATIONAL_ROLES, "administrador")


def page_session_scope(user):
    """Huella opaca de identidad y permisos para reconocer páginas antiguas."""
    identity = f"{user.pk}:{int(user.is_superuser)}:{','.join(get_roles(user))}"
    return salted_hmac("aamr.page-session", identity).hexdigest()


def can_manage_accounts(user, roles=None):
    if not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return "administrador" in (get_roles(user) if roles is None else roles)


def can_invite(user, roles=None):
    if not user.is_authenticated or not user.is_active:
        return False
    roles = get_roles(user) if roles is None else roles
    return can_manage_accounts(user, roles) or get_educational_roles(roles) == {"docente"}


def can_contact_support(user, roles=None):
    if not user.is_authenticated or not user.is_active:
        return False
    roles = get_roles(user) if roles is None else roles
    educational = get_educational_roles(roles)
    if len(educational) > 1 or not (educational or can_manage_accounts(user, roles)):
        return False
    from allauth.account.models import EmailAddress
    return EmailAddress.objects.filter(user=user, email__iexact=user.email, primary=True, verified=True).exists()


def get_educational_roles(roles):
    return set(EDUCATIONAL_ROLES).intersection(roles)


def get_roles(user):
    return list(
        user.groups.filter(name__in=ROLE_NAMES).order_by("name").values_list("name", flat=True)
    )


def get_landing_url(user):
    if user.is_superuser:
        return reverse("admin:index")
    if get_roles(user):
        return reverse("accounts:authorized")
    return reverse("accounts:pending")
