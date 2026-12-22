from django.urls import path
from . import views

app_name = "courses"
urlpatterns = [
    path("", views.course_list, name="list"),
    path("new/", views.create, name="create"),
    path("<uuid:course_id>/", views.detail, name="detail"),
    path("<uuid:course_id>/edit/", views.edit, name="edit"),
    path("<uuid:course_id>/students/search/", views.student_search, name="student_search"),
]
for operation, suffix in (("archive", "archive"), ("add_student", "students/add"), ("remove_student", "students/remove"),
        ("assign_activity", "activities/assign"), ("unassign_activity", "activities/remove")):
    urlpatterns.append(path(f"<uuid:course_id>/{suffix}/", views.action, {"operation": operation}, name=operation))
