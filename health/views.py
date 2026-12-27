"""Endpoints de ``/api/v1/health/`` (RF10)."""

from typing import Any, cast

from django.conf import settings
from django.db.models import QuerySet
from django.http import FileResponse, Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from accounts.models import User
from base.api import OnboardingCompleted, OwnedViewSet, SectionEnabled
from base.files import protected_file_response
from health import ai, services
from health.models import HealthMarker, MedicalExam
from health.serializers import (
    AiReadSerializer,
    CompareExamsParamsSerializer,
    ComparePeriodsParamsSerializer,
    ExamComparisonSerializer,
    ExamCreateSerializer,
    ExamFilterSerializer,
    ExamSerializer,
    ExamWriteSerializer,
    HealthOptionsSerializer,
    MarkerFilterSerializer,
    MarkerHistorySerializer,
    MarkerMergeSerializer,
    MarkerRenameSerializer,
    MarkerSerializer,
    PeriodComparisonSerializer,
    PeriodFilterSerializer,
)


def _user(request: Request) -> User:
    return cast(User, request.user)


def _period(filters: dict[str, Any]) -> services.Period:
    return services.Period(filters.get("from"), filters.get("to"))


class HealthAIEnabled(BasePermission):
    """Com a leitura por IA desligada, a rota não existe (CA-10.15)."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Os dois interruptores do servidor."""
        if not (settings.AI_ENABLED and settings.HEALTH_AI_ENABLED):
            raise Http404
        return True


class SectionFound(SectionEnabled):
    """Como ``SectionEnabled``, mas com a seção inativa a rota responde 404."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Esconde em vez de recusar."""
        if not super().has_permission(request, view):
            raise Http404
        return True


@extend_schema_view(
    list=extend_schema(parameters=[ExamFilterSerializer]),
    create=extend_schema(
        request={"multipart/form-data": ExamCreateSerializer},
        responses={201: ExamSerializer},
    ),
    update=extend_schema(responses=ExamSerializer),
    partial_update=extend_schema(responses=ExamSerializer),
)
class ExamViewSet(OwnedViewSet):
    """Exames do usuário, com os resultados aninhados."""

    queryset = MedicalExam.objects.all()
    serializer_class = ExamSerializer
    section_key = services.SECTION_KEY

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        """Lê com um serializer e grava com outro."""
        if self.action == "create":
            return ExamCreateSerializer
        if self.action in ("update", "partial_update"):
            return ExamWriteSerializer
        return ExamSerializer

    def get_queryset(self) -> Any:
        """Na leitura, já com os resultados: a consulta não cresce com os exames."""
        queryset = super().get_queryset()
        if self.action in ("list", "retrieve"):
            return services.with_results(_user(self.request), queryset)
        return queryset

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Filtros da listagem; o detalhe não é filtrado."""
        if self.action != "list":
            return queryset
        filters = ExamFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return services.filter_exams(
            queryset,
            specialty=filters.validated_data.get("specialty"),
            period=_period(filters.validated_data),
        )

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Grava o laudo, o exame e os resultados de uma vez."""
        body = self.get_serializer(data=request.data)
        body.is_valid(raise_exception=True)
        exam = services.create_exam(_user(request), body.validated_data)
        return Response(self._detail(exam), status=status.HTTP_201_CREATED)

    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """``PUT`` e ``PATCH``: os dados, o laudo e a lista de resultados."""
        partial = bool(kwargs.pop("partial", False))
        instance = cast(MedicalExam, self.get_object())
        body = self.get_serializer(instance, data=request.data, partial=partial)
        body.is_valid(raise_exception=True)
        exam = services.update_exam(_user(request), instance.pk, body.validated_data)
        return Response(self._detail(exam))

    def perform_destroy(self, instance: MedicalExam) -> None:
        """Exclui o exame, os resultados e o laudo."""
        services.delete_exam(_user(self.request), instance.pk)

    @extend_schema(
        request=None,
        responses={
            200: AiReadSerializer,
            403: OpenApiResponse(description="`ai_consent_required`: faltam os consentimentos."),
            404: OpenApiResponse(description="Recurso desligado, ou exame que não é seu."),
            422: OpenApiResponse(description="`ai_report_unreadable`."),
            429: OpenApiResponse(
                description="`ai_daily_limit`, `ai_five_hour_limit` ou `ai_weekly_limit`."
            ),
            502: OpenApiResponse(description="Falha do provedor."),
            503: OpenApiResponse(
                description=(
                    "`ai_model_unavailable`, `ai_not_configured`, `ai_shared_go_disabled` "
                    "ou `ai_profile_unsafe`."
                )
            ),
            504: OpenApiResponse(description="`ai_provider_timeout`."),
        },
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="ai-read",
        url_name="ai-read",
        # A autenticação vem antes: sem sessão é 401, com o recurso ligado ou não.
        permission_classes=[IsAuthenticated, HealthAIEnabled, OnboardingCompleted, SectionFound],
    )
    def ai_read(self, request: Request, pk: str | None = None) -> Response:
        """Lê o laudo com IA e devolve sugestões; nada é gravado (RF10.3)."""
        exam = cast(MedicalExam, self.get_object())
        return Response(AiReadSerializer(ai.read_exam(_user(request), exam)).data)

    def _detail(self, exam: MedicalExam) -> Any:
        """O exame gravado, como o ``GET`` o devolve."""
        user = _user(self.request)
        stored = services.with_results(user, MedicalExam.objects.for_user(user)).get(pk=exam.pk)
        return ExamSerializer(stored).data

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "inline",
                OpenApiTypes.STR,
                enum=["1"],
                description='Com "1", abre no navegador ("Abrir laudo"), com CSP sandbox.',
            )
        ],
        responses={
            (200, "application/octet-stream"): OpenApiResponse(
                OpenApiTypes.BINARY, description="O laudo: anexo, ou inline com sandbox."
            )
        },
    )
    @action(detail=True, methods=["get"])
    def report(self, request: Request, pk: str | None = None) -> FileResponse:
        """Baixa ou abre o laudo, só para o dono (CA-10.1 e §15.4)."""
        exam = cast(MedicalExam, self.get_object())
        inline = request.query_params.get("inline") == "1"
        return protected_file_response(
            exam.report_file, inline=inline, sandbox=inline, filename=exam.original_filename
        )


class MarkerViewSet(OwnedViewSet):
    """Marcadores: autocompletar, renomear, juntar e histórico.

    Eles nascem com os resultados, então não há criação nem exclusão diretas: as
    rotas expõem só o que está em ``urls.py``.
    """

    queryset = HealthMarker.objects.all()
    serializer_class = MarkerSerializer
    section_key = services.SECTION_KEY

    def get_queryset(self) -> Any:
        """Os do usuário, por nome, com a contagem; na lista, filtrados pela busca."""
        search = ""
        if self.action == "list":
            filters = MarkerFilterSerializer(data=self.request.query_params)
            filters.is_valid(raise_exception=True)
            search = filters.validated_data.get("search", "")
        return services.markers(_user(self.request), search)

    @extend_schema(parameters=[MarkerFilterSerializer])
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Os marcadores que a pessoa já usou (CA-10.9), 20 por página."""
        return super().list(request, *args, **kwargs)

    @extend_schema(request=MarkerRenameSerializer, responses=MarkerSerializer)
    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Renomeia o marcador em todo o histórico (RF10.4)."""
        marker = cast(HealthMarker, self.get_object())
        body = MarkerRenameSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        services.rename_marker(_user(request), marker, body.validated_data["name"])
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(request=MarkerMergeSerializer, responses=MarkerSerializer)
    def merge(self, request: Request, pk: int) -> Response:
        """Passa os resultados deste marcador para ``target`` e o apaga."""
        source = cast(HealthMarker, self.get_object())
        body = MarkerMergeSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        user = _user(request)
        target = (
            HealthMarker.objects.for_user(user).filter(pk=body.validated_data["target"]).first()
        )
        if target is None:
            raise serializers.ValidationError({"target": ["Escolha outro marcador seu."]})
        merged = services.merge_markers(user, source, target)
        return Response(MarkerSerializer(services.markers(user).get(pk=merged.pk)).data)

    @extend_schema(parameters=[PeriodFilterSerializer], responses=MarkerHistorySerializer)
    def history(self, request: Request, pk: int) -> Response:
        """Os valores ao longo do tempo, uma série por unidade (CA-10.5 e CA-10.8)."""
        marker = cast(HealthMarker, self.get_object())
        filters = PeriodFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        history = services.marker_history(_user(request), marker, _period(filters.validated_data))
        return Response(MarkerHistorySerializer(history).data)


class HealthView(APIView):
    """Base das consultas sem registro próprio: mesmas permissões dos exames."""

    permission_classes = OwnedViewSet.permission_classes
    section_key = services.SECTION_KEY


class CompareExamsView(HealthView):
    """Dois exames lado a lado."""

    @extend_schema(
        operation_id="health_compare_exams",
        parameters=[CompareExamsParamsSerializer],
        responses=ExamComparisonSerializer,
    )
    def get(self, request: Request) -> Response:
        """Valor, situação e diferença de cada marcador (CA-10.6)."""
        params = CompareExamsParamsSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        ids = (params.validated_data["a"], params.validated_data["b"])
        exams = MedicalExam.objects.for_user(_user(request)).in_bulk(ids)
        if len(exams) != 2:
            raise Http404
        comparison = services.compare_exams(exams[ids[0]], exams[ids[1]])
        return Response(ExamComparisonSerializer(comparison).data)


class ComparePeriodsView(HealthView):
    """Dois períodos lado a lado."""

    @extend_schema(
        operation_id="health_compare_periods",
        parameters=[ComparePeriodsParamsSerializer],
        responses=PeriodComparisonSerializer,
    )
    def get(self, request: Request) -> Response:
        """Quantidade, média, mínimo e máximo por marcador e unidade (CA-10.7)."""
        params = ComparePeriodsParamsSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        user = _user(request)
        ids = data.get("markers", [])
        if ids and HealthMarker.objects.for_user(user).filter(pk__in=ids).count() != len(ids):
            raise Http404
        first = services.Period(data["from1"], data["to1"])
        second = services.Period(data["from2"], data["to2"])
        rows = services.compare_periods(ids, first, second, user=user)
        body = {"period1": first, "period2": second, "rows": rows}
        return Response(PeriodComparisonSerializer(body).data)


class OptionsView(HealthView):
    """Especialidades, anos e exames que os filtros e seletores oferecem."""

    @extend_schema(operation_id="health_options_retrieve", responses=HealthOptionsSerializer)
    def get(self, request: Request) -> Response:
        """Tirados dos dados da pessoa; a tela não tem lista própria (§11.2)."""
        user = _user(request)
        body = {
            "specialties": [{"value": name, "label": name} for name in services.specialties(user)],
            "exams": MedicalExam.objects.for_user(user).only("name", "collected_on"),
            "years": services.years(user),
        }
        return Response(HealthOptionsSerializer(body).data)
