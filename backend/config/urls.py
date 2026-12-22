from django.contrib import admin
from django.urls import include, path, re_path

from apps.accounts.limits import limit_admin_sign_in
from apps.core.api import not_found

urlpatterns = [
    path("admin/login/", limit_admin_sign_in(admin.site.login)),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/site/", include("apps.core.urls")),
    path("api/geoportal/", include("apps.geoportal.urls")),
    path("api/boundaries/", include("apps.boundaries.urls")),
    path("api/projects/", include("apps.projects.urls")),
    path("api/toolbox/", include("apps.toolbox.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("api/analysis/", include("apps.analysis.urls")),
    re_path(r"^api/", not_found),  # unknown API paths answer in JSON, not HTML
]
