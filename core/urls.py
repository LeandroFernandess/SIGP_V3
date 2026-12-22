"""Rotas do SIGP (PRD §9.5)."""

import re

from django.conf import settings
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path, re_path
from drf_spectacular.views import SpectacularAPIView

from base.views import api_not_found, health, spa_shell

# Prefixos que a SPA nunca captura.
_RESERVED = ["api", "_allauth", "accounts", "static", "media", "media-protegida", "health"]
_RESERVED.append(settings.ADMIN_URL.rstrip("/"))
_SPA_ROUTE = rf"^(?!(?:{'|'.join(map(re.escape, _RESERVED))})(?:/|$)).*$"

urlpatterns: list[URLPattern | URLResolver] = [
    path("health/", health, name="health"),
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
]
if settings.SERVE_API_SCHEMA:
    urlpatterns.append(path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"))
urlpatterns += [
    re_path(r"^api/", api_not_found),
    re_path(_SPA_ROUTE, spa_shell, name="spa-shell"),
]

handler500 = "base.views.server_error"
