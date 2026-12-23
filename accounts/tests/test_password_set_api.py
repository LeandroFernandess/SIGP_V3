"""Definir senha em contas do Google: CA-01.13 e CA-01.14 (RF01.5a)."""

import time

from accounts import services
from accounts.models import User
from accounts.tests.google import GoogleTestCase, identity
from base.tests.utils import TEST_PASSWORD, make_user

SET_URL = "/api/v1/auth/password/set/"
SECURITY = "/configuracoes/seguranca"
NEW = "uma senha nova e longa"


class PasswordSetTestCase(GoogleTestCase):
    def set_password(self, password: str = NEW, confirm: str | None = None, client=None):
        return (client or self.client).post(
            SET_URL,
            {"new_password": password, "new_password_confirm": confirm or password},
            content_type="application/json",
        )

    def confirm_identity(self) -> None:
        destination = self.google(identity("maria@example.com"), callback_url=SECURITY)
        self.assertEqual(destination, f"{SECURITY}?reauth=ok")


class GoogleAccountPasswordTests(PasswordSetTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.user = self.sign_up_with_google("maria@example.com")

    def test_without_a_recent_confirmation_it_is_refused(self) -> None:
        response = self.set_password()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "reauth_required")
        self.assertFalse(User.objects.get(pk=self.user.pk).has_usable_password())

    def test_a_confirmation_dated_in_the_future_does_not_count(self) -> None:
        session = self.client.session
        session[services.REAUTH_SESSION_KEY] = int(time.time()) + 3600
        session.save()

        self.assertFalse(self.session_data()["reauth_recent"])
        self.assertEqual(self.set_password().json()["code"], "reauth_required")

    def test_after_confirming_both_ways_in_work(self) -> None:
        self.confirm_identity()

        response = self.set_password()

        self.assertEqual(response.status_code, 204, response.content)
        # A sessão continua, mesmo com a senha trocada.
        self.assertEqual(self.current_code(), self.user.code)
        self.assertTrue(self.session_data()["has_password"])
        self.client.post("/api/v1/auth/logout/")
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": self.user.code, "password": NEW},
            content_type="application/json",
        )
        self.assertEqual(login.status_code, 200, login.content)
        self.client.post("/api/v1/auth/logout/")
        self.google(identity("maria@example.com"))
        self.assertEqual(self.current_code(), self.user.code)

    def test_defining_the_password_clears_the_google_confirmation(self) -> None:
        # A confirmação no Google valeu para criar a senha; daqui em diante, quem
        # confirma a identidade é a senha (RF01.5b, RF01.10).
        self.confirm_identity()
        self.assertTrue(self.session_data()["reauth_recent"])

        response = self.set_password()

        self.assertEqual(response.status_code, 204, response.content)
        self.assertFalse(self.session_data()["reauth_recent"])

    def test_native_validators_and_confirmation_apply_per_field(self) -> None:
        self.confirm_identity()
        cases = {
            "new_password": ("12345678", "12345678"),
            "new_password_confirm": (NEW, "outra coisa bem longa"),
        }
        for field, (password, confirm) in cases.items():
            with self.subTest(field=field):
                response = self.set_password(password, confirm)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()["fields"]), [field])
        self.assertFalse(User.objects.get(pk=self.user.pk).has_usable_password())

    def test_it_is_not_a_way_to_change_an_existing_password(self) -> None:
        self.confirm_identity()
        self.set_password()

        response = self.set_password("mais uma senha diferente")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "password_already_set")

    def test_csrf_is_required(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = self.set_password(client=client)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")


class LocalAccountPasswordSetTests(PasswordSetTestCase):
    def test_an_account_with_password_is_refused_even_right_after_the_password(self) -> None:
        user = make_user("ana@example.com")
        self.client.force_login(user)
        self.client.post(
            "/api/v1/auth/reauth/", {"password": TEST_PASSWORD}, content_type="application/json"
        )

        response = self.set_password()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "password_already_set")

    def test_the_password_confirmation_also_counts_as_recent(self) -> None:
        user = make_user("ana@example.com")
        self.client.force_login(user)
        self.assertFalse(self.session_data()["reauth_recent"])

        self.client.post(
            "/api/v1/auth/reauth/", {"password": TEST_PASSWORD}, content_type="application/json"
        )

        self.assertTrue(self.session_data()["reauth_recent"])
        self.assertTrue(self.session_data()["has_password"])
