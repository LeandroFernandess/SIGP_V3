"""Endpoints de ``/api/v1/reminders/`` (RF15)."""

from typing import Any, cast

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from accounts.models import User
from base.api import OwnedViewSet
from base.serializers import choice_items
from reminders import services
from reminders.models import Reminder
from reminders.serializers import ReminderOptionsSerializer, ReminderSerializer


class ReminderViewSet(OwnedViewSet):
    """Lembretes do usuário."""

    queryset = Reminder.objects.all()
    serializer_class = ReminderSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_reminder(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção."""
        serializer.instance = services.update_reminder(
            self._user, cast(Reminder, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: Reminder) -> None:
        """Exclui pela trava da seção."""
        services.delete_reminder(self._user, instance.pk)

    @extend_schema(request=None, responses=ReminderSerializer)
    @action(detail=True, methods=["post"])
    def done(self, request: Request, pk: str | None = None) -> Response:
        """Feito hoje: a última vez vira hoje em São Paulo (CA-15.2)."""
        reminder = services.mark_done(self._user, self.get_object().pk)
        return Response(self.get_serializer(reminder).data)

    # ``options`` é o método HTTP OPTIONS do DRF: a ação não pode ter esse nome.
    @extend_schema(responses=ReminderOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Categorias, unidades e situações com os rótulos."""
        choices = {
            "categories": choice_items(Reminder.Category),
            "units": choice_items(Reminder.IntervalUnit),
            "statuses": choice_items(services.ReminderStatus),
        }
        return Response(ReminderOptionsSerializer(choices).data)
