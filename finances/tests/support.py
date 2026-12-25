"""Peças comuns aos testes de Finanças: o dono, a configuração e a Pluggy falsa.

Nenhum teste fala com a rede: a classe base troca ``requests`` por algo que falha, e
quem precisa do provedor instala uma :class:`FakePluggy`.
"""

import json
from typing import Any
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

import requests
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections

CLIENT_ID = "client-id-de-teste"
CLIENT_SECRET = "segredo-do-cliente-de-teste"
ITEM_ID = "item-de-teste-0000"

CREDENTIALS = {
    "PLUGGY_CLIENT_ID": CLIENT_ID,
    "PLUGGY_CLIENT_SECRET": CLIENT_SECRET,
    "PLUGGY_ITEM_ID": ITEM_ID,
    "PLUGGY_SIMULATED": False,
}


def onboarded(email: str, **extra: Any) -> User:
    return make_user(email, onboarding_completed_at=timezone.now(), **extra)


def make_owner(email: str = "dono@example.com", **extra: Any) -> User:
    """Superusuário com o onboarding concluído; o código vem da sequence."""
    extra.setdefault("is_superuser", True)
    extra.setdefault("is_staff", True)
    return onboarded(email, **extra)


def response(status: int = 200, body: Any = None, *, raw: str | None = None) -> requests.Response:
    """Um ``requests.Response`` de verdade, sem rede."""
    result = requests.Response()
    result.status_code = status
    content = raw if raw is not None else json.dumps(body if body is not None else {})
    result._content = content.encode()
    result.headers["content-type"] = "application/json"
    return result


class FakePluggy:
    """Responde como a API da Pluggy e anota o que foi pedido.

    ``accounts``, ``transactions``, ``bills``, ``investments`` e ``loans`` são os payloads
    crus; ``fail`` enfileira
    falhas por caminho (um status, um corpo ou uma exceção).
    """

    def __init__(self) -> None:
        self.accounts: list[dict[str, Any]] = []
        self.transactions: dict[str, list[dict[str, Any]]] = {}
        self.bills: dict[str, list[dict[str, Any]]] = {}
        self.investments: list[dict[str, Any]] = []
        self.loans: list[dict[str, Any]] = []
        #: Menor que o pedido, para forçar várias páginas em /investments e /loans.
        self.positions_page_size = 500
        self.page_size = 500
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.keys_issued = 0
        self._failures: dict[str, list[Any]] = {}

    def fail(self, path: str, *outcomes: Any) -> None:
        """A cada chamada a ``path`` consome um resultado; ``None`` deixa passar."""
        self._failures.setdefault(path, []).extend(outcomes)

    def paths(self) -> list[str]:
        return [path for _, path, _ in self.calls]

    def request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        parts = urlsplit(url)
        params = dict(parse_qsl(parts.query))
        params.update(kwargs.get("params") or {})
        path = parts.path
        self.calls.append((method, path, {**kwargs, "url": url, "query": params}))
        if queue := self._failures.get(path):
            outcome = queue.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            if isinstance(outcome, int):
                return response(outcome, {"message": "detalhe interno do provedor"})
            if outcome is not None:
                return outcome
        if path == "/auth":
            self.keys_issued += 1
            return response(200, {"apiKey": f"chave-de-api-{self.keys_issued}"})
        if path == "/accounts":
            return response(200, self.accounts)
        if path == "/v2/transactions":
            return self._page(params)
        if path == "/bills":
            return response(200, {"results": self.bills.get(params["accountId"], [])})
        if path in ("/investments", "/loans"):
            rows = self.investments if path == "/investments" else self.loans
            return self._numbered_page(rows, params)
        return response(404)

    def _numbered_page(
        self, rows: list[dict[str, Any]], params: dict[str, Any]
    ) -> requests.Response:
        size = self.positions_page_size
        number = int(params.get("page", 1))
        pages = -(-len(rows) // size)
        results = rows[(number - 1) * size : number * size]
        return response(
            200, {"page": number, "total": len(rows), "totalPages": pages, "results": results}
        )

    def _page(self, params: dict[str, Any]) -> requests.Response:
        rows = self.transactions.get(params["accountId"], [])
        start = int(params.get("cursor", 0))
        end = start + self.page_size
        following = str(end) if end < len(rows) else None
        return response(200, {"results": rows[start:end], "next": following})


class NoNetworkMixin:
    """Qualquer chamada de rede não simulada derruba o teste."""

    def block_network(self: Any) -> None:
        patcher = mock.patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError("os testes não falam com a rede"),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def use_provider(self: Any, fake: FakePluggy) -> FakePluggy:
        patcher = mock.patch("finances.providers.pluggy_passport.requests.request", fake.request)
        patcher.start()
        self.addCleanup(patcher.stop)
        return fake


class FinancesTestCase(NoNetworkMixin, TestCase):
    """O dono com a seção ativa, outra pessoa e credenciais fictícias."""

    enable_section = True

    def setUp(self) -> None:
        self.block_network()
        cache.clear()
        self.owner = make_owner()
        self.other = onboarded("outra@example.com")
        self.enterContext(override_settings(FINANCES_OWNER_CODE=self.owner.code, **CREDENTIALS))
        if self.enable_section:
            sections.set_enabled_sections(self.owner, ["finances"])
        self.api = APIClient()
        self.api.force_authenticate(self.owner)
