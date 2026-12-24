"""Endpoints de ``/api/v1/auth/`` (PRD §15.1) e do perfil, ``/api/v1/me/`` (RF05.1).

Negam por padrão. Os que atendem sem sessão declaram ``AllowAny`` e, como o DRF
só exige CSRF de quem já tem sessão, também ``csrf_protect``.
"""

from typing import Any, cast

from django.conf import settings
from django.contrib.auth import login, logout
from django.http import FileResponse, HttpRequest
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import services
from accounts.models import User
from accounts.serializers import (
    AvatarUploadSerializer,
    ConsentSerializer,
    DetailSerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetSerializer,
    PasswordSetSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
    ReauthSerializer,
    SessionSerializer,
    SignupSerializer,
)
from base.files import protected_file_response

RESET_REQUESTED_DETAIL = (
    "Se existir uma conta com esse código ou e-mail e ela tiver senha, "
    "enviamos um link para redefini-la."
)


def _session_data(request: HttpRequest, user: object) -> Any:
    current = user if isinstance(user, User) else None
    payload: dict[str, object] = {
        "user": current,
        "consent_required": False,
        "has_password": False,
        "reauth_recent": False,
        "show_code": False,
        "build_version": settings.BUILD_VERSION,
    }
    if current is not None:
        payload |= {
            "consent_required": current.privacy_policy_version != settings.PRIVACY_POLICY_VERSION,
            "has_password": current.has_usable_password(),
            "reauth_recent": services.has_recent_reauth(request),
            "show_code": services.is_new_account(request, current),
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
        return Response(_session_data(request._request, request.user))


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
        login(request._request, user, backend="accounts.backends.CodeBackend")
        return Response(_session_data(request._request, user), status=201)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    """Login por código SIGP e senha."""

    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses=SessionSerializer)
    def post(self, request: Request) -> Response:
        """Abre a sessão."""
        data = _valid(LoginSerializer, request)
        user = services.log_in(request._request, **data)
        return Response(_session_data(request._request, user))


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


class ConsentView(APIView):
    """Aceite da política por quem já está logado (RF17.1)."""

    @extend_schema(request=ConsentSerializer, responses=SessionSerializer)
    def post(self, request: Request) -> Response:
        """Grava a versão e a data e devolve a sessão atualizada."""
        _valid(ConsentSerializer, request)
        user = cast(User, request.user)
        services.accept_privacy(user)
        return Response(_session_data(request._request, user))


class CodeSeenView(APIView):
    """A pessoa viu o código da conta recém-criada pelo Google."""

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request) -> Response:
        """Não mostrar o código de novo."""
        services.clear_new_account(request._request)
        return Response(status=204)


class PasswordSetView(APIView):
    """Primeira senha de uma conta do Google (RF01.5a)."""

    @extend_schema(request=PasswordSetSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        """Exige confirmação recente de identidade."""
        data = _valid(PasswordSetSerializer, request)
        services.set_password(request._request, **data)
        return Response(status=204)


class PasswordChangeView(APIView):
    """Troca de senha de uma conta que já tem uma (RF05.4, CA-05.1, CA-05.3)."""

    @extend_schema(request=PasswordChangeSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        """Exige a senha atual; a nova precisa ser diferente; a sessão continua."""
        data = _valid(PasswordChangeSerializer, request)
        services.change_password(request._request, **data)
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


class MeView(APIView):
    """Perfil de quem está logado (RF05.1)."""

    @extend_schema(responses=ProfileSerializer)
    def get(self, request: Request) -> Response:
        """Código (somente leitura), nome, e-mail, tema e foto."""
        return Response(ProfileSerializer(cast(User, request.user)).data)

    @extend_schema(request=ProfileUpdateSerializer, responses=ProfileSerializer)
    def patch(self, request: Request) -> Response:
        """Altera nome, e-mail e tema; o código enviado é ignorado (CA-05.2)."""
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = services.update_profile(request._request, **serializer.validated_data)
        return Response(ProfileSerializer(user).data)


class MeAvatarView(APIView):
    """Foto de perfil de quem está logado (RF04.2, PRD §15.4).

    Só existe a própria: não há rota por usuário nem por arquivo.
    """

    parser_classes = [MultiPartParser]

    @extend_schema(responses={(200, "image/webp"): OpenApiTypes.BINARY})
    def get(self, request: Request) -> FileResponse:
        """Entrega a foto regravada, só para o dono; sem foto, 404."""
        return protected_file_response(cast(User, request.user).avatar, inline=True)

    @extend_schema(
        request={"multipart/form-data": AvatarUploadSerializer}, responses=ProfileSerializer
    )
    def post(self, request: Request) -> Response:
        """Envia ou troca a foto."""
        data = _valid(AvatarUploadSerializer, request)
        user = services.set_avatar(cast(User, request.user), data["avatar"])
        return Response(ProfileSerializer(user).data)

    # Explícito: para DELETE, o gerador presumiria 204 sem corpo.
    @extend_schema(request=None, responses={200: ProfileSerializer})
    def delete(self, request: Request) -> Response:
        """Remove a foto; sem foto, responde igual."""
        user = services.remove_avatar(cast(User, request.user))
        return Response(ProfileSerializer(user).data)
