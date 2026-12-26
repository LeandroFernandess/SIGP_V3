"""Endpoints de ``/api/v1/ai/``: estado e consentimentos (PRD §15.10.5)."""

from typing import Any, cast

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from ai import services
from ai.serializers import AIStatusSerializer, ConsentsSerializer
from base.api import OnboardingCompleted


def _status(user: User) -> Any:
    body = {
        "ai_enabled": settings.AI_ENABLED,
        "health_ai_enabled": settings.AI_ENABLED and settings.HEALTH_AI_ENABLED,
        "ai_consented": user.ai_consented_at is not None,
        "health_ai_consented": services.has_health_ai_consent(user),
    }
    return AIStatusSerializer(body).data


class AIStatusView(APIView):
    """O que a tela precisa saber antes de oferecer a IA."""

    permission_classes = [IsAuthenticated, OnboardingCompleted]

    @extend_schema(operation_id="ai_status_retrieve", responses=AIStatusSerializer)
    def get(self, request: Request) -> Response:
        """Recursos ligados e consentimentos.

        Sem o aceite da IA, aproveita para apagar um perfil que tenha ficado para trás.
        """
        user = cast(User, request.user)
        services.retry_profile_deletion(user)
        return Response(_status(user))


class AIConsentsView(APIView):
    """Aceitar e revogar; a revogação vale na hora."""

    permission_classes = [IsAuthenticated, OnboardingCompleted]

    @extend_schema(
        operation_id="ai_consents_update",
        request=ConsentsSerializer,
        responses=AIStatusSerializer,
    )
    def put(self, request: Request) -> Response:
        """Grava as escolhas e devolve o estado."""
        user = cast(User, request.user)
        body = ConsentsSerializer(data=request.data, context={"user": user})
        body.is_valid(raise_exception=True)
        data = body.validated_data
        services.update_consents(user, data.get("ai"), data.get("health_ai"))
        return Response(_status(user))
