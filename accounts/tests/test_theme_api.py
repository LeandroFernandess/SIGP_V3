"""Tema salvo no usuário (RF04.3, CA-04.4)."""

import tempfile
from pathlib import Path
from typing import Any

from django.core.cache import cache
from django.test import override_settings

from accounts.models import User
from accounts.tests.api import SESSION_URL, AuthApiTestCase
from base.tests.utils import TEST_PASSWORD, make_user

URL = "/api/v1/me/"


class ThemeTests(AuthApiTestCase):
    def setUp(self) -> None:
        cache.clear()
        self.user = make_user("ana@example.com", full_name="Ana Souza")
        self.client.force_login(self.user)

    def patch(self, **body: Any) -> Any:
        return self.client.patch(URL, body, format="json")

    def theme(self) -> str:
        return User.objects.get(pk=self.user.pk).theme

    def page(self) -> bytes:
        with tempfile.TemporaryDirectory() as directory:
            index = Path(directory) / "index.html"
            index.write_text('<html lang="pt-BR">', encoding="utf-8")
            with override_settings(SPA_INDEX_PATH=index):
                return self.client.get("/").content

    def test_the_chosen_theme_reaches_the_profile_the_session_and_the_page(self) -> None:
        response = self.patch(theme="dark")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["theme"], "dark")
        self.assertEqual(self.client.get(URL).json()["theme"], "dark")
        self.assertEqual(self.client.get(SESSION_URL).json()["user"]["theme"], "dark")
        self.assertIn(b'<html data-theme="dark" lang="pt-BR">', self.page())

        self.patch(theme="light")

        self.assertIn(b'<html data-theme="light" lang="pt-BR">', self.page())

    def test_it_follows_the_account_to_another_browser(self) -> None:
        self.patch(theme="dark")
        other = self.client_class()

        response = other.post(
            "/api/v1/auth/login/",
            {"username": self.user.code, "password": TEST_PASSWORD},
            format="json",
        )

        self.assertEqual(response.json()["user"]["theme"], "dark")

    def test_changing_only_the_theme_touches_nothing_else(self) -> None:
        # Nome gravado por outra aba enquanto o pedido do tema já estava a caminho.
        User.objects.filter(pk=self.user.pk).update(full_name="Ana B.")

        response = self.patch(theme="dark", code="SIGP999", avatar="x", is_staff=True)

        self.assertEqual(response.status_code, 200, response.content)
        user = User.objects.get(pk=self.user.pk)
        self.assertEqual(
            (user.full_name, user.email, user.code, user.is_staff, user.avatar.name or ""),
            ("Ana B.", "ana@example.com", self.user.code, False, ""),
        )

    def test_other_values_are_refused_on_the_field(self) -> None:
        for value in ("sepia", "DARK", "", None, 1):
            with self.subTest(value=value):
                response = self.patch(theme=value)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()["fields"]), ["theme"])
        self.assertEqual(self.theme(), "light")

    def test_the_theme_needs_a_session(self) -> None:
        self.client.logout()

        self.assertEqual(self.patch(theme="dark").status_code, 401)
        self.assertEqual(self.theme(), "light")
