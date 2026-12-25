"""Endpoints de ``/api/v1/documents/`` (RF11)."""

from typing import Any, cast

from django.db.models import QuerySet
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from accounts.models import User
from base.api import OwnedViewSet
from base.files import protected_file_response
from base.serializers import choice_items
from documents import services
from documents.models import Document
from documents.serializers import (
    DocumentCreateSerializer,
    DocumentFilterSerializer,
    DocumentOptionsSerializer,
    DocumentSerializer,
)


@extend_schema_view(
    list=extend_schema(parameters=[DocumentFilterSerializer]),
    create=extend_schema(
        request={"multipart/form-data": DocumentCreateSerializer},
        responses={201: DocumentSerializer},
    ),
)
class DocumentViewSet(OwnedViewSet):
    """Documentos do usuário."""

    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        """No envio, o arquivo é obrigatório."""
        return DocumentCreateSerializer if self.action == "create" else DocumentSerializer

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Filtro e busca da listagem; o detalhe não é filtrado."""
        if self.action != "list":
            return queryset
        filters = DocumentFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return services.filter_documents(queryset, **filters.validated_data)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_document(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção; com arquivo novo, troca o antigo."""
        serializer.instance = services.update_document(
            self._user, cast(Document, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: Document) -> None:
        """Exclui o registro e o arquivo."""
        services.delete_document(self._user, instance.pk)

    @extend_schema(
        responses={
            (200, "application/octet-stream"): OpenApiResponse(
                OpenApiTypes.BINARY, description="O arquivo, como anexo (attachment)."
            )
        }
    )
    @action(detail=True, methods=["get"])
    def download(self, request: Request, pk: str | None = None) -> FileResponse:
        """Baixa o arquivo, só para o dono (RF11 e §15.4)."""
        document = cast(Document, self.get_object())
        return protected_file_response(document.file, filename=document.original_filename)

    # ``options`` é o método HTTP OPTIONS do DRF: a ação não pode ter esse nome.
    @extend_schema(responses=DocumentOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Categorias com os rótulos, na ordem do RF11."""
        choices = {"categories": choice_items(Document.Category)}
        return Response(DocumentOptionsSerializer(choices).data)
