"""Base dos testes de Compras: uma pessoa com a seção ativa e o cliente dela."""

from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections
from shopping.models import ShoppingItem

URL = "/api/v1/shopping/"
CLEAR = f"{URL}clear-purchased/"


def detail(item: ShoppingItem, action: str = "") -> str:
    """``/api/v1/shopping/<id>/`` ou o de uma ação."""
    return f"{URL}{item.pk}/{action}{'/' if action else ''}"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["shopping"])
    return user


class ShoppingApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(self, name: str = "Item", **fields: Any) -> ShoppingItem:
        owner = fields.pop("owner", self.user)
        return ShoppingItem.objects.create(owner=owner, name=name, **fields)
