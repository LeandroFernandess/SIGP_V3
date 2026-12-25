"""Endpoints de ``/api/v1/bookmarks/`` (RF12)."""

from typing import Any, cast

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from accounts.models import User
from base.api import OwnedViewSet
from base.serializers import choice_items
from bookmarks import services
from bookmarks.models import Bookmark
from bookmarks.serializers import (
    BookmarkFilterSerializer,
    BookmarkOptionsSerializer,
    BookmarkSerializer,
)


@extend_schema_view(list=extend_schema(parameters=[BookmarkFilterSerializer]))
class BookmarkViewSet(OwnedViewSet):
    """Links do usuário."""

    queryset = Bookmark.objects.all()
    serializer_class = BookmarkSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Filtro da listagem; o detalhe não é filtrado."""
        if self.action != "list":
            return queryset
        filters = BookmarkFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return services.filter_bookmarks(queryset, **filters.validated_data)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_bookmark(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção."""
        serializer.instance = services.update_bookmark(
            self._user, cast(Bookmark, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: Bookmark) -> None:
        """Exclui pela trava da seção."""
        services.delete_bookmark(self._user, instance.pk)

    # ``options`` é o método HTTP OPTIONS do DRF: a ação não pode ter esse nome.
    @extend_schema(responses=BookmarkOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Categorias com os rótulos."""
        choices = {"categories": choice_items(Bookmark.Category)}
        return Response(BookmarkOptionsSerializer(choices).data)
