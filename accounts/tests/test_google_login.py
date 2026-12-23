"""Cadastro e login pelo Google: CA-01.7, CA-01.8, CA-01.12 e RF02 para contas Google."""

from unittest import mock
from urllib.parse import urlsplit

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialToken
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import override_settings

from accounts import services
from accounts.models import EMAIL_TAKEN_MESSAGE, User
from accounts.tests.google import (
    CALLBACK_PATH,
    COOKIE,
    RETURN_URL,
    SIMULATOR_PATH,
    GoogleTestCase,
    identity,
    query,
)
from base.tests.utils import TEST_PASSWORD, make_user, restart_user_code_sequence


class AuthorizationUrlTests(GoogleTestCase):
    def test_login_asks_for_profile_and_email_with_pkce_and_no_refresh_token(self) -> None:
        url = self.start()
        params = query(url)

        self.assertEqual(urlsplit(url).path, SIMULATOR_PATH)
        self.assertEqual(set(params["scope"].split()), {"profile", "email"})
        self.assertEqual(params["access_type"], "online")
        self.assertEqual(params["code_challenge_method"], "S256")
        self.assertTrue(params["code_challenge"])
        self.assertEqual(urlsplit(params["redirect_uri"]).path, CALLBACK_PATH)

    def test_a_visitor_is_not_forced_to_authenticate_again(self) -> None:
        params = query(self.start())

        self.assertNotIn("prompt", params)
        self.assertNotIn("claims", params)

    @override_settings(GOOGLE_OAUTH_SIMULATED=False)
    def test_without_the_simulator_the_visitor_goes_to_google(self) -> None:
        url = self.start()

        self.assertEqual(urlsplit(url).netloc, "accounts.google.com")


class GoogleSignupTests(GoogleTestCase):
    """CA-01.7."""

    def setUp(self) -> None:
        super().setUp()
        restart_user_code_sequence(12)

    def test_first_login_creates_the_account_with_a_code_and_no_password(self) -> None:
        destination = self.google(identity("maria@example.com"))

        self.assertEqual(destination, "/retorno-google")
        user = User.objects.get()
        self.assertEqual(user.code, "SIGP12")
        self.assertEqual(user.full_name, "Maria do Google")
        self.assertEqual(user.email, "maria@example.com")
        self.assertFalse(user.has_usable_password())
        self.assertIsNone(user.onboarding_completed_at)
        self.assertEqual(SocialAccount.objects.get().user, user)
        self.assertTrue(EmailAddress.objects.get(user=user).verified)
        self.assertEqual(self.current_code(), "SIGP12")

    def test_the_session_asks_for_consent_and_shows_the_code(self) -> None:
        self.google(identity("maria@example.com"))

        data = self.session_data()

        self.assertTrue(data["consent_required"])
        self.assertTrue(data["show_code"])
        self.assertFalse(data["has_password"])
        self.assertFalse(data["reauth_recent"])
        user = User.objects.get()
        self.assertEqual(user.privacy_policy_version, "")
        self.assertIsNone(user.privacy_consented_at)

    def test_no_google_token_is_stored(self) -> None:
        self.google(identity("maria@example.com"))

        self.assertFalse(SocialToken.objects.exists())

    def test_name_comes_from_the_given_and_family_names(self) -> None:
        who = identity("m@example.com", name="", given_name="Maria", family_name="Silva")

        self.google(who)

        self.assertEqual(User.objects.get().full_name, "Maria Silva")

    def test_without_any_name_the_email_prefix_is_used(self) -> None:
        self.google(identity("sem.nome@example.com", name=""))

        self.assertEqual(User.objects.get().full_name, "sem.nome")

    def test_a_long_name_is_cut_to_the_column_size(self) -> None:
        self.google(identity("m@example.com", name="a" * 200))

        self.assertEqual(User.objects.get().full_name, "a" * 150)

    def test_the_next_login_enters_the_same_account_without_the_code_again(self) -> None:
        self.google(identity("maria@example.com"))
        self.client.logout()

        destination = self.google(identity("maria@example.com"))

        self.assertEqual(destination, "/retorno-google")
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(self.current_code(), "SIGP12")
        self.assertFalse(self.session_data()["show_code"])

    def test_an_unverified_email_creates_nothing(self) -> None:
        destination = self.google(identity("maria@example.com", verified="false"))

        self.assertEqual(destination, f"{RETURN_URL}?erro=email_nao_verificado")
        self.assertFalse(User.objects.exists())
        self.assertIsNone(self.current_code())

    def test_cancelling_at_google_returns_with_the_error(self) -> None:
        url = self.start()
        self.client.cookies[COOKIE] = "error=access_denied"
        back = self.client.get(url)

        done = self.client.get(back["Location"])

        self.assertEqual(done.status_code, 302)
        self.assertEqual(query(done["Location"]), {"error": "cancelled", "error_process": "login"})
        self.assertIsNone(self.current_code())

    def test_a_code_without_the_pkce_verifier_is_refused(self) -> None:
        url = self.start()
        forged = url.replace(query(url)["code_challenge"], "outro-desafio")

        destination = self.finish(forged, identity("maria@example.com"))

        self.assertEqual(query(destination)["error"], "unknown")
        self.assertFalse(User.objects.exists())


class EmailConflictTests(GoogleTestCase):
    """CA-01.8."""

    def setUp(self) -> None:
        super().setUp()
        self.local = make_user("Ana@Example.com")

    def assert_refused(self, destination: str) -> None:
        self.assertEqual(destination, f"{RETURN_URL}?erro=email_em_uso")
        self.assertIsNone(self.current_code())
        self.assertFalse(SocialAccount.objects.exists())
        self.assertEqual(User.objects.count(), 1)

    def test_no_login_and_no_link_for_an_email_of_a_local_account(self) -> None:
        restart_user_code_sequence(40)
        password = User.objects.get().password

        self.assert_refused(self.google(identity("ana@example.com")))

        self.assertEqual(User.objects.get().password, password)
        # A recusa não gasta código.
        self.assertEqual(services.next_user_code(), "SIGP40")

    def test_an_address_known_only_to_allauth_also_counts(self) -> None:
        EmailAddress.objects.create(user=self.local, email="outro@example.com", verified=True)

        self.assert_refused(self.google(identity("outro@example.com")))

    def test_an_account_created_meanwhile_is_reported_as_a_conflict(self) -> None:
        errors = [
            ValidationError({"email": [EMAIL_TAKEN_MESSAGE]}),
            IntegrityError("corrida"),
        ]
        for error in errors:
            with (
                self.subTest(error=type(error).__name__),
                mock.patch("accounts.adapters.create_user_with_code", side_effect=error),
            ):
                self.assert_refused(self.google(identity("nova@example.com")))


class UnexpectedSignupErrorTests(GoogleTestCase):
    def test_another_validation_error_is_not_reported_as_an_email_conflict(self) -> None:
        error = ValidationError({"full_name": ["inválido"]})

        with (
            mock.patch("accounts.adapters.create_user_with_code", side_effect=error),
            self.assertRaises(Exception) as raised,
        ):
            self.google(identity("nova@example.com"))

        self.assertNotIn("email_em_uso", str(raised.exception))
        self.assertFalse(User.objects.exists())


class GoogleAccountByCodeTests(GoogleTestCase):
    """CA-01.12."""

    def test_login_by_code_fails_with_the_generic_message_for_any_password(self) -> None:
        user = self.sign_up_with_google("maria@example.com")
        self.client.logout()

        for password in (TEST_PASSWORD, "qualquer-coisa", "!"):
            with self.subTest(password=password):
                response = self.client.post(
                    "/api/v1/auth/login/",
                    {"username": user.code, "password": password},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.json(),
                    {
                        "code": "invalid_credentials",
                        "detail": "Usuário ou senha incorretos.",
                        "fields": {},
                    },
                )


class NewAccountMarkerTests(GoogleTestCase):
    def test_marking_the_code_as_seen_hides_it(self) -> None:
        self.sign_up_with_google("maria@example.com")

        response = self.client.post("/api/v1/auth/code/seen/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(self.session_data()["show_code"])

    def test_the_marker_does_not_pass_to_another_account_in_the_same_browser(self) -> None:
        self.sign_up_with_google("maria@example.com")
        other = make_user("outra@example.com")

        self.client.post(
            "/api/v1/auth/login/",
            {"username": other.code, "password": TEST_PASSWORD},
            content_type="application/json",
        )

        self.assertEqual(self.current_code(), other.code)
        self.assertFalse(self.session_data()["show_code"])

    def test_the_marker_is_bound_to_the_account_it_was_made_for(self) -> None:
        self.sign_up_with_google("maria@example.com")
        other = make_user("outra@example.com")
        session = self.client.session
        session["sigp_new_account"] = other.pk
        session.save()

        self.assertFalse(self.session_data()["show_code"])
