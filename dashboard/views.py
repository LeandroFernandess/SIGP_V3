"""Endpoint do Início (RF06)."""

from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from base.api import OnboardingCompleted
from dashboard import services
from dashboard.serializers import DashboardSerializer


class DashboardView(APIView):
    """Os cartões das seções ativas do usuário. Só leitura."""

    permission_classes = [IsAuthenticated, OnboardingCompleted]

    @extend_schema(operation_id="dashboard_retrieve", responses=DashboardSerializer)
    def get(self, request: Request) -> Response:
        """Um cartão por seção ativa que tem resumo."""
        cards = services.cards_for(cast(User, request.user))
        return Response(DashboardSerializer({"cards": cards}).data)
