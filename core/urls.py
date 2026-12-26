"""Rotas do SIGP (PRD §9.5)."""

import re

from django.conf import settings
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path, re_path
from drf_spectacular.views import SpectacularAPIView

from accounts import google_simulator
from accounts.providers import google_callback
from accounts.views import MeAvatarView, MeView
from base.views import api_not_found, health, spa_shell

# Prefixos que a SPA nunca captura.
_RESERVED = ["api", "_allauth", "accounts", "static", "media", "media-protegida", "health"]
_RESERVED.append(settings.ADMIN_URL.rstrip("/"))
_SPA_ROUTE = rf"^(?!(?:{'|'.join(map(re.escape, _RESERVED))})(?:/|$)).*$"

urlpatterns: list[URLPattern | URLResolver] = [
    path("health/", health, name="health"),
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/me/", MeView.as_view(), name="me"),
    path("api/v1/me/avatar/", MeAvatarView.as_view(), name="me-avatar"),
    path("api/v1/sections/", include("sections.urls")),
    path("api/v1/dashboard/", include("dashboard.urls")),
    path("api/v1/todos/", include("todos.urls")),
    path("api/v1/shopping/", include("shopping.urls")),
    path("api/v1/income/", include("income.urls")),
    path("api/v1/bookmarks/", include("bookmarks.urls")),
    path("api/v1/wishlist/", include("wishlist.urls")),
    path("api/v1/reminders/", include("reminders.urls")),
    path("api/v1/documents/", include("documents.urls")),
    path("api/v1/finances/", include("finances.urls")),
    path("api/v1/health/", include("health.urls")),
    path("api/v1/ai/", include("ai.urls")),
    path("_allauth/", include("allauth.headless.urls")),
    # Antes de allauth.urls: o callback do SIGP substitui o do provedor.
    path("accounts/google/login/callback/", google_callback, name="google_callback"),
    path(
        "accounts/google/simulado/autorizar/",
        google_simulator.authorize,
        name="google-simulado-autorizar",
    ),
    path("accounts/", include("allauth.urls")),
]
if settings.SERVE_API_SCHEMA:
    urlpatterns.append(path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"))
urlpatterns += [
    re_path(r"^api/", api_not_found),
    re_path(_SPA_ROUTE, spa_shell, name="spa-shell"),
]

handler500 = "base.views.server_error"
