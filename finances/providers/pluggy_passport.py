"""Cliente HTTP do Pluggy Passport (PRD §15.11 e RNF15).

``POST /auth`` devolve uma ``apiKey`` de 2 h, que vive só na memória do processo. As
leituras têm tempo limite, uma nova tentativa em falha temporária e nova autenticação em
401; HTTP 423 é limite operacional e não se repete. Nada do que passa por aqui é escrito
em log.

A leitura devolve só o que ``finances.providers.records`` deixa passar.
"""

import logging
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, TypeVar
from urllib.parse import parse_qsl, urlsplit

import requests
from django.conf import settings

from finances.providers import records
from finances.providers.errors import (
    ProviderAuthError,
    ProviderBadResponse,
    ProviderError,
    ProviderRateLimited,
    ProviderTimeout,
    ProviderUnavailable,
)
from finances.providers.records import (
    AccountData,
    BillData,
    InvestmentData,
    LoanData,
    Redactor,
    TransactionData,
)

__all__ = [
    "AccountData",
    "BillData",
    "InvestmentData",
    "LoanData",
    "PluggyClient",
    "ProviderAuthError",
    "ProviderBadResponse",
    "ProviderError",
    "ProviderRateLimited",
    "ProviderTimeout",
    "ProviderUnavailable",
    "Snapshot",
    "TransactionData",
    "get_client",
]

BASE_URL = "https://api.pluggy.ai"
#: (conexão, leitura), em segundos.
TIMEOUT = (5.0, 30.0)
#: Tentativas em falha de rede, tempo limite, 429 e 5xx.
MAX_ATTEMPTS = 2
BACKOFF_SECONDS = 0.5
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
#: Validade da ``apiKey`` e folga para renovar antes dela vencer.
KEY_LIFETIME = 2 * 60 * 60
RENEW_MARGIN = 5 * 60
#: Teto de páginas de um extrato; passar dele é resposta inesperada, não corte silencioso.
MAX_PAGES = 200
TRANSACTIONS_PATH = "/v2/transactions"
#: O que ``/investments`` e ``/loans`` devolvem, antes de virar espelho.
_Position = TypeVar("_Position", InvestmentData, LoanData)
#: Registros por página em ``/investments`` e ``/loans``.
POSITIONS_PAGE_SIZE = 100

Transport = Callable[..., requests.Response]


class _HideProviderUrls(logging.Filter):
    """O urllib3 escreve o caminho e a query de cada chamada, e lá vai o ``itemId``."""

    def __init__(self, host: str) -> None:
        super().__init__()
        self.host = host

    def filter(self, record: logging.LogRecord) -> bool:
        return not (isinstance(record.args, tuple) and self.host in record.args)


def _hide_urls_of(host: str) -> None:
    logger = logging.getLogger("urllib3.connectionpool")
    if not any(isinstance(f, _HideProviderUrls) and f.host == host for f in logger.filters):
        logger.addFilter(_HideProviderUrls(host))


@dataclass(frozen=True)
class Snapshot:
    """Tudo o que uma sincronização leu, antes de gravar qualquer coisa."""

    accounts: tuple[AccountData, ...]
    transactions: Mapping[str, tuple[TransactionData, ...]]
    bills: Mapping[str, tuple[BillData, ...]]
    investments: tuple[InvestmentData, ...]
    loans: tuple[LoanData, ...]


class PluggyClient:
    """Um acesso do Passport. Pode ser usado por várias threads."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        *,
        base_url: str = BASE_URL,
        transport: Transport | None = None,
        timeout: tuple[float, float] = TIMEOUT,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Nada é pedido ao provedor até a primeira leitura."""
        self._credentials = {"clientId": client_id, "clientSecret": client_secret}
        self._base_url = base_url.rstrip("/")
        self._transport = transport
        self._timeout = timeout
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._api_key = ""
        self._expires_at = 0.0
        _hide_urls_of(urlsplit(self._base_url).hostname or "")

    def fetch_accounts(self, item_id: str) -> tuple[tuple[AccountData, ...], Redactor]:
        """As contas e o filtro de texto com os nomes dos titulares delas."""
        rows = records.items(self._get("/accounts", {"itemId": item_id}))
        redact = Redactor(records.holder_names(rows))
        return tuple(records.account(row, redact) for row in rows), redact

    def fetch_transactions(self, account_id: str, redact: Redactor) -> tuple[TransactionData, ...]:
        """O extrato inteiro da conta, seguindo o cursor ``next``."""
        params = {"accountId": account_id}
        found: dict[str, TransactionData] = {}
        for _ in range(MAX_PAGES):
            payload = self._get(TRANSACTIONS_PATH, params)
            if not isinstance(payload, Mapping):
                raise ProviderBadResponse
            rows = records.items(payload)
            for row in rows:
                item = records.transaction(row, redact)
                # O provedor repete lançamentos; vale a última versão.
                found[item.provider_id] = item
            following = payload.get("next")
            if not rows or not following:
                return tuple(found.values())
            params = _next_page(following, account_id)
        raise ProviderBadResponse

    def fetch_bills(self, account_id: str) -> tuple[BillData, ...]:
        """As faturas fechadas de um cartão."""
        rows = records.items(self._get("/bills", {"accountId": account_id}))
        return tuple(records.bill(row) for row in rows)

    def fetch_investments(
        self, item_id: str, redact: Redactor | None = None
    ) -> tuple[InvestmentData, ...]:
        """Todas as posições do item, de todas as páginas."""
        items, _ = self._positions(
            "/investments", item_id, records.investment, redact or Redactor()
        )
        return items

    def fetch_loans(self, item_id: str, redact: Redactor | None = None) -> tuple[LoanData, ...]:
        """Todos os contratos de crédito do item, de todas as páginas."""
        items, _ = self._positions("/loans", item_id, records.loan, redact or Redactor())
        return items

    def _positions(
        self,
        path: str,
        item_id: str,
        build: Callable[[Mapping[str, Any], Redactor], _Position],
        redact: Redactor,
    ) -> tuple[tuple[_Position, ...], Redactor]:
        """As posições de todas as páginas e o filtro com os nomes de titular delas."""
        rows = self._pages(path, item_id)
        redact = redact.also(records.holder_names(rows))
        found = {item.provider_id: item for item in (build(row, redact) for row in rows)}
        return tuple(found.values()), redact

    def _pages(self, path: str, item_id: str) -> list[Mapping[str, Any]]:
        """Os registros de uma lista paginada por ``page`` e ``totalPages``."""
        rows: list[Mapping[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            params = {"itemId": item_id, "pageSize": str(POSITIONS_PAGE_SIZE), "page": str(page)}
            payload = self._get(path, params)
            if not isinstance(payload, Mapping):
                raise ProviderBadResponse
            total = payload.get("totalPages")
            # ``bool`` é ``int``: daí ``type``.
            if payload.get("page") != page or type(total) is not int or not 0 <= total <= MAX_PAGES:
                raise ProviderBadResponse
            rows += records.items(payload)
            if page >= total:
                return rows
        raise AssertionError  # pragma: no cover - ``total`` não passa de ``MAX_PAGES``

    def fetch_snapshot(self, item_id: str) -> Snapshot:
        """Contas, extratos, faturas, posições e contratos. Falha interrompe tudo."""
        accounts, redact = self.fetch_accounts(item_id)
        transactions = {}
        bills = {}
        for item in accounts:
            transactions[item.provider_id] = self.fetch_transactions(item.provider_id, redact)
            if item.account_type == "CREDIT":
                bills[item.provider_id] = self.fetch_bills(item.provider_id)
        investments, redact = self._positions("/investments", item_id, records.investment, redact)
        loans, _ = self._positions("/loans", item_id, records.loan, redact)
        return Snapshot(accounts, transactions, bills, investments, loans)

    def _key(self, *, stale: str = "") -> str:
        """Devolve a ``apiKey`` em memória; ``stale`` é a que acabou de ser recusada."""
        with self._lock:
            now = self._clock()
            if not self._api_key or now >= self._expires_at or self._api_key == stale:
                self._api_key = self._authenticate()
                self._expires_at = now + KEY_LIFETIME - RENEW_MARGIN
            return self._api_key

    def _authenticate(self) -> str:
        payload = self._body(self._send("POST", "/auth", json=self._credentials))
        key = payload.get("apiKey") if isinstance(payload, Mapping) else None
        if not isinstance(key, str) or not key:
            raise ProviderBadResponse
        return key

    def _get(self, path: str, params: dict[str, str]) -> Any:
        """Uma leitura, autenticando de novo uma vez se a chave for recusada."""
        key = self._key()
        response = self._send("GET", path, params=params, headers={"X-API-KEY": key})
        if response.status_code == 401:
            key = self._key(stale=key)
            response = self._send("GET", path, params=params, headers={"X-API-KEY": key})
        return self._body(response)

    def _send(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        """Envia com tempo limite e repete o que é temporário."""
        send = self._transport or requests.request
        for attempt in range(1, MAX_ATTEMPTS + 1):
            last = attempt == MAX_ATTEMPTS
            # ``from None``: a exceção do ``requests`` carrega a URL com a query.
            try:
                # Sem seguir redirecionamento, que levaria a chave para outro endereço.
                response = send(
                    method,
                    self._base_url + path,
                    timeout=self._timeout,
                    allow_redirects=False,
                    **kwargs,
                )
            except requests.Timeout:
                if last:
                    raise ProviderTimeout from None
            except requests.RequestException:
                if last:
                    raise ProviderUnavailable from None
            else:
                if response.status_code not in RETRY_STATUSES:
                    return response
                if last:
                    raise ProviderUnavailable
            self._sleep(BACKOFF_SECONDS * attempt)
        raise AssertionError  # pragma: no cover - o laço sempre sai antes

    @staticmethod
    def _body(response: requests.Response) -> Any:
        """O JSON de uma resposta 2xx; o resto vira a falha correspondente."""
        status = response.status_code
        if status == 423:
            raise ProviderRateLimited
        if status in (401, 403):
            raise ProviderAuthError
        if not 200 <= status < 300:
            raise ProviderError
        try:
            return response.json()
        except ValueError:
            raise ProviderBadResponse from None


def _next_page(following: Any, account_id: str) -> dict[str, str]:
    """Os parâmetros da página seguinte.

    ``next`` pode ser um cursor opaco ou um endereço; do endereço só se aproveitam o
    caminho e a query, sempre contra a base configurada. A conta é sempre a pedida: um
    ``next`` de outra conta é recusado.
    """
    if not isinstance(following, str):
        raise ProviderBadResponse
    address = following.startswith(("http://", "https://", "/v2/", "v2/", "?"))
    if not address or "?" not in following:
        return {"accountId": account_id, "cursor": following}
    parts = urlsplit(following)
    if parts.path and parts.path.strip("/") != TRANSACTIONS_PATH.strip("/"):
        raise ProviderBadResponse
    query = parse_qsl(parts.query)
    if any(name == "accountId" and value != account_id for name, value in query):
        raise ProviderBadResponse
    return {**dict(query), "accountId": account_id}


_clients: dict[tuple[str, str, bool], PluggyClient] = {}
_clients_lock = threading.Lock()


def get_client() -> PluggyClient:
    """O cliente do processo para as credenciais atuais, que guarda a ``apiKey``."""
    simulated = settings.PLUGGY_SIMULATED
    key = (settings.PLUGGY_CLIENT_ID, settings.PLUGGY_CLIENT_SECRET, simulated)
    with _clients_lock:
        if key not in _clients:
            transport = None
            if simulated:
                from finances.providers.pluggy_simulator import SimulatedPluggy

                transport = SimulatedPluggy().request
            _clients[key] = PluggyClient(key[0], key[1], transport=transport)
        return _clients[key]
