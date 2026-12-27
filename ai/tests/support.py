"""Base dos testes de IA: configuração fixa, sem rede, e respostas HTTP falsas."""

from typing import Any

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from ai.models import AIModelOption
from base.tests.utils import make_user

#: Nada daqui existe: se um teste escapar do simulador, a chamada falha na hora. O ``.env``
#: da máquina não entra.
AI_SETTINGS: dict[str, Any] = {
    "AI_ENABLED": True,
    "HEALTH_AI_ENABLED": True,
    "HERMES_SIMULATED": True,
    "HERMES_SHARED_GO_ENABLED": True,
    "HEALTH_AI_DAILY_LIMIT": 20,
    "HEALTH_AI_5H_LIMIT": 5,
    "HEALTH_AI_WEEKLY_LIMIT": 40,
    "AI_DAILY_MESSAGE_LIMIT": 100,
    "AI_5H_MESSAGE_LIMIT": 20,
    "AI_WEEKLY_MESSAGE_LIMIT": 300,
    "AI_TIMEOUT_SECONDS": 50,
    "HERMES_API_BASE_URL": "http://hermes.invalid:8642",
    "HERMES_API_KEY": "chave-do-container",
    "HERMES_PROVISION_URL": "http://provisioner.invalid:8643",
    "HERMES_PROVISION_KEY": "chave-do-provisionador",
    "HERMES_OWNER_API_BASE_URL": "http://dono.invalid:8642",
    "HERMES_OWNER_API_KEY": "chave-do-dono",
    "FINANCES_OWNER_CODE": "SIGP9999",
}


def make_person(email: str = "ana@example.com", **extra: Any) -> User:
    extra.setdefault("onboarding_completed_at", timezone.now())
    return make_user(email, **extra)


def consenting(email: str = "ana@example.com", **extra: Any) -> User:
    now = timezone.now()
    return make_person(email, ai_consented_at=now, health_ai_consented_at=now, **extra)


def make_model(key: str = "modelo-zen", **fields: Any) -> AIModelOption:
    fields.setdefault("label", key)
    fields.setdefault("accepts_pdf", True)
    fields.setdefault("accepts_image", True)
    fields.setdefault("zero_retention", True)
    return AIModelOption.objects.create(key=key, **fields)


class FakeResponse:
    """O que os clientes leem de um ``requests.Response``."""

    def __init__(self, status_code: int = 200, body: Any = None) -> None:
        self.status_code = status_code
        self.body = body

    def json(self) -> Any:
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


class FakeTransport:
    """``requests.Session.request`` sem rede: responde na ordem e guarda os pedidos."""

    def __init__(self, *responses: FakeResponse | Exception) -> None:
        self.responses = list(responses)
        self.requests: list[dict[str, Any]] = []

    def __call__(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        self.requests.append({"method": method, "url": url, **kwargs})
        response = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(response, Exception):
            raise response
        return response


@override_settings(**AI_SETTINGS)
class AITestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person()
        self.api = APIClient()
        self.api.force_authenticate(self.user)
