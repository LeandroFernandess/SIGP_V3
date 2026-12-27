"""Cliente do servidor de API do Hermes, no formato OpenAI (PRD §15.10).

Fatos do servidor que o código usa: ``/v1/*`` exige ``Authorization: Bearer``; a falha do
modelo chega como HTTP 200 com ``finish_reason`` ``error``/``cancelled`` e
``hermes.failed``; não há ``response_format``. Nada do que passa por aqui é escrito em log.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import requests

from ai.providers import errors

#: Tempo para abrir a conexão, em segundos; a leitura tem o limite de quem chama.
CONNECT_TIMEOUT = 5
#: Para as consultas que não chamam o modelo.
CAPABILITY_TIMEOUT = 10
#: Potências de raciocínio liberadas aos usuários e a padrão (D-43): sem mínima, extra
#: alta nem máxima.
REASONING_EFFORTS = ("low", "medium", "high")
DEFAULT_REASONING_EFFORT = "medium"
_FAILED_REASONS = frozenset({"error", "cancelled"})

Transport = Callable[..., Any]


@dataclass(frozen=True)
class ChatResult:
    """A resposta do modelo e o que ela custou."""

    content: str
    tokens_in: int
    tokens_out: int


def default_transport() -> Transport:
    """Uma sessão sem as variáveis de proxy do ambiente: o destino é interno."""
    session = requests.Session()
    session.trust_env = False
    return session.request


def _count(usage: object, name: str) -> int:
    value = usage.get(name) if isinstance(usage, Mapping) else None
    # ``bool`` é ``int``: daí ``type``. Contagem absurda não vai para o banco.
    return value if type(value) is int and 0 <= value < 2**31 else 0


class HermesClient:
    """Um destino (Hermes do autor ou um perfil do container) e a chave dele."""

    def __init__(self, base_url: str, api_key: str, *, transport: Transport | None = None) -> None:
        """Nada é pedido até a primeira chamada."""
        self._base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
        self._transport = transport or default_transport()

    def chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        model: str,
        timeout: float,
        *,
        reasoning_effort: str | None = None,
    ) -> ChatResult:
        """Uma chamada a ``/v1/chat/completions``, sem streaming.

        ``reasoning_effort`` vai em ``model_options.reasoning``; sem ele, vale a potência do
        perfil no Hermes. Só as potências liberadas (``REASONING_EFFORTS``) são aceitas.

        Raises:
            ValueError: potência fora das liberadas (erro de programação).
            AIError: sem conexão, tempo esgotado, recusa, falha do modelo ou resposta
                fora do formato.

        """
        payload: dict[str, Any] = {"model": model, "messages": list(messages), "stream": False}
        if reasoning_effort is not None:
            if reasoning_effort not in REASONING_EFFORTS:
                raise ValueError(f"Potência de raciocínio não liberada: {reasoning_effort}")
            payload["model_options"] = {"reasoning": {"enabled": True, "effort": reasoning_effort}}
        body = self._request("POST", "/v1/chat/completions", timeout, json=payload)
        if not isinstance(body, Mapping):
            raise errors.ProviderBadResponse
        usage = body.get("usage")
        tokens = (_count(usage, "prompt_tokens"), _count(usage, "completion_tokens"))
        choices = body.get("choices")
        choice = choices[0] if isinstance(choices, list) and choices else None
        report = body.get("hermes")
        failed = isinstance(report, Mapping) and bool(report.get("failed"))
        if failed or (
            isinstance(choice, Mapping) and choice.get("finish_reason") in _FAILED_REASONS
        ):
            raise errors.ProviderFailed(*tokens)
        message = choice.get("message") if isinstance(choice, Mapping) else None
        content = message.get("content") if isinstance(message, Mapping) else None
        if not isinstance(content, str):
            raise errors.ProviderBadResponse(*tokens)
        return ChatResult(content, *tokens)

    def enabled_toolsets(self) -> list[str]:
        """Os conjuntos de ferramentas ligados no destino. Vazio é o esperado.

        Um formato desconhecido é erro, nunca "nenhuma ferramenta".
        """
        body = self._request("GET", "/v1/toolsets", CAPABILITY_TIMEOUT)
        if isinstance(body, Mapping):
            enabled = body.get("enabled")
            if isinstance(enabled, list) and all(isinstance(name, str) for name in enabled):
                return list(enabled)
        items = _items(body, "toolsets")
        if not all(type(item.get("enabled")) is bool for item in items):
            raise errors.ProviderBadResponse
        return [str(item.get("name")) for item in items if item["enabled"]]

    def skills(self) -> list[str]:
        """Os nomes das skills listadas pelo destino."""
        body = self._request("GET", "/v1/skills", CAPABILITY_TIMEOUT)
        return [str(item.get("name")) for item in _items(body, "skills")]

    def _request(self, method: str, path: str, timeout: float, **kwargs: Any) -> Any:
        try:
            response = self._transport(
                method,
                f"{self._base_url}{path}",
                headers=self._headers,
                timeout=(CONNECT_TIMEOUT, timeout),
                allow_redirects=False,
                **kwargs,
            )
        # A ordem importa: ``ConnectTimeout`` é também um ``Timeout``.
        except requests.ConnectionError:
            raise errors.ProviderUnavailable from None
        except requests.Timeout:
            raise errors.ProviderTimeout from None
        except requests.RequestException:
            raise errors.ProviderUnavailable from None
        if response.status_code != 200:
            raise errors.ProviderRejected
        try:
            return response.json()
        except ValueError, RecursionError:
            raise errors.ProviderBadResponse from None


def _items(body: object, key: str) -> list[Mapping[str, Any]]:
    """Lê a lista da resposta, solta ou sob ``data`` (ou ``key``)."""
    if isinstance(body, Mapping):
        body = body.get("data", body.get(key))
    if not isinstance(body, list) or not all(isinstance(item, Mapping) for item in body):
        raise errors.ProviderBadResponse
    return body
