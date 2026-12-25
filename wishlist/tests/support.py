"""Base dos testes da Lista de desejos: uma pessoa com a seção ativa e o cliente dela."""

from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections
from wishlist.models import WishlistItem

URL = "/api/v1/wishlist/"
SUMMARY = f"{URL}summary/"


def detail(item: WishlistItem) -> str:
    """``/api/v1/wishlist/<id>/``."""
    return f"{URL}{item.pk}/"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["wishlist"])
    return user


class WishlistApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(self, title: str = "Desejo", **fields: Any) -> WishlistItem:
        owner = fields.pop("owner", self.user)
        return WishlistItem.objects.create(owner=owner, title=title, **fields)
