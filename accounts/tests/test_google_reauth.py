"""Confirmação de identidade no Google (PRD §15.2)."""

import json
import time
from unittest import mock

from allauth.socialaccount.models import SocialAccount

from accounts import google_simulator, services
from accounts.models import User
from accounts.tests.google import COOKIE, GoogleTestCase, identity, query
from base.tests.utils import TEST_PASSWORD, make_user

SECURITY = "/configuracoes/seguranca"


class ReauthTestCase(GoogleTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.user = self.sign_up_with_google("maria@example.com")

    def confirm(self, who: dict[str, str]) -> str:
        return self.google(who, callback_url=SECURITY)


class ReauthRedirectTests(ReauthTestCase):
    def test_a_logged_in_person_is_asked_to_authenticate_again(self) -> None:
        params = query(self.start(callback_url=SECURITY))

        self.assertEqual(params["prompt"], "login")
        self.assertEqual(
            json.loads(params["claims"]), {"id_token": {"auth_time": {"essential": True}}}
        )

    def test_linking_an_account_asks_for_no_new_authentication(self) -> None:
        params = query(self.start(process="connect", callback_url=SECURITY))

        self.assertNotIn("prompt", params)
        self.assertNotIn("claims", params)


class SameAccountTests(ReauthTestCase):
    def test_the_same_google_account_records_the_confirmation(self) -> None:
        key = self.client.session.session_key

        destination = self.confirm(identity("maria@example.com"))

        self.assertEqual(destination, f"{SECURITY}?reauth=ok")
        self.assertTrue(self.session_data()["reauth_recent"])
        self.assertEqual(self.current_code(), self.user.code)
        # Não houve novo login: a sessão é a mesma.
        self.assertEqual(self.client.session.session_key, key)

    def test_the_confirmation_expires_after_five_minutes(self) -> None:
        self.confirm(identity("maria@example.com"))
        start = time.time()

        for seconds, recent in ((290, True), (301, False)):
            with (
                self.subTest(seconds=seconds),
                mock.patch("accounts.services.time.time", return_value=start + seconds),
            ):
                self.assertEqual(self.session_data()["reauth_recent"], recent)
        self.assertEqual(services.REAUTH_TIMEOUT_SECONDS, 300)

    def test_an_old_authentication_reported_by_google_is_refused(self) -> None:
        old = str(int(time.time()) - 3600)

        destination = self.confirm(identity("maria@example.com", auth_time=old))

        self.assertEqual(destination, f"{SECURITY}?erro=confirmacao_antiga")
        self.assertFalse(self.session_data()["reauth_recent"])
        self.assertEqual(self.current_code(), self.user.code)

    def test_a_fresh_authentication_reported_by_google_is_accepted(self) -> None:
        now = str(int(time.time()))

        destination = self.confirm(identity("maria@example.com", auth_time=now))

        self.assertEqual(destination, f"{SECURITY}?reauth=ok")

    def test_an_authentication_in_the_future_is_refused(self) -> None:
        for seconds in (120, 3600):
            with self.subTest(seconds=seconds):
                future = str(int(time.time()) + seconds)

                destination = self.confirm(identity("maria@example.com", auth_time=future))

                self.assertEqual(destination, f"{SECURITY}?erro=confirmacao_antiga")
                self.assertFalse(self.session_data()["reauth_recent"])

    def test_a_small_clock_difference_is_tolerated(self) -> None:
        ahead = str(int(time.time()) + 1)

        destination = self.confirm(identity("maria@example.com", auth_time=ahead))

        self.assertEqual(destination, f"{SECURITY}?reauth=ok")

    def test_an_authentication_time_of_another_type_is_refused(self) -> None:
        profile = google_simulator._profile
        # O userinfo também vai para o extra_data: nada garante o tipo.
        for value in ("ontem", str(int(time.time())), time.time()):
            with (
                self.subTest(value=value),
                mock.patch(
                    "accounts.google_simulator._profile",
                    lambda who, value=value: {**profile(who), "auth_time": value},
                ),
            ):
                destination = self.confirm(identity("maria@example.com"))

                self.assertEqual(destination, f"{SECURITY}?erro=confirmacao_antiga")
                self.assertFalse(self.session_data()["reauth_recent"])

    def test_a_flow_started_before_the_login_does_not_count(self) -> None:
        self.client.logout()
        url = self.start(callback_url=SECURITY)
        # O estado do OAuth guardado como visitante continua na sessão depois do login.
        self.client.force_login(self.user)

        destination = self.finish(url, identity("maria@example.com"))

        # Mesma conta: volta sem erro, mas sem contar como confirmação.
        self.assertEqual(destination, SECURITY)
        self.assertEqual(self.current_code(), self.user.code)
        self.assertFalse(self.session_data()["reauth_recent"])

    def test_an_account_with_a_password_is_not_confirmed_by_google(self) -> None:
        # Quem tem senha confirma com ela (§15.3): o Google não exige digitar nada.
        self.user.set_password(TEST_PASSWORD)
        self.user.save()
        self.client.force_login(self.user)

        destination = self.confirm(identity("maria@example.com"))

        self.assertEqual(destination, SECURITY)
        self.assertEqual(self.current_code(), self.user.code)
        self.assertFalse(self.session_data()["reauth_recent"])

    def test_cancelling_keeps_the_session(self) -> None:
        url = self.start(callback_url=SECURITY)
        self.client.cookies[COOKIE] = "error=access_denied"
        back = self.client.get(url)

        done = self.client.get(back["Location"])

        self.assertEqual(query(done["Location"])["error"], "cancelled")
        self.assertEqual(self.current_code(), self.user.code)
        self.assertFalse(self.session_data()["reauth_recent"])


class OtherAccountTests(ReauthTestCase):
    """Fluxo com sessão aberta nunca troca, cria nem abre outra conta."""

    def assert_session_intact(self, destination: str) -> None:
        self.assertEqual(destination, f"{SECURITY}?erro=outra_conta")
        self.assertEqual(self.current_code(), self.user.code)
        self.assertFalse(self.session_data()["reauth_recent"])

    def test_an_unknown_google_account(self) -> None:
        users = User.objects.count()

        self.assert_session_intact(self.confirm(identity("desconhecida@example.com")))

        self.assertEqual(User.objects.count(), users)
        self.assertEqual(SocialAccount.objects.count(), 1)

    def test_the_google_account_of_another_person(self) -> None:
        other = self.client_class()
        self.google(identity("joao@example.com"), client=other)

        self.assert_session_intact(self.confirm(identity("joao@example.com")))

    def test_a_google_account_with_the_email_of_a_local_account(self) -> None:
        make_user("local@example.com")

        self.assert_session_intact(self.confirm(identity("local@example.com")))

    def test_a_local_account_without_google(self) -> None:
        local = make_user("local@example.com")
        self.client.post(
            "/api/v1/auth/login/",
            {"username": local.code, "password": TEST_PASSWORD},
            content_type="application/json",
        )

        destination = self.confirm(identity("maria@example.com"))

        self.assertEqual(destination, f"{SECURITY}?erro=outra_conta")
        self.assertEqual(self.current_code(), local.code)
