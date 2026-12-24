"""Vincular e desvincular o Google: CA-01.15, CA-01.16, CA-01.18 e CA-01.19."""

import time
from unittest import mock

from allauth.socialaccount.models import SocialAccount
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext

from accounts import services
from accounts.adapters import SigpSocialAccountAdapter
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
REAUTH_URL = "/api/v1/auth/reauth/"


class ConnectTestCase(GoogleTestCase):
    def log_in(self, user: User) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": user.code, "password": TEST_PASSWORD},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)

    def confirm(self, password: str = TEST_PASSWORD, client=None) -> None:
        """Confirma a senha atual, como o modal de Configurações → Segurança."""
        response = (client or self.client).post(
            REAUTH_URL, {"password": password}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 204, response.content)

    def forget_confirmation(self) -> None:
        """Apaga a confirmação da sessão, como se tivesse vencido."""
        session = self.client.session
        session.pop(services.REAUTH_SESSION_KEY, None)
        session.save()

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
        self.confirm()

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
        self.confirm()

        destination = self.connect(identity("joao@example.com"))

        self.assertEqual(
            query(destination), {"error": "connected_other", "error_process": "connect"}
        )
        self.assertEqual(self.linked(), [])

    def test_only_one_google_account_per_person(self) -> None:
        self.confirm()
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
        self.confirm()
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
        self.confirm()

        response = self.disconnect(uid)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"][0]["code"], "account_not_found")
        self.assertTrue(SocialAccount.objects.exists())


class ConnectReauthTests(ConnectTestCase):
    """CA-01.18: vincular e desvincular trocam a forma de entrar; pedem a senha."""

    def setUp(self) -> None:
        super().setUp()
        self.user = make_user("ana@example.com")
        self.log_in(self.user)

    def test_linking_without_recent_confirmation_is_refused(self) -> None:
        destination = self.connect(identity("ana.google@example.com"))

        self.assertEqual(destination, f"{SECURITY}?erro=confirmacao_necessaria")
        self.assertFalse(SocialAccount.objects.exists())
        self.assertEqual(self.linked(), [])

    def test_an_expired_confirmation_is_refused(self) -> None:
        self.confirm()
        session = self.client.session
        session[services.REAUTH_SESSION_KEY] = int(time.time()) - services.REAUTH_TIMEOUT_SECONDS
        session.save()

        destination = self.connect(identity("ana.google@example.com"))

        self.assertEqual(destination, f"{SECURITY}?erro=confirmacao_necessaria")
        self.assertFalse(SocialAccount.objects.exists())

    def test_linking_after_confirming_the_password_works(self) -> None:
        self.confirm()

        destination = self.connect(identity("ana.google@example.com"))

        self.assertEqual(destination, f"{SECURITY}?google=vinculado")
        self.assertEqual(len(self.linked()), 1)

    def test_unlinking_without_recent_confirmation_is_refused(self) -> None:
        self.confirm()
        self.connect(identity("ana.google@example.com"))
        (account,) = self.linked()
        self.forget_confirmation()

        response = self.disconnect(account["uid"])

        self.assertEqual(response.status_code, 403, response.content)
        self.assertEqual(response.json()["errors"][0]["code"], "reauth_required")
        self.assertEqual(len(self.linked()), 1)
        self.assertTrue(SocialAccount.objects.exists())

    def test_unlinking_after_confirming_the_password_works(self) -> None:
        self.confirm()
        self.connect(identity("ana.google@example.com"))
        (account,) = self.linked()
        self.forget_confirmation()

        self.confirm()
        response = self.disconnect(account["uid"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.linked(), [])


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
        session = client.session
        session[services.REAUTH_SESSION_KEY] = int(time.time())
        session.save()

        response = client.delete(
            PROVIDERS_URL, {"provider": "google", "account": "1"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")

    def test_a_visitor_cannot_unlink(self) -> None:
        response = self.disconnect("1")

        self.assertEqual(response.status_code, 401)

    def test_the_list_needs_a_session(self) -> None:
        self.assertEqual(self.client.get(PROVIDERS_URL).status_code, 401)


class ConnectRaceTests(ConnectTestCase):
    """Dois ``connect`` simultâneos na mesma sessão (revisão independente da Sprint 3)."""

    def setUp(self) -> None:
        super().setUp()
        self.user = make_user("ana@example.com")
        self.log_in(self.user)
        self.confirm()
        self.assertEqual(
            self.connect(identity("ana.google@example.com")), f"{SECURITY}?google=vinculado"
        )

    def test_the_database_refuses_a_second_google_link(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            SocialAccount.objects.create(
                user=self.user, provider="google", uid="outra-conta", extra_data={}
            )
        self.assertEqual(SocialAccount.objects.count(), 1)

    def test_a_second_link_that_passed_the_check_returns_the_error(self) -> None:
        # A corrida: as duas requisições passaram pela checagem de vínculo único
        # antes de qualquer uma gravar. O índice único recusa a segunda gravação e
        # o callback devolve o mesmo aviso, sem erro 500.
        with mock.patch.object(SigpSocialAccountAdapter, "_refuse_second_link", return_value=None):
            destination = self.connect(identity("segunda@example.com"))
        self.assertEqual(destination, f"{RETURN_URL}?erro=google_ja_vinculado")
        self.assertEqual(SocialAccount.objects.count(), 1)

    def test_the_callback_locks_the_row_of_who_is_logged_in(self) -> None:
        with CaptureQueriesContext(connection) as queries:
            self.connect(identity("segunda@example.com"))

        sql = [query["sql"] for query in queries.captured_queries]
        self.assertTrue(
            any("accounts_user" in text and "FOR UPDATE" in text for text in sql),
            "o callback não travou a linha do usuário",
        )
