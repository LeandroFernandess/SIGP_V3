"""ViewSet e permissões base das apps de domínio (PRD §11.1)."""

from typing import Any, cast

from rest_framework import viewsets
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from base.managers import OwnedQuerySet


def section_is_enabled(user: Any, section_key: str) -> bool:
    """Diz se o usuário ativou a seção (RF03.7). Sem login, nenhuma está ativa."""
    # Aqui dentro: ``sections`` depende de ``base``.
    from sections.services import is_section_enabled

    return bool(user.is_authenticated) and is_section_enabled(user, section_key)


class OnboardingCompleted(BasePermission):
    """Exige o onboarding concluído."""

    message = "Conclua a escolha das seções para continuar."
    code = "onboarding_required"

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Confere a data de conclusão do onboarding."""
        return getattr(request.user, "onboarding_completed_at", None) is not None


class SectionEnabled(BasePermission):
    """Exige a seção da view ativa. Nega se a view não declarar ``section_key``."""

    message = "Esta seção não está ativa na sua conta."
    code = "section_inactive"

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Confere a preferência do usuário para ``view.section_key``."""
        section_key = getattr(view, "section_key", "")
        return bool(section_key) and section_is_enabled(request.user, section_key)


class OwnedViewSet(viewsets.ModelViewSet[Any]):
    """CRUD isolado por dono. Objeto de outro usuário responde 404."""

    permission_classes = [IsAuthenticated, OnboardingCompleted, SectionEnabled]
    section_key: str = ""

    def get_queryset(self) -> OwnedQuerySet[Any]:
        """Queryset da view filtrado pelo usuário da sessão."""
        queryset = cast("OwnedQuerySet[Any]", super().get_queryset())
        return queryset.for_user(self.request.user)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão, nunca do cliente."""
        serializer.save(owner=self.request.user)
