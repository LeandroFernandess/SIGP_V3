"""Endpoints de ``/api/v1/sections/`` (RF03)."""

from typing import cast

from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from base.api import OnboardingCompleted
from sections import services
from sections.serializers import (
    SectionImpactSerializer,
    SectionListSerializer,
    SectionsUpdateSerializer,
)


def _catalog(user: User) -> Response:
    return Response(
        SectionListSerializer(
            {
                "onboarding_completed": user.onboarding_completed_at is not None,
                "sections": services.catalog_for(user),
            }
        ).data
    )


class SectionsView(APIView):
    """Catálogo e escolha. Não exige onboarding: é por aqui que ele se conclui."""

    @extend_schema(operation_id="sections_retrieve", responses=SectionListSerializer)
    def get(self, request: Request) -> Response:
        """Catálogo com o que está ativo."""
        return _catalog(cast(User, request.user))

    @extend_schema(
        operation_id="sections_update",
        request=SectionsUpdateSerializer,
        responses=SectionListSerializer,
    )
    def put(self, request: Request) -> Response:
        """Grava as seções ativas; o primeiro envio conclui o onboarding."""
        serializer = SectionsUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = cast(User, request.user)
        services.set_enabled_sections(
            user,
            serializer.validated_data["enabled"],
            serializer.validated_data.get("confirm_delete"),
        )
        return _catalog(user)


class SectionImpactView(APIView):
    """O que há numa seção, para o aviso antes de desativar."""

    permission_classes = [IsAuthenticated, OnboardingCompleted]

    @extend_schema(responses=SectionImpactSerializer)
    def get(self, request: Request, key: str) -> Response:
        """Contagens do próprio usuário. Chave fora do catálogo dele responde 404."""
        user = cast(User, request.user)
        if not services.is_available_to(user, key):
            raise Http404
        impact = services.impact_of(user, key)
        return Response(SectionImpactSerializer(impact).data)
