"""Base dos testes de Lembretes: uma pessoa com a seção ativa e o cliente dela."""

from datetime import date
from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from reminders.models import Reminder
from sections import services as sections

URL = "/api/v1/reminders/"


def detail(reminder: Reminder, action: str = "") -> str:
    """``/api/v1/reminders/<id>/`` (ou ``<id>/<action>/``)."""
    path = f"{URL}{reminder.pk}/"
    return f"{path}{action}/" if action else path


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["reminders"])
    return user


class ReminderApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(self, title: str = "Lembrete", **fields: Any) -> Reminder:
        owner = fields.pop("owner", self.user)
        fields.setdefault("interval_value", 1)
        fields.setdefault("interval_unit", "months")
        fields.setdefault("last_done_on", date(2026, 1, 31))
        return Reminder.objects.create(owner=owner, title=title, **fields)
