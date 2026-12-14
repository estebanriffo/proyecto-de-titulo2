from django.urls import path

from . import views
from learning import api as learning_api
from adaptations import visual_views

app_name = "activities"

urlpatterns = [
    path("<uuid:pk>/visuals/<str:key>/",visual_views.published,name="visual"),
    path("", views.activity_list, name="list"),
    path("manage/", views.manage, name="manage"),
    path("upload/", views.upload, name="upload"),
    path("<uuid:pk>/", views.play, name="play"),
    path("<uuid:pk>/content/", learning_api.content, name="content"),
    path("<uuid:pk>/runs/", learning_api.runs, name="runs"),
    path("<uuid:pk>/attempt/", learning_api.attempt, name="attempt"),
    path("<uuid:pk>/hint/", learning_api.hint, name="hint"),
    path("<uuid:pk>/runs/<uuid:run_id>/finish/", learning_api.finish, name="finish"),
    path("<uuid:pk>/runs/<uuid:run_id>/hints/", learning_api.hint_state, name="hint_state"),
    path("<uuid:pk>/cover/", views.cover, name="cover"),
    path("files/<str:token>/<path:filename>", views.asset, name="asset"),
]
