from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView
from django.views.decorators.cache import never_cache

from accounts.views import entry

urlpatterns = [
    path("ayuda/", never_cache(TemplateView.as_view(template_name="accounts/accessibility_help.html")), name="accessibility_help"),
    path("mapa-del-sitio/", never_cache(TemplateView.as_view(template_name="accounts/site_map.html")), name="site_map"),
    path("", entry, name="home"),
    path(
        "admin/login/",
        RedirectView.as_view(pattern_name="account_login", query_string=True),
    ),
    path("admin/", admin.site.urls),
    path("courses/", include("courses.urls")),
    path("activities/adaptations/", include("adaptations.urls")),
    path("activities/results/", include("learning.urls")),
    path("activities/", include("activities.urls")),
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("allauth.urls")),
]
