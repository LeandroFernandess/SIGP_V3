"""Troca de senha: ``/api/v1/auth/password/change/`` (RF05.4, CA-05.1)."""

from typing import Any

from django.core.cache import cache

from accounts.models import User
from accounts.tests.api import SESSION_URL, AuthApiTestCase, csrf_client
from accounts.tests.google import GoogleTestCase
from base.tests.utils import TEST_PASSWORD, make_user

URL = "/api/v1/auth/password/change/"
NEW = "uma senha nova e longa"
WRONG = "Senha atual incorreta."


def body(
    current: str = TEST_PASSWORD, new: str = NEW, confirm: str | None = None
) -> dict[str, str]:
    return {
        "current_password": current,
        "new_password": new,
        "new_password_confirm": new if confirm is None else confirm,
    }


class PasswordChangeTests(AuthApiTestCase):
    def setUp(self) -> None:
        cache.clear()
        self.user = make_user("ana@example.com", full_name="Ana Souza")
        self.client.force_login(self.user)

    def change(self, **kwargs: Any) -> Any:
        return self.client.post(URL, body(**kwargs), format="json")

    def password_is(self, password: str) -> bool:
        return User.objects.get(pk=self.user.pk).check_password(password)

    def test_the_new_password_works_and_the_session_continues(self) -> None:
        response = self.change()

        self.assertEqual(response.status_code, 204, response.content)
        self.assertEqual(self.logged_in_code(), self.user.code)
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 200)
        other = self.client_class()
        login = {"username": self.user.code, "password": TEST_PASSWORD}
        self.assertEqual(other.post("/api/v1/auth/login/", login).status_code, 400)
        login["password"] = NEW
        self.assertEqual(other.post("/api/v1/auth/login/", login).status_code, 200)

    def test_the_other_sessions_of_the_account_end(self) -> None:
        elsewhere = self.client_class()
        elsewhere.force_login(self.user)
        self.assertEqual(elsewhere.get("/api/v1/me/").status_code, 200)

        self.change()

        self.assertEqual(elsewhere.get("/api/v1/me/").status_code, 401)

    def test_a_wrong_current_password_changes_nothing(self) -> None:
        response = self.change(current="errada-123")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"current_password": [WRONG]})
        self.assertTrue(self.password_is(TEST_PASSWORD))

    def test_the_native_validators_answer_on_their_fields(self) -> None:
        cases = {
            "new_password": {"new": "12345678"},
            "new_password_confirm": {"confirm": "outra coisa bem longa"},
        }
        for field, kwargs in cases.items():
            with self.subTest(field=field):
                response = self.change(**kwargs)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()["fields"]), [field])
        similar = self.change(new="ana@example.com")
        self.assertEqual(list(similar.json()["fields"]), ["new_password"])
        self.assertTrue(self.password_is(TEST_PASSWORD))

    def test_every_field_is_required(self) -> None:
        response = self.client.post(URL, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            sorted(response.json()["fields"]),
            ["current_password", "new_password", "new_password_confirm"],
        )

    def test_wrong_passwords_count_on_the_login_limit(self) -> None:
        for _ in range(5):
            self.change(current="errada-123")

        response = self.change()

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["code"], "too_many_attempts")
        self.assertTrue(self.password_is(TEST_PASSWORD))

    def test_the_new_password_must_differ_from_the_current_one(self) -> None:
        response = self.change(new=TEST_PASSWORD, confirm=TEST_PASSWORD)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["fields"],
            {"new_password": ["A nova senha deve ser diferente da senha atual."]},
        )
        self.assertTrue(self.password_is(TEST_PASSWORD))
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 200)

    def test_the_current_password_is_checked_before_the_new_one(self) -> None:
        response = self.change(current="errada-123", new=TEST_PASSWORD)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"current_password": [WRONG]})
        self.assertTrue(self.password_is(TEST_PASSWORD))

    def test_a_refused_new_password_does_not_count_as_an_attempt(self) -> None:
        for _ in range(6):
            self.change(new="12345678")

        self.assertEqual(self.change().status_code, 204)

    def test_a_same_password_refusal_does_not_count_as_an_attempt(self) -> None:
        for _ in range(6):
            self.change(new=TEST_PASSWORD, confirm=TEST_PASSWORD)

        self.assertEqual(self.change().status_code, 204)

    def test_the_recent_confirmation_of_the_old_password_is_forgotten(self) -> None:
        self.client.post("/api/v1/auth/reauth/", {"password": TEST_PASSWORD}, format="json")
        self.assertTrue(self.client.get(SESSION_URL).json()["reauth_recent"])

        self.change()

        self.assertFalse(self.client.get(SESSION_URL).json()["reauth_recent"])

    def test_it_does_not_overwrite_other_fields_of_the_account(self) -> None:
        User.objects.filter(pk=self.user.pk).update(theme="dark")

        self.change()

        self.assertEqual(User.objects.get(pk=self.user.pk).theme, "dark")

    def test_it_requires_a_session_and_csrf(self) -> None:
        self.assertEqual(self.client_class().post(URL, body(), format="json").status_code, 401)
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, body(), format="json")

        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertTrue(self.password_is(TEST_PASSWORD))


class GoogleAccountPasswordChangeTests(GoogleTestCase):
    def test_an_account_without_password_has_nothing_to_change(self) -> None:
        user = self.sign_up_with_google("maria@example.com")

        response = self.client.post(URL, body(), content_type="application/json")

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(response.json()["code"], "password_not_set")
        self.assertFalse(User.objects.get(pk=user.pk).has_usable_password())
