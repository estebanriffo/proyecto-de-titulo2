from django.urls import path

from . import views, preview, api, visual_views, wizard

app_name = "adaptations"

urlpatterns = [
    path("sources/<uuid:source_id>/prepare/",wizard.prepare,name="prepare"),
    path("visuals/<uuid:asset_id>/",visual_views.candidate,name="visual_candidate"),
    path("drafts/<uuid:adaptation_id>/visuals/<str:key>/",visual_views.attached,name="visual_attached"),
    path("", views.adaptation_list, name="list"),
    path("new/", views.source_upload, name="new"),
    path("generate/", api.generate, name="generate"),
    path("<uuid:adaptation_id>/", api.state, name="state"),
    path("<uuid:adaptation_id>/publish/", views.publication, name="publish"),
    path("<uuid:adaptation_id>/cover/", views.draft_cover, name="draft_cover"),
    path("drafts/<uuid:adaptation_id>/edit/", views.draft_editor, name="editor"),
    path("sources/<uuid:pk>/", views.source_review, name="source"),
    path("preview/files/<str:token>/<path:filename>", preview.asset, name="preview_asset"),
    path("preview/<str:kind>/", preview.preview, name="example_preview"),
    path("preview/<str:kind>/answer/", preview.answer, name="example_answer"),
    path("preview/<str:kind>/hint/", preview.hint, name="example_hint"),
    path("sources/<uuid:source_id>/preview/", preview.preview, name="source_preview"),
    path("sources/<uuid:source_id>/answer/", preview.answer, name="source_answer"),
    path("sources/<uuid:source_id>/hint/", preview.hint, name="source_hint"),
    path("drafts/<uuid:adaptation_id>/preview/", preview.preview, name="draft_preview"),
    path("drafts/<uuid:adaptation_id>/answer/", preview.answer, name="draft_answer"),
    path("drafts/<uuid:adaptation_id>/hint/", preview.hint, name="draft_hint"),
    path("sources/<uuid:pk>/original/", views.source_original, name="source_original"),
    path("sources/<uuid:pk>/pdf/<uuid:representation_id>/", views.source_pdf, name="source_pdf"),
]
