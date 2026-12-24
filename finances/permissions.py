"""Quem pode chamar ``/api/v1/finances/`` (RF24.1 e 24.3)."""

from django.http import Http404
from rest_framework.exceptions import APIException
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from base.api import OnboardingCompleted, SectionEnabled
from finances import services
from sections import registry


class NotConfigured(APIException):
    """Sem as credenciais do Pluggy Passport."""

    status_code = 503
    default_code = "finances_not_configured"
    default_detail = (
        "As Finanças não estão configuradas: faltam as credenciais do Pluggy Passport no servidor."
    )


class IsFinancesOwner(BasePermission):
    """Para os demais, a rota não existe: 404 antes de qualquer outra checagem."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Recusa como se não houvesse nada ali."""
        if not registry.is_section_owner(request.user):
            raise Http404
        return True


class FinancesConfigured(BasePermission):
    """Sem credenciais, 503 em toda rota e o provedor não é chamado."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Confere a configuração do servidor."""
        if not services.is_configured():
            raise NotConfigured
        return True


#: Nesta ordem: 401, 404, 403 de onboarding, 403 de seção e 503.
PERMISSIONS = (
    IsAuthenticated,
    IsFinancesOwner,
    OnboardingCompleted,
    SectionEnabled,
    FinancesConfigured,
)
