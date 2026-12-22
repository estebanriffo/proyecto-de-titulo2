"""Permisos efectivos: destinatario individual o pertenencia vigente a curso.

La puerta PostgreSQL usa bloqueos compartidos para operaciones estudiantiles y
exclusivos para cambios de curso. Siempre se toma antes de bloquear ejecuciones.
No se mantiene durante llamadas a proveedores externos.
"""
from django.db import connections
from django.db.models import Exists, F, OuterRef


def assignment_gate(*, write=False, using="default"):
    connection = connections[using]
    if not connection.in_atomic_block:
        raise RuntimeError("El bloqueo de asignación requiere una transacción.")
    function = "pg_advisory_xact_lock" if write else "pg_advisory_xact_lock_shared"
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT {function}(%s)", [0x41414D52000C])


def activity_read_lock(activity_id, *, using="default"):
    """Fija la publicación sin excluir a otros lectores estudiantiles.

    FOR SHARE impide UPDATE/DELETE mientras se crea una ejecución, pero admite
    otros lectores y las comprobaciones de claves foráneas de sus inserciones.
    Debe tomarse después de assignment_gate y antes del bloqueo de ejecución.
    """
    from activities.models import Activity
    activity_id = Activity._meta.pk.to_python(activity_id)
    connection = connections[using]
    if not connection.in_atomic_block:
        raise RuntimeError("El bloqueo de publicación requiere una transacción.")
    table = connection.ops.quote_name(Activity._meta.db_table)
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {table} WHERE id = %s FOR SHARE", [activity_id])


def student_start_lock(student_id, activity_id, *, using="default"):
    """Serializa inicios del mismo estudiante/actividad, no de toda la clase."""
    from activities.models import Activity
    activity_id = Activity._meta.pk.to_python(activity_id)
    connection = connections[using]
    if not connection.in_atomic_block:
        raise RuntimeError("El bloqueo de inicio requiere una transacción.")
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", [
            f"aprendo.learning.start:{student_id}:{activity_id}",
        ])


def access_condition(activity_ref, student_ref):
    from activities.models import Activity
    from courses.models import CourseActivityAssignment
    direct = Activity.students.through.objects.filter(activity_id=activity_ref, user_id=student_ref)
    courses = CourseActivityAssignment.objects.filter(activity_id=activity_ref, is_active=True,
        course__is_active=True, course__owner_id=F("activity__owner_id"),
        course__memberships__student_id=student_ref, course__memberships__is_active=True,
        course__owner__is_active=True, course__owner__groups__name="docente",
        course__owner__emailaddress__primary=True, course__owner__emailaddress__verified=True,
        course__owner__emailaddress__email__iexact=F("course__owner__email"),
    ).exclude(course__owner__groups__name="estudiante")
    return Exists(direct) | Exists(courses)


def assigned_to(activities, student_id):
    return activities.filter(access_condition(OuterRef("pk"), student_id))
