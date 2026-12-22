from django.urls import path

from . import views
from support import views as support_views
from learning import views as learning_views

app_name = "accounts"

urlpatterns = [
    path("tutorial/intro/", views.tutorial_intro, name="tutorial_intro"),
    path("session/status/", views.form_session_status, name="form_session_status"),
    path("", views.entry, name="entry"),
    path("home/", views.authorized, name="authorized"),
    path("progress/", learning_views.student_progress, name="progress"),
    path("support/", support_views.contact, name="support"),
    path("support/status/<uuid:request_key>/", support_views.status, name="support_status"),
    path("pending/", views.pending, name="pending"),
    path("password/reset/", views.PasswordResetView.as_view(), name="password_reset"),
    path("invitations/", views.invitations, name="invitations"),
    path("invitations/accept/<str:token>/", views.invitation_accept, name="invitation_accept"),
]
