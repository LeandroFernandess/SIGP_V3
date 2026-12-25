"""Endpoints de ``/api/v1/finances/`` (RF24.12). Os ``GET`` só leem o espelho."""

from typing import Any, cast

from django.db.models import F, Prefetch, QuerySet
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework.exceptions import APIException
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from finances import services, sync
from finances.exceptions import SyncInProgress
from finances.models import FinanceBill, FinanceInvestment, FinanceLoan, FinanceTransaction
from finances.permissions import PERMISSIONS
from finances.providers.errors import ProviderError, ProviderRateLimited, ProviderTimeout
from finances.serializers import (
    AccountSerializer,
    BillDetailSerializer,
    BillFilterSerializer,
    BillSerializer,
    InstallmentGroupSerializer,
    InvestmentSerializer,
    LoanSerializer,
    SummarySerializer,
    SyncStateSerializer,
    TransactionFilterSerializer,
    TransactionSerializer,
)

#: Falha do provedor vira erro de quem está atrás do SIGP.
PROVIDER_STATUS = {ProviderRateLimited.code: 503, ProviderTimeout.code: 504}
ERROR_SCHEMA = {"$ref": "#/components/schemas/ApiError"}


class SyncRateLimited(APIException):
    """Dentro da carência do botão."""

    status_code = 429
    default_code = "sync_rate_limited"

    def __init__(self, seconds: int) -> None:
        """``wait`` vira o cabeçalho ``Retry-After``."""
        self.wait = seconds
        super().__init__(f"Aguarde {services.human_wait(seconds)} para atualizar de novo.")


class SyncBusy(APIException):
    """Outra sincronização em andamento."""

    status_code = 409
    default_code = "sync_in_progress"
    default_detail = "Já há uma atualização em andamento. Aguarde um instante."


class ProviderFailed(APIException):
    """O provedor falhou; o estado já foi gravado e nada foi apagado."""

    def __init__(self, error: ProviderError) -> None:
        """Leva o código e a mensagem segura do adaptador."""
        self.status_code = PROVIDER_STATUS.get(error.code, 502)
        super().__init__(error.message, error.code)


def _user(request: Request) -> User:
    return cast(User, request.user)


class FinancesView(APIView):
    """Base das rotas sem lista."""

    permission_classes = PERMISSIONS
    section_key = services.SECTION_KEY


class SummaryView(FinancesView):
    """Visão geral."""

    @extend_schema(operation_id="finances_summary_retrieve", responses=SummarySerializer)
    def get(self, request: Request) -> Response:
        """Saldos, cartões, vencimentos e a última sincronização."""
        return Response(SummarySerializer(services.summary(_user(request))).data)


class AccountsView(FinancesView):
    """Contas e cartões, todos de uma vez: são poucos, de uma conexão só."""

    @extend_schema(operation_id="finances_accounts_list", responses=AccountSerializer(many=True))
    def get(self, request: Request) -> Response:
        """Lista completa, sem paginação."""
        return Response(AccountSerializer(services.accounts_for(_user(request)), many=True).data)


class FinancesListView(ListAPIView[Any]):
    """Base das listas paginadas."""

    permission_classes = PERMISSIONS
    section_key = services.SECTION_KEY


@extend_schema_view(
    get=extend_schema(
        operation_id="finances_transactions_list", parameters=[TransactionFilterSerializer]
    )
)
class TransactionsView(FinancesListView):
    """Extrato, do mais novo para o mais antigo."""

    serializer_class = TransactionSerializer

    def get_queryset(self) -> QuerySet[FinanceTransaction]:
        """Só os lançamentos do dono, com os filtros pedidos."""
        if getattr(self, "swagger_fake_view", False):
            return FinanceTransaction.objects.none()
        filters = TransactionFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        data = filters.validated_data
        queryset = (
            FinanceTransaction.objects.for_user(self.request.user)
            .select_related("account")
            .order_by("-date", "-id")
        )
        return services.filter_transactions(
            queryset,
            account=data.get("account"),
            start=data.get("from"),
            end=data.get("to"),
            search=data.get("search", ""),
            status=data.get("status", ""),
            card_last4=data.get("card_last4", ""),
        )


@extend_schema_view(
    get=extend_schema(operation_id="finances_bills_list", parameters=[BillFilterSerializer])
)
class BillsView(FinancesListView):
    """Faturas fechadas, pelo vencimento mais recente."""

    serializer_class = BillSerializer

    def get_queryset(self) -> QuerySet[FinanceBill]:
        """Só as faturas do dono, opcionalmente de um cartão."""
        if getattr(self, "swagger_fake_view", False):
            return FinanceBill.objects.none()
        filters = BillFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        queryset = services.bills_for(_user(self.request))
        if account := filters.validated_data.get("account"):
            queryset = queryset.filter(account_id=account)
        return queryset


@extend_schema_view(get=extend_schema(operation_id="finances_bills_retrieve"))
class BillDetailView(RetrieveAPIView[FinanceBill]):
    """Uma fatura e os lançamentos dela. O total não é recalculado."""

    permission_classes = PERMISSIONS
    section_key = services.SECTION_KEY
    serializer_class = BillDetailSerializer

    def get_queryset(self) -> QuerySet[FinanceBill]:
        """Fatura de outra pessoa não existe (404)."""
        if getattr(self, "swagger_fake_view", False):
            return FinanceBill.objects.none()
        rows = (
            FinanceTransaction.objects.for_user(self.request.user)
            .select_related("account")
            .order_by("-date", "-id")
        )
        return services.bills_for(_user(self.request)).prefetch_related(
            Prefetch("transactions", queryset=rows)
        )


@extend_schema_view(get=extend_schema(operation_id="finances_installments_list"))
class InstallmentsView(FinancesListView):
    """Compras parceladas, agrupadas por semelhança."""

    serializer_class = InstallmentGroupSerializer

    def get_queryset(self) -> list[services.InstallmentGroup]:  # type: ignore[override]
        """Os grupos do dono; a paginação vale sobre a lista."""
        if getattr(self, "swagger_fake_view", False):
            return []
        return services.installment_groups(_user(self.request), timezone.localdate())


@extend_schema_view(get=extend_schema(operation_id="finances_investments_list"))
class InvestmentsView(FinancesListView):
    """Posições: ativas primeiro, do maior valor líquido para o menor."""

    serializer_class = InvestmentSerializer

    def get_queryset(self) -> QuerySet[FinanceInvestment]:
        """Só as posições do dono."""
        if getattr(self, "swagger_fake_view", False):
            return FinanceInvestment.objects.none()
        return FinanceInvestment.objects.for_user(self.request.user).order_by(
            "-is_active", "-balance", "name", "id"
        )


@extend_schema_view(get=extend_schema(operation_id="finances_loans_list"))
class LoansView(FinancesListView):
    """Contratos de crédito, do mais recente para o mais antigo."""

    serializer_class = LoanSerializer

    def get_queryset(self) -> QuerySet[FinanceLoan]:
        """Só os contratos do dono."""
        if getattr(self, "swagger_fake_view", False):
            return FinanceLoan.objects.none()
        return FinanceLoan.objects.for_user(self.request.user).order_by(
            F("contract_date").desc(nulls_last=True), "-id"
        )


class SyncView(FinancesView):
    """Estado da sincronização e o botão Atualizar."""

    @extend_schema(operation_id="finances_sync_retrieve", responses=SyncStateSerializer)
    def get(self, request: Request) -> Response:
        """Mostra a última tentativa, sem chamar o provedor."""
        return self._state(request)

    @extend_schema(
        operation_id="finances_sync_run",
        request=None,
        responses={
            200: SyncStateSerializer,
            409: OpenApiResponse(ERROR_SCHEMA, "Outra atualização em andamento."),
            429: OpenApiResponse(ERROR_SCHEMA, "Carência de 5 minutos, com ``Retry-After``."),
            502: OpenApiResponse(ERROR_SCHEMA, "Falha do provedor."),
            503: OpenApiResponse(ERROR_SCHEMA, "Sem credenciais ou limite do provedor (423)."),
            504: OpenApiResponse(ERROR_SCHEMA, "Tempo limite do provedor."),
        },
    )
    def post(self, request: Request) -> Response:
        """Busca no provedor e atualiza o espelho."""
        user = _user(request)
        if (remaining := services.claim_sync_slot(user)) is not None:
            raise SyncRateLimited(remaining)
        try:
            sync.sync_finances(user)
        except SyncInProgress:
            services.release_sync_slot(user)
            raise SyncBusy from None
        except ProviderError as error:
            raise ProviderFailed(error) from None
        return self._state(request)

    @staticmethod
    def _state(request: Request) -> Response:
        return Response(SyncStateSerializer(services.sync_view(_user(request))).data)
