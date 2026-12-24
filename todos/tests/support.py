"""Base dos testes de Tarefas: uma pessoa com a seção ativa e o cliente dela."""

from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections
from todos.models import Todo

URL = "/api/v1/todos/"


def detail(todo: Todo, action: str = "") -> str:
    """``/api/v1/todos/<id>/`` ou o de uma ação."""
    return f"{URL}{todo.pk}/{action}{'/' if action else ''}"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["todos"])
    return user


class TodoApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(self, title: str = "Tarefa", **fields: Any) -> Todo:
        return Todo.objects.create(owner=fields.pop("owner", self.user), title=title, **fields)
