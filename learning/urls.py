from django.urls import path

from . import views

app_name = "learning"

urlpatterns = [
    path("", views.results, name="results"),
    path("students/<int:student_id>/", views.student_history, name="student_history"),
    path("analyses/<uuid:analysis_id>/", views.analysis_status, name="analysis_status"),
    path("analyses/<uuid:analysis_id>/review/", views.review_analysis, name="review_analysis"),
    path("analyses/<uuid:analysis_id>/retry/", views.retry_analysis, name="retry_analysis"),
]
