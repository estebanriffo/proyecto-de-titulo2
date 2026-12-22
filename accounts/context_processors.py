from django.conf import settings
from allauth.account.models import EmailAddress
from django.utils.crypto import salted_hmac
from django.urls import reverse

from .access import can_contact_support, can_invite, can_manage_accounts, get_educational_roles, get_roles, page_session_scope
from .tutorials import tutorial_for_view
from courses.access import can_manage_courses


def email_delivery(request):
    return {
        "email_to_console": settings.DEBUG
        and settings.EMAIL_BACKEND == "django.core.mail.backends.console.EmailBackend",
    }


def personalization(request):
    identity = f"{request.user.pk}:{request.session.session_key or 'visitor'}"
    return {
        "personalization_scope": salted_hmac("aamr.personalization", identity).hexdigest()[:24],
        "form_user_scope": salted_hmac("aamr.form-user", str(request.user.pk)).hexdigest()
        if request.user.is_authenticated else "",
        "page_session_scope": page_session_scope(request.user) if request.user.is_authenticated
        and request.user.is_active and EmailAddress.objects.filter(
            user=request.user, primary=True, verified=True).exists() else "",
    }


def role_navigation(request):
    if not request.user.is_authenticated or not request.user.is_active:
        return {}
    roles = get_roles(request.user)
    educational_roles = get_educational_roles(roles)
    educational_role = next(iter(educational_roles)) if len(educational_roles) == 1 else None
    home_functions = {
        "estudiante": [
            {
                "title": "Actividades",
                "description": "Encuentra tus actividades y practica paso a paso.",
                "action": "Ver actividades",
                "url": reverse("activities:list"),
            },
            {
                "title": "Mi progreso",
                "description": "Mira tus prácticas y lo que ya resolviste. Puedes continuar a tu ritmo.",
                "action": "Ver mi progreso",
                "url": reverse("accounts:progress"),
            },
        ],
        "docente": [
            {"title": "Mis cursos", "description": "Organiza alumnos registrados y comparte actividades con cada grupo.",
             "action": "Gestionar mis cursos", "url": reverse("courses:list")},
            {
                "title": "Adaptar actividades",
                "description": "Prepara material y revisa propuestas antes de publicarlas.",
                "action": "Adaptar actividades",
                "url": reverse("adaptations:list"),
            },
            {
                "title": "Gestionar actividades",
                "description": "Prepara y organiza las actividades para tus estudiantes.",
                "action": "Gestionar actividades",
                "url": reverse("activities:manage"),
            },
            {
                "title": "Revisar resultados",
                "description": "Consulta resultados e informes de las actividades compatibles de tus estudiantes.",
                "action": "Revisar resultados",
                "url": reverse("learning:results"),
            },
        ],
    }

    namespace = getattr(request.resolver_match, "namespace", "")
    section_url = {
        "adaptations": reverse("adaptations:list"),
        "learning": reverse("learning:results"),
        "courses": reverse("courses:list"),
        "activities": reverse("activities:list" if educational_role == "estudiante" else "activities:manage"),
    }.get(namespace, "")

    verified = educational_role and EmailAddress.objects.filter(user=request.user, primary=True, verified=True).exists()
    tutorial = tutorial_for_view(getattr(request.resolver_match, "view_name", ""), educational_role) if verified else None
    support_allowed = can_contact_support(request.user, roles)
    if support_allowed and getattr(request.resolver_match, "view_name", "") == "accounts:support":
        tutorial = tutorial_for_view("accounts:support", educational_role or "administrador")
    courses_allowed = can_manage_courses(request.user)
    if courses_allowed and namespace == "courses":
        tutorial = tutorial_for_view("courses:detail", educational_role or "administrador")
    return {
        "tutorial": tutorial,
        "show_tutorial_intro": bool(tutorial and educational_role and request.method == "GET" and not request.user.tutorial_intro_seen),
        "can_contact_support": support_allowed,
        "can_manage_courses": courses_allowed,
        "current_function_url": section_url,
        "roles": roles,
        "educational_role": educational_role,
        "home_functions": home_functions.get(educational_role, []),
        "has_role_conflict": len(educational_roles) > 1,
        "can_manage_accounts": can_manage_accounts(request.user, roles),
        "can_invite": can_invite(request.user, roles),
    }
