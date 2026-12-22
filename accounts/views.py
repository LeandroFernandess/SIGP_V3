"""Endpoints de ``/api/v1/auth/`` (PRD §15.1).

Negam por padrão. Os que atendem sem sessão declaram ``AllowAny`` e, como o DRF
só exige CSRF de quem já tem sessão, também ``csrf_protect``.
"""

from typing import Any, cast

from django.conf import settings
from django.contrib.auth import login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import services
from accounts.models import User
from accounts.serializers import (
    DetailSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetSerializer,
    ReauthSerializer,
    SessionSerializer,
    SignupSerializer,
)

RESET_REQUESTED_DETAIL = (
    "Se existir uma conta com esse código ou e-mail e ela tiver senha, "
    "enviamos um link para redefini-la."
)


def _session_data(user: object) -> Any:
    current = user if isinstance(user, User) else None
    outdated = (
        current is not None and current.privacy_policy_version != settings.PRIVACY_POLICY_VERSION
    )
    payload = {
        "user": current,
        "consent_required": outdated,
        "build_version": settings.BUILD_VERSION,
    }
    return SessionSerializer(payload).data


def _valid(serializer_class: type[Any], request: Request) -> dict[str, Any]:
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return cast("dict[str, Any]", serializer.validated_data)


@method_decorator([never_cache, ensure_csrf_cookie], name="dispatch")
class SessionView(APIView):
    """Quem está logado. Sem sessão responde 200 com ``user`` nulo, e não 401."""

    permission_classes = [AllowAny]

    @extend_schema(responses=SessionSerializer)
    def get(self, request: Request) -> Response:
        """Estado da sessão; define o cookie ``csrftoken``."""
        return Response(_session_data(request.user))


@method_decorator(csrf_protect, name="dispatch")
class SignupView(APIView):
    """Cadastro local; abre a sessão (RF01.2)."""

    permission_classes = [AllowAny]

    @extend_schema(request=SignupSerializer, responses={201: SessionSerializer})
    def post(self, request: Request) -> Response:
        """Cria a conta e entra."""
        data = _valid(SignupSerializer, request)
        user = services.register_account(
            full_name=data["full_name"], email=data["email"], password=data["password"]
        )
        login(request._request, user)
        return Response(_session_data(user), status=201)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    """Login por código SIGP e senha."""

    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses=SessionSerializer)
    def post(self, request: Request) -> Response:
        """Abre a sessão."""
        data = _valid(LoginSerializer, request)
        user = services.log_in(request._request, **data)
        return Response(_session_data(user))


class LogoutView(APIView):
    """Encerra a sessão em todas as guias (RF01.8)."""

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request) -> Response:
        """Apaga a sessão."""
        logout(request._request)
        return Response(status=204)


class ReauthView(APIView):
    """Confirma a senha antes de uma ação sensível (RF01.10)."""

    @extend_schema(request=ReauthSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        """Grava ``reauth_at`` na sessão."""
        data = _valid(ReauthSerializer, request)
        services.reauthenticate(request._request, password=data["password"])
        return Response(status=204)


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetView(APIView):
    """Pede o link de redefinição. A resposta não revela se a conta existe."""

    permission_classes = [AllowAny]

    @extend_schema(request=PasswordResetSerializer, responses=DetailSerializer)
    def post(self, request: Request) -> Response:
        """Envia o e-mail, se for o caso."""
        data = _valid(PasswordResetSerializer, request)
        services.request_password_reset(request._request, identifier=data["identifier"])
        return Response({"detail": RESET_REQUESTED_DETAIL})


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetConfirmView(APIView):
    """Grava a senha nova a partir do link do e-mail."""

    permission_classes = [AllowAny]

    @extend_schema(request=PasswordResetConfirmSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        """Redefine a senha; não abre sessão."""
        services.reset_password(**_valid(PasswordResetConfirmSerializer, request))
        return Response(status=204)
