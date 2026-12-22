"""CA-RNF.9: toda rota da API sem AllowAny explícito responde 401 sem sessão."""

import re
from collections.abc import Iterator
from typing import Any

from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, path
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from base.views import api_not_found


def walk(patterns: list[Any], prefix: str = "") -> Iterator[tuple[str, Any]]:
    """Percorre o URLconf e devolve ``(caminho, view)`` de cada rota."""
    for pattern in patterns:
        route = prefix + str(pattern.pattern).lstrip("^")
        if isinstance(pattern, URLResolver):
            yield from walk(pattern.url_patterns, route)
        elif isinstance(pattern, URLPattern):
            yield route, pattern.callback


def concrete_url(route: str) -> str:
    """Troca os parâmetros da rota por um valor qualquer."""
    url = re.sub(r"<[^>]+>|\(\?P<[^>]+>[^)]*\)", "1", route)
    return "/" + url.replace("$", "").replace("\\Z", "").replace("\\.", ".")


def unprotected_routes(patterns: list[Any]) -> list[str]:
    """Rotas sob ``api/`` que não negam acesso anônimo como deveriam."""
    problems = []
    client = APIClient()
    for route, view in walk(patterns):
        if not route.startswith("api/") or view is api_not_found:
            continue
        view_class = getattr(view, "cls", getattr(view, "view_class", None))
        if view_class is None or not issubclass(view_class, APIView):
            problems.append(f"{route}: não é uma view do DRF")
            continue
        initkwargs = getattr(view, "initkwargs", {})
        permissions = initkwargs.get("permission_classes", view_class.permission_classes)
        if AllowAny in permissions:
            continue
        url = concrete_url(route)
        allowed = [m for m in view_class.http_method_names if hasattr(view_class, m)]
        method = getattr(view, "actions", None) or dict.fromkeys(allowed)
        first = next(name for name in method if name not in {"options", "head"})
        status = client.generic(first.upper(), url).status_code
        if status != 401:
            problems.append(f"{route}: {status}")
    return problems


class OpenView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Any) -> Response:
        return Response({})


class DefaultView(APIView):
    def get(self, request: Any) -> Response:
        return Response({})


class NoPermissionView(APIView):
    permission_classes: list[Any] = []

    def get(self, request: Any) -> Response:
        return Response({})


urlpatterns: list[Any] = [
    path("api/open/", OpenView.as_view()),
    path("api/default/<int:pk>/", DefaultView.as_view()),
    path("api/leak/", NoPermissionView.as_view()),
]


class ProtectedRoutesTests(TestCase):
    def test_every_project_api_route_requires_a_session(self) -> None:
        self.assertEqual(unprotected_routes(get_resolver().url_patterns), [])

    @override_settings(ROOT_URLCONF=__name__)
    def test_scanner_reports_a_route_that_leaks(self) -> None:
        self.assertEqual(unprotected_routes(urlpatterns), ["api/leak/: 200"])
