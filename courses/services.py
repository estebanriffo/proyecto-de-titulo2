from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from activities.assignments import assignment_gate
from activities.models import Activity
from .access import can_manage_courses, can_own_course, eligible_students, visible_courses
from .models import Course, CourseActivityAssignment, CourseMembership


def current_actor(user):
    user = get_user_model().objects.get(pk=user.pk)
    if not can_manage_courses(user):
        raise PermissionDenied
    return user


def _text(name, description):
    name, description = name.strip(), description.strip()
    if not 1 <= len(name) <= 100 or len(description) > 300 or any(c in name + description for c in "<>"):
        raise ValidationError("Usa un nombre de hasta 100 caracteres y una descripción de hasta 300, sin etiquetas HTML.")
    return name, description


def _locked(user, course_id, revision):
    actor = current_actor(user)
    course = get_object_or_404(visible_courses(actor).select_for_update(), pk=course_id)
    if type(revision) is not int or revision != course.revision:
        raise ValidationError("El curso cambió en otra pestaña. Abre su versión actual antes de confirmar.", code="revision_conflict")
    if not course.is_active:
        raise ValidationError("El curso está archivado.", code="archived")
    return course


def _bump(course):
    course.revision += 1
    course.save(update_fields=["name", "description", "is_active", "revision", "updated_at"])
    return course


def create_course(*, user, name, description=""):
    actor = current_actor(user)
    if not can_own_course(actor):
        raise PermissionDenied
    name, description = _text(name, description)
    try:
        with transaction.atomic():
            return Course.objects.create(owner=actor, name=name, description=description)
    except IntegrityError:
        raise ValidationError("Ya tienes un curso activo con ese nombre.", code="duplicate_name") from None


def edit_course(*, user, course_id, revision, name, description=""):
    name, description = _text(name, description)
    try:
        with transaction.atomic():
            assignment_gate(write=True)
            course = _locked(user, course_id, revision)
            if (course.name, course.description) != (name, description):
                course.name, course.description = name, description
                _bump(course)
            return course
    except IntegrityError:
        raise ValidationError("Ya existe un curso activo con ese nombre.", code="duplicate_name") from None


def archive_course(*, user, course_id, revision):
    with transaction.atomic():
        assignment_gate(write=True)
        course = _locked(user, course_id, revision)
        course.is_active = False
        return _bump(course)


def change_membership(*, user, course_id, revision, student_id, active):
    with transaction.atomic():
        assignment_gate(write=True)
        course = _locked(user, course_id, revision)
        if active and not can_own_course(course.owner):
            raise ValidationError("El responsable debe ser un docente activo y verificado.")
        if active and not eligible_students().filter(pk=student_id).exists():
            raise ValidationError("No hay un alumno habilitado con ese correo.", code="ineligible_student")
        if not active and not CourseMembership.objects.filter(course=course, student_id=student_id).exists():
            raise ValidationError("El alumno no pertenece al curso.")
        membership, created = CourseMembership.objects.get_or_create(course=course, student_id=student_id, defaults={"is_active": active})
        if created or membership.is_active != active:
            membership.is_active = active
            membership.save(update_fields=["is_active", "updated_at"])
            _bump(course)
        return course


def change_assignment(*, user, course_id, revision, activity_id, active):
    with transaction.atomic():
        assignment_gate(write=True)
        course = _locked(user, course_id, revision)
        if active and not can_own_course(course.owner):
            raise ValidationError("El responsable debe ser un docente activo y verificado.")
        activity = get_object_or_404(Activity.objects.select_for_update(), pk=activity_id, owner_id=course.owner_id)
        if active and not activity.is_active:
            raise ValidationError("Solo puedes asignar actividades publicadas.")
        link, created = CourseActivityAssignment.objects.get_or_create(course=course, activity=activity, defaults={"is_active": active})
        if created or link.is_active != active:
            link.is_active = active
            link.save(update_fields=["is_active", "updated_at"])
            _bump(course)
        return course


def publication_courses(*, owner_id, course_ids, revisions=None):
    """El llamador mantiene puerta exclusiva y transacción de publicación."""
    from uuid import UUID
    try:
        keys = [UUID(str(value)) for value in course_ids]
    except (ValueError, TypeError, AttributeError):
        raise ValidationError("Selecciona cursos válidos.") from None
    courses = list(Course.objects.select_for_update().filter(pk__in=keys, owner_id=owner_id, is_active=True).order_by("pk"))
    if len(courses) != len(keys) or len(set(keys)) != len(keys) or any(not can_own_course(c.owner) for c in courses):
        raise ValidationError("Selecciona cursos activos del responsable de la actividad.")
    if revisions is not None and any(revisions.get(str(c.pk)) != c.revision for c in courses):
        raise ValidationError("Cambió un curso o su padrón. Actualiza la preparación y revisa los destinatarios antes de publicar.", code="course_revision_conflict")
    return courses


def install_course_assignments(activity, courses):
    for course in courses:
        link, created = CourseActivityAssignment.objects.get_or_create(course=course, activity=activity)
        if created or not link.is_active:
            link.is_active = True
            link.save(update_fields=["is_active", "updated_at"])
            _bump(course)
