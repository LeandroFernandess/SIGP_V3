"""Endpoints de ``/api/v1/todos/`` (RF07)."""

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
from todos import services
from todos.models import Todo
from todos.serializers import (
    TodoCountersSerializer,
    TodoFilterSerializer,
    TodoOptionsSerializer,
    TodoSerializer,
    TodoStatus,
)


@extend_schema_view(list=extend_schema(parameters=[TodoFilterSerializer]))
class TodoViewSet(OwnedViewSet):
    """Tarefas do usuário."""

    queryset = Todo.objects.all()
    serializer_class = TodoSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Filtros da listagem; o detalhe e as ações não são filtrados."""
        if self.action != "list":
            return queryset
        filters = TodoFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return services.filter_todos(queryset, **filters.validated_data)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_todo(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção."""
        serializer.instance = services.update_todo(
            self._user, cast(Todo, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: Todo) -> None:
        """Exclui pela trava da seção."""
        services.delete_todo(self._user, instance.pk)

    @extend_schema(request=None, responses=TodoSerializer)
    @action(detail=True, methods=["post"])
    def complete(self, request: Request, pk: str | None = None) -> Response:
        """Marca como concluída."""
        todo = services.complete_todo(self._user, self.get_object().pk)
        return Response(self.get_serializer(todo).data)

    @extend_schema(request=None, responses=TodoSerializer)
    @action(detail=True, methods=["post"])
    def reopen(self, request: Request, pk: str | None = None) -> Response:
        """Volta a pendente."""
        todo = services.reopen_todo(self._user, self.get_object().pk)
        return Response(self.get_serializer(todo).data)

    @extend_schema(responses=TodoCountersSerializer)
    @action(detail=False, methods=["get"])
    def counters(self, request: Request) -> Response:
        """Todas, pendentes e concluídas."""
        return Response(TodoCountersSerializer(services.counters(self._user)).data)

    @extend_schema(responses=TodoOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Status, categorias e prioridades com os rótulos."""
        choices = {
            "statuses": choice_items(TodoStatus),
            "categories": choice_items(Todo.Category),
            "priorities": choice_items(Todo.Priority),
        }
        return Response(TodoOptionsSerializer(choices).data)
