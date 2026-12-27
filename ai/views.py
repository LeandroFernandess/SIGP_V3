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
from ai.serializers import AIPreferencesSerializer, AIStatusSerializer, ConsentsSerializer
from base.api import OnboardingCompleted
from sections.registry import is_section_owner


def _status(user: User) -> Any:
    owner = is_section_owner(user)
    body = {
        "ai_enabled": settings.AI_ENABLED,
        "health_ai_enabled": settings.AI_ENABLED and settings.HEALTH_AI_ENABLED,
        "ai_consented": user.ai_consented_at is not None,
        "health_ai_consented": services.has_health_ai_consent(user),
        "reasoning_effort": None if owner else services.reasoning_effort(user),
        "reasoning_efforts": []
        if owner
        else [{"value": value, "label": label} for value, label in User.AIReasoningEffort.choices],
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


class AIPreferencesView(APIView):
    """A potência de raciocínio escolhida pela pessoa (D-44)."""

    permission_classes = [IsAuthenticated, OnboardingCompleted]

    @extend_schema(
        operation_id="ai_preferences_update",
        request=AIPreferencesSerializer,
        responses=AIStatusSerializer,
    )
    def put(self, request: Request) -> Response:
        """Grava a potência e devolve o estado; média é o padrão, alta é opcional."""
        user = cast(User, request.user)
        body = AIPreferencesSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        user.ai_reasoning_effort = body.validated_data["reasoning_effort"]
        user.save(update_fields=["ai_reasoning_effort", "updated_at"])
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
