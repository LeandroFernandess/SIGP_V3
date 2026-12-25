"""Endpoint de ``/api/v1/income/salary/`` (RF09)."""

from typing import Any, cast

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from base.api import OnboardingCompleted, SectionEnabled
from income import services
from income.models import MonthlySalary
from income.serializers import SalarySerializer, SalaryUpdateSerializer


def _payload(salary: MonthlySalary | None) -> dict[str, Any]:
    """O corpo da resposta; sem salário, os dois campos vêm nulos."""
    if salary is None:
        return {"amount": None, "updated_at": None}
    return {"amount": salary.amount, "updated_at": salary.updated_at}


class SalaryView(APIView):
    """O salário mensal do usuário. Sem valor cadastrado, ``amount`` é nulo."""

    permission_classes = [IsAuthenticated, OnboardingCompleted, SectionEnabled]
    section_key = services.SECTION_KEY

    @extend_schema(responses=SalarySerializer)
    def get(self, request: Request) -> Response:
        """O valor atual e quando foi alterado (RF09)."""
        salary = services.get_salary(cast(User, request.user))
        return Response(SalarySerializer(_payload(salary)).data)

    @extend_schema(request=SalaryUpdateSerializer, responses=SalarySerializer)
    def put(self, request: Request) -> Response:
        """Grava o salário; salvar de novo substitui o valor anterior."""
        serializer = SalaryUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        salary = services.save_salary(cast(User, request.user), serializer.validated_data)
        return Response(SalarySerializer(_payload(salary)).data)
