from allauth.account.decorators import verified_email_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from activities.models import Activity
from .access import can_manage_courses, can_own_course, eligible_students, visible_courses
from .forms import ActionForm, CourseForm, SearchForm
from .services import archive_course, change_assignment, change_membership, create_course, edit_course


def _actor(request):
    actor = get_user_model().objects.get(pk=request.user.pk)
    if not can_manage_courses(actor):
        raise PermissionDenied
    return actor


def _course(request, course_id):
    return get_object_or_404(visible_courses(_actor(request)).select_related("owner"), pk=course_id)


def _detail(request, course, *, form=None, candidate=None, status=200):
    query = course.memberships.filter(is_active=True).select_related("student").order_by("student__email")
    assignments = course.activity_assignments.filter(is_active=True).select_related("activity").order_by("activity__title")
    available = Activity.objects.filter(owner_id=course.owner_id, is_active=True).exclude(pk__in=assignments.values("activity_id"))
    return render(request, "courses/detail.html", {"course": course, "form": form,
        "owner_enabled": can_own_course(course.owner),
        "search_form": SearchForm(auto_id="search_%s"), "candidate": candidate,
        "memberships": Paginator(query, 25).get_page(request.GET.get("members")),
        "assignments": Paginator(assignments, 25).get_page(request.GET.get("assignments")),
        "affected_activities": assignments, "available_activities": available.order_by("title")}, status=status)


@never_cache
@require_safe
@verified_email_required
def course_list(request):
    actor = _actor(request)
    archived = request.GET.get("state") == "archived"
    query = visible_courses(actor).filter(is_active=not archived).select_related("owner").annotate(
        student_count=Count("memberships", filter=Q(memberships__is_active=True), distinct=True),
        activity_count=Count("activity_assignments", filter=Q(activity_assignments__is_active=True), distinct=True)).order_by("name", "id")
    return render(request, "courses/list.html", {"page": Paginator(query, 25).get_page(request.GET.get("page")),
        "archived": archived, "can_create": can_own_course(actor)})


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@verified_email_required
def create(request):
    actor = _actor(request)
    if not can_own_course(actor):
        raise PermissionDenied
    form = CourseForm(request.POST if request.method == "POST" else None)
    status = 200
    if request.method == "POST":
        status = 400
        if form.is_valid():
            try:
                course = create_course(user=actor, name=form.cleaned_data["name"], description=form.cleaned_data["description"])
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, "Curso creado. Ya puedes incorporar alumnos.")
                return redirect("courses:detail", course_id=course.pk)
    return render(request, "courses/edit.html", {"form": form}, status=status)


@never_cache
@require_safe
@verified_email_required
def detail(request, course_id):
    return _detail(request, _course(request, course_id))


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@verified_email_required
def edit(request, course_id):
    course = _course(request, course_id)
    if not course.is_active:
        raise PermissionDenied
    form = CourseForm(request.POST if request.method == "POST" else None,
        initial={"name": course.name, "description": course.description, "revision": course.revision})
    status = 200
    if request.method == "POST":
        status = 400
        if form.is_valid():
            try:
                edit_course(user=request.user, course_id=course.pk, revision=form.cleaned_data["revision"],
                    name=form.cleaned_data["name"], description=form.cleaned_data["description"])
            except ValidationError as error:
                form.add_error(None, error)
                status = 409 if error.code == "revision_conflict" else 400
            else:
                messages.success(request, "Cambios del curso guardados.")
                return redirect("courses:detail", course_id=course.pk)
    return render(request, "courses/edit.html", {"form": form, "course": course}, status=status)


@never_cache
@require_POST
@verified_email_required
@sensitive_post_parameters("email")
def student_search(request, course_id):
    course = _course(request, course_id)
    form = SearchForm(request.POST, auto_id="search_%s")
    candidate, status = None, 400
    if form.is_valid() and course.is_active:
        candidate = eligible_students().filter(email__iexact=form.cleaned_data["email"].strip()).first()
        if candidate is None:
            form.add_error("email", "No hay un alumno habilitado con ese correo.")
        else:
            status = 200
    return _detail(request, course, form=form, candidate=candidate, status=status)


@never_cache
@require_POST
@verified_email_required
def action(request, course_id, operation):
    course = _course(request, course_id)
    form = ActionForm(request.POST, action=operation, auto_id="action_%s")
    status = 400
    if form.is_valid():
        args = {"user": request.user, "course_id": course.pk, "revision": form.cleaned_data["revision"]}
        try:
            if operation == "archive":
                archive_course(**args)
            elif operation in {"add_student", "remove_student"}:
                change_membership(**args, student_id=form.cleaned_data["student_id"], active=operation == "add_student")
            else:
                change_assignment(**args, activity_id=form.cleaned_data["activity_id"], active=operation == "assign_activity")
        except ValidationError as error:
            form.add_error(None, error)
            status = 409 if error.code == "revision_conflict" else 400
        else:
            messages.success(request, "Cambio confirmado. Los accesos del curso se actualizaron.")
            return redirect("courses:detail", course_id=course.pk)
    return _detail(request, course, form=form, status=status)
