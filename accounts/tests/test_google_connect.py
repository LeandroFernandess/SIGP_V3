"""Vincular e desvincular o Google: CA-01.15 e CA-01.16."""

from allauth.socialaccount.models import SocialAccount

from accounts.models import User
from accounts.tests.google import (
    PROVIDERS_URL,
    RETURN_URL,
    GoogleTestCase,
    identity,
    query,
)
from base.tests.utils import TEST_PASSWORD, make_user

SECURITY = "/configuracoes/seguranca"


class ConnectTestCase(GoogleTestCase):
    def log_in(self, user: User) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": user.code, "password": TEST_PASSWORD},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)

    def connect(self, who: dict[str, str]) -> str:
        return self.google(who, process="connect", callback_url=SECURITY)

    def disconnect(self, uid: str):
        return self.client.delete(
            PROVIDERS_URL,
            {"provider": "google", "account": uid},
            content_type="application/json",
        )

    def linked(self) -> list[dict]:
        return list(self.client.get(PROVIDERS_URL).json()["data"])


class ConnectTests(ConnectTestCase):
    """CA-01.15."""

    def setUp(self) -> None:
        super().setUp()
        self.user = make_user("ana@example.com")
        self.log_in(self.user)

    def test_the_link_appears_and_google_enters_the_same_account(self) -> None:
        self.assertEqual(self.linked(), [])

        destination = self.connect(identity("ana.google@example.com"))

        self.assertEqual(destination, f"{SECURITY}?google=vinculado")
        (account,) = self.linked()
        self.assertEqual(account["display"], "ana.google@example.com")
        self.assertEqual(account["provider"]["id"], "google")
        self.assertEqual(self.current_code(), self.user.code)
        self.client.post("/api/v1/auth/logout/")
        self.assertEqual(self.google(identity("ana.google@example.com")), "/retorno-google")
        self.assertEqual(self.current_code(), self.user.code)
        self.assertEqual(User.objects.count(), 1)

    def test_a_google_account_of_another_person_is_refused(self) -> None:
        other = self.client_class()
        self.google(identity("joao@example.com"), client=other)

        destination = self.connect(identity("joao@example.com"))

        self.assertEqual(
            query(destination), {"error": "connected_other", "error_process": "connect"}
        )
        self.assertEqual(self.linked(), [])

    def test_only_one_google_account_per_person(self) -> None:
        self.connect(identity("ana.google@example.com"))

        destination = self.connect(identity("segunda@example.com"))

        self.assertEqual(destination, f"{SECURITY}?erro=google_ja_vinculado")
        self.assertEqual(len(self.linked()), 1)

    def test_a_visitor_cannot_link(self) -> None:
        self.client.logout()

        destination = self.connect(identity("ana.google@example.com"))

        self.assertEqual(query(destination)["error"], "permission_denied")
        self.assertFalse(SocialAccount.objects.exists())

    def test_an_account_with_password_can_unlink(self) -> None:
        self.connect(identity("ana@example.com"))
        (account,) = self.linked()

        response = self.disconnect(account["uid"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["data"], [])
        self.client.post("/api/v1/auth/logout/")
        # Sem o vínculo, o e-mail igual volta a ser um conflito, e não um login.
        self.assertEqual(
            self.google(identity("ana@example.com")), f"{RETURN_URL}?erro=email_em_uso"
        )

    def test_the_link_of_another_person_cannot_be_removed(self) -> None:
        other = self.client_class()
        self.google(identity("joao@example.com"), client=other)
        uid = SocialAccount.objects.get().uid

        response = self.disconnect(uid)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"][0]["code"], "account_not_found")
        self.assertTrue(SocialAccount.objects.exists())


class GoogleOnlyDisconnectTests(ConnectTestCase):
    """CA-01.16."""

    def test_an_account_without_password_cannot_unlink(self) -> None:
        self.sign_up_with_google("maria@example.com")
        (account,) = self.linked()

        response = self.disconnect(account["uid"])

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(response.json()["errors"][0]["code"], "no_password")
        self.assertEqual(len(self.linked()), 1)

    def test_unlinking_requires_csrf(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(make_user("ana@example.com"))

        response = client.delete(
            PROVIDERS_URL, {"provider": "google", "account": "1"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 403)

    def test_the_list_needs_a_session(self) -> None:
        self.assertEqual(self.client.get(PROVIDERS_URL).status_code, 401)
