"""Apoio aos testes do Google: o fluxo real do allauth com o lado externo simulado."""

from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlencode, urlsplit

from django.test import TestCase, override_settings

from accounts.models import User

REDIRECT_URL = "/_allauth/browser/v1/auth/provider/redirect"
PROVIDERS_URL = "/_allauth/browser/v1/account/providers"
CALLBACK_PATH = "/accounts/google/login/callback/"
SIMULATOR_PATH = "/accounts/google/simulado/autorizar/"
COOKIE = "sigp_google_simulado"
FRONTEND = "http://spa.example"
RETURN_URL = f"{FRONTEND}/retorno-google"


def identity(email: str, **extra: str) -> dict[str, str]:
    """Conta Google de mentira. O ``sub`` sai do e-mail, salvo se informado."""
    return {"email": email, "name": "Maria do Google", **extra}


def query(url: str) -> dict[str, str]:
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


@override_settings(
    GOOGLE_OAUTH_SIMULATED=True,
    FRONTEND_BASE_URL=FRONTEND,
    HEADLESS_FRONTEND_URLS={"socialaccount_login_error": RETURN_URL},
)
class GoogleTestCase(TestCase):
    """Sem rede: qualquer requisição HTTP de verdade derruba o teste."""

    def setUp(self) -> None:
        patcher = mock.patch(
            "requests.adapters.HTTPAdapter.send",
            side_effect=AssertionError("o teste tentou usar a rede"),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(
        self, process: str = "login", callback_url: str = "/retorno-google", client: Any = None
    ) -> str:
        """Envia o formulário da SPA e devolve a URL de autorização."""
        data = {"provider": "google", "process": process, "callback_url": callback_url}
        response = (client or self.client).post(REDIRECT_URL, data)
        self.assertEqual(response.status_code, 302, response.content)
        return str(response["Location"])

    def finish(self, authorize_url: str, who: dict[str, str], client: Any = None) -> str:
        """Vai ao "Google" como ``who``, volta pelo callback e devolve o destino."""
        client = client or self.client
        client.cookies[COOKIE] = urlencode(who)
        back = client.get(authorize_url)
        self.assertEqual(back.status_code, 302, back.content)
        done = client.get(back["Location"])
        self.assertEqual(done.status_code, 302, done.content)
        return str(done["Location"])

    def google(
        self,
        who: dict[str, str],
        process: str = "login",
        callback_url: str = "/retorno-google",
        client: Any = None,
    ) -> str:
        """Fluxo completo: formulário, "Google" e callback."""
        return self.finish(self.start(process, callback_url, client), who, client)

    def session_data(self, client: Any = None) -> dict[str, Any]:
        return dict((client or self.client).get("/api/v1/auth/session/").json())

    def current_code(self, client: Any = None) -> str | None:
        user = self.session_data(client)["user"]
        return user["code"] if user else None

    def sign_up_with_google(self, email: str) -> User:
        """Cria a conta pelo Google; o cliente fica logado nela."""
        self.assertEqual(self.google(identity(email)), "/retorno-google")
        return User.objects.get(email=email)
