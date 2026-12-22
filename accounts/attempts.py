"""Limite de tentativas no ``DatabaseCache`` (RF01.4, PRD §15.1).

Cada tentativa é contada **antes** de ser processada, sob ``pg_advisory_xact_lock``:
uma rajada em paralelo não passa do limite. Quem tem sucesso devolve a contagem.
"""

import hashlib
import time
from dataclasses import dataclass
from typing import TypedDict, cast

from django.core.cache import cache
from django.db import connection, transaction
from django.http import HttpRequest
from rest_framework.exceptions import APIException
from rest_framework.request import Request
from rest_framework.throttling import BaseThrottle

# Valores do PRD RF01.4, marcados lá como [A VALIDAR].
MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60
BLOCK_SECONDS = 15 * 60


class TooManyAttempts(APIException):
    """Bloqueio temporário."""

    status_code = 429
    default_code = "too_many_attempts"
    default_detail = "Muitas tentativas. Aguarde 15 minutos e tente novamente."


class _Counter(TypedDict):
    hits: list[float]
    blocked_until: float


def _key(scope: str, kind: str, value: str) -> str:
    # O que a pessoa digitou não vira chave legível no banco.
    digest = hashlib.sha256(value.encode()).hexdigest()
    return f"attempts:{scope}:{kind}:{digest}"


def _lock(keys: list[str]) -> None:
    """Trava as chaves até o fim da transação, sempre na mesma ordem."""
    with connection.cursor() as cursor:
        for key in sorted(keys):
            cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", [key])


def _load(key: str, now: float) -> _Counter:
    stored: _Counter | None = cache.get(key)
    counter: _Counter = stored or {"hits": [], "blocked_until": 0.0}
    counter["hits"] = [hit for hit in counter["hits"] if hit > now - WINDOW_SECONDS]
    return counter


def _store(key: str, counter: _Counter) -> None:
    cache.set(key, counter, timeout=max(WINDOW_SECONDS, BLOCK_SECONDS))


@dataclass(frozen=True)
class Attempt:
    """Tentativa em andamento. Termine com ``commit`` (conta) ou ``release``."""

    identifier_key: str
    address_key: str
    started_at: float

    def commit(self) -> None:
        """Mantém a contagem (falha) e bloqueia ao atingir o limite."""
        now = time.time()
        keys = [self.identifier_key, self.address_key]
        with transaction.atomic():
            _lock(keys)
            for key in keys:
                counter = _load(key, now)
                if len(counter["hits"]) >= MAX_FAILURES:
                    counter["blocked_until"] = now + BLOCK_SECONDS
                    _store(key, counter)

    def release(self) -> None:
        """Sucesso: zera o identificador e devolve só esta tentativa ao endereço."""
        now = time.time()
        with transaction.atomic():
            _lock([self.identifier_key, self.address_key])
            cache.delete(self.identifier_key)
            counter = _load(self.address_key, now)
            if self.started_at in counter["hits"]:
                counter["hits"].remove(self.started_at)
                _store(self.address_key, counter)


def client_ip(request: HttpRequest) -> str:
    """Endereço do cliente, pela regra do DRF.

    Com ``NUM_PROXIES = 0`` é o ``REMOTE_ADDR``; o ``X-Forwarded-For`` só vale
    quando há proxies declarados, porque o cliente o escreve como quiser.
    """
    # A regra do DRF só lê ``headers`` e ``META``, que o HttpRequest já tem.
    return str(BaseThrottle().get_ident(cast(Request, request)) or "")


def start_attempt(scope: str, *, identifier: str, ip: str) -> Attempt:
    """Reserva uma tentativa para o identificador e o endereço.

    Args:
        scope: contador independente, ex.: ``login`` ou ``reset``.
        identifier: código ou e-mail já normalizado.
        ip: endereço do cliente.

    Raises:
        TooManyAttempts: identificador ou endereço bloqueado.

    """
    now = time.time()
    attempt = Attempt(_key(scope, "id", identifier), _key(scope, "ip", ip), now)
    keys = [attempt.identifier_key, attempt.address_key]
    with transaction.atomic():
        _lock(keys)
        counters = {key: _load(key, now) for key in keys}
        if any(
            counter["blocked_until"] > now or len(counter["hits"]) >= MAX_FAILURES
            for counter in counters.values()
        ):
            raise TooManyAttempts
        for key, counter in counters.items():
            counter["hits"].append(now)
            _store(key, counter)
    return attempt
