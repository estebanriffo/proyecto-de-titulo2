from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("tutorial/intro/", views.tutorial_intro, name="tutorial_intro"),
    path("session/status/", views.form_session_status, name="form_session_status"),
    path("", views.entry, name="entry"),
    path("home/", views.authorized, name="authorized"),
    path("progress/", views.tutorial_section, {"section": "progress"}, name="progress"),
    path("assistant/", views.tutorial_section, {"section": "assistant"}, name="assistant"),
    path("support/", views.tutorial_section, {"section": "support"}, name="support"),
    path("pending/", views.pending, name="pending"),
    path("password/reset/", views.PasswordResetView.as_view(), name="password_reset"),
    path("invitations/", views.invitations, name="invitations"),
    path("invitations/accept/<str:token>/", views.invitation_accept, name="invitation_accept"),
]
