"""Base dos testes de Links úteis: uma pessoa com a seção ativa e o cliente dela."""

from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from bookmarks.models import Bookmark
from sections import services as sections

URL = "/api/v1/bookmarks/"


def detail(bookmark: Bookmark) -> str:
    """``/api/v1/bookmarks/<id>/``."""
    return f"{URL}{bookmark.pk}/"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["bookmarks"])
    return user


class BookmarkApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(self, title: str = "Link", **fields: Any) -> Bookmark:
        owner = fields.pop("owner", self.user)
        fields.setdefault("url", "https://example.com")
        return Bookmark.objects.create(owner=owner, title=title, **fields)
