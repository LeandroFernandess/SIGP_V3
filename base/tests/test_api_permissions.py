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
from rest_framework.viewsets import ViewSet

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


# Únicas rotas da API que atendem sem sessão (PRD §15.1). Rota pública nova
# precisa entrar aqui de propósito.
PUBLIC_API_ROUTES: frozenset[str] = frozenset(
    {
        "api/v1/auth/session/",
        "api/v1/auth/signup/",
        "api/v1/auth/login/",
        "api/v1/auth/password/reset/",
        "api/v1/auth/password/reset/confirm/",
    }
)


def implemented_methods(view: Any, view_class: type[APIView]) -> list[str]:
    """Métodos HTTP que a rota atende: as actions do ViewSet ou os da view."""
    actions = getattr(view, "actions", None)
    if actions:
        return list(actions)
    return [name for name in view_class.http_method_names if hasattr(view_class, name)]


def unprotected_routes(patterns: list[Any], public: frozenset[str] = frozenset()) -> list[str]:
    """Rotas sob ``api/`` que não negam acesso anônimo como deveriam.

    Toda rota fora de ``public`` precisa responder 401 em **cada** método, e não
    pode declarar ``AllowAny``.
    """
    problems = []
    client = APIClient()
    for route, view in walk(patterns):
        if not route.startswith("api/") or view is api_not_found or route in public:
            continue
        view_class = getattr(view, "cls", getattr(view, "view_class", None))
        if view_class is None or not issubclass(view_class, APIView):
            problems.append(f"{route}: não é uma view do DRF")
            continue
        initkwargs = getattr(view, "initkwargs", {})
        if AllowAny in initkwargs.get("permission_classes", view_class.permission_classes):
            problems.append(f"{route}: AllowAny fora da lista de rotas públicas")
            continue
        url = concrete_url(route)
        for method in implemented_methods(view, view_class):
            status = client.generic(method.upper(), url).status_code
            if status != 401:
                problems.append(f"{route} {method.upper()}: {status}")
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


class SecondMethodLeaksView(APIView):
    """O primeiro método é protegido; o segundo, não."""

    def get_permissions(self) -> Any:
        return [] if self.request.method == "POST" else super().get_permissions()

    def get(self, request: Any) -> Response:
        return Response({})

    def post(self, request: Any) -> Response:
        return Response({})


class LeakingViewSet(ViewSet):
    """A lista é protegida; a criação, não."""

    def get_permissions(self) -> Any:
        return [AllowAny()] if self.action == "create" else super().get_permissions()

    def list(self, request: Any) -> Response:
        return Response({})

    def create(self, request: Any) -> Response:
        return Response({})


urlpatterns: list[Any] = [
    path("api/open/", OpenView.as_view()),
    path("api/default/<int:pk>/", DefaultView.as_view()),
    path("api/leak/", NoPermissionView.as_view()),
    path("api/second/", SecondMethodLeaksView.as_view()),
    path("api/items/", LeakingViewSet.as_view({"get": "list", "post": "create"})),
]


class ProtectedRoutesTests(TestCase):
    def test_every_project_api_route_requires_a_session(self) -> None:
        patterns = get_resolver().url_patterns
        self.assertEqual(unprotected_routes(patterns, PUBLIC_API_ROUTES), [])

    def test_the_public_list_has_no_stale_entry(self) -> None:
        routes = {route for route, _ in walk(get_resolver().url_patterns)}
        self.assertEqual(PUBLIC_API_ROUTES - routes, set())


class PrivateRouteTests(TestCase):
    """CA-01.11: cada rota privada, em cada método, responde 401 sem sessão."""

    def test_each_private_route_answers_401_in_the_error_envelope(self) -> None:
        private = [
            (route, view)
            for route, view in walk(get_resolver().url_patterns)
            if route.startswith("api/")
            and view is not api_not_found
            and route not in PUBLIC_API_ROUTES
        ]
        self.assertLessEqual(
            {
                "api/v1/auth/logout/",
                "api/v1/auth/reauth/",
                "api/v1/auth/consent/",
                "api/v1/auth/password/set/",
                "api/v1/auth/code/seen/",
                "api/v1/auth/password/change/",
                "api/v1/me/",
                "api/v1/me/avatar/",
                "api/v1/sections/",
                "api/v1/sections/<str:key>/impact/",
                "api/v1/dashboard/",
                "api/v1/todos/$",
                "api/v1/todos/(?P<pk>[^/.]+)/complete/$",
                "api/v1/shopping/clear-purchased/$",
                "api/v1/shopping/(?P<pk>[^/.]+)/purchase/$",
                "api/v1/finances/summary/",
                "api/v1/finances/accounts/",
                "api/v1/finances/transactions/",
                "api/v1/finances/bills/",
                "api/v1/finances/bills/<int:pk>/",
                "api/v1/finances/installments/",
                "api/v1/finances/sync/",
            },
            {route for route, _ in private},
        )
        for route, view in private:
            # ``cls``: rotas de ViewSet; ``view_class``: views comuns.
            view_class: Any = getattr(view, "cls", getattr(view, "view_class", None))
            for method in implemented_methods(view, view_class):
                with self.subTest(route=route, method=method):
                    response = APIClient().generic(method.upper(), concrete_url(route))
                    self.assertEqual(response.status_code, 401)
                    # ``data``, porque a view do esquema não responde application/json.
                    self.assertEqual(response.data["code"], "not_authenticated")


@override_settings(ROOT_URLCONF=__name__)
class ScannerTests(TestCase):
    """O próprio scanner precisa acusar os vazamentos."""

    def test_reports_every_leaking_method_and_every_unlisted_public_route(self) -> None:
        self.assertEqual(
            unprotected_routes(urlpatterns),
            [
                "api/open/: AllowAny fora da lista de rotas públicas",
                "api/leak/ GET: 200",
                "api/leak/ OPTIONS: 200",
                "api/second/ POST: 200",
                "api/items/ POST: 200",
            ],
        )

    def test_a_listed_public_route_is_accepted(self) -> None:
        problems = unprotected_routes(urlpatterns, frozenset({"api/open/"}))
        self.assertNotIn("api/open/: AllowAny fora da lista de rotas públicas", problems)
        self.assertEqual(len(problems), 4)
