"""Falhas do provedor, com código estável e mensagem segura para a tela (RNF15).

As mensagens nunca levam corpo da resposta, cabeçalho, URL, chave, identificador de
conexão ou lançamento.
"""


class ProviderError(Exception):
    """O provedor recusou o pedido (4xx sem nova tentativa)."""

    code = "provider_error"
    message = "O provedor recusou o pedido. Nada foi apagado; tente novamente mais tarde."

    def __init__(self) -> None:
        """Usa sempre a mensagem da classe."""
        super().__init__(self.message)


class ProviderRateLimited(ProviderError):
    """HTTP 423: limite operacional. Não se repete."""

    code = "provider_rate_limited"
    message = (
        "O provedor atingiu um limite operacional (HTTP 423). Nada foi apagado; "
        "tente atualizar novamente mais tarde."
    )


class ProviderAuthError(ProviderError):
    """Credenciais ou consentimento recusados."""

    code = "provider_auth_error"
    message = (
        "O provedor recusou o acesso. Confira as credenciais do Pluggy Passport (o Client "
        "Secret expira em 180 dias) e o consentimento do banco. Nada foi apagado."
    )


class ProviderUnavailable(ProviderError):
    """Falha de rede ou erro temporário que persistiu."""

    code = "provider_unavailable"
    message = "O provedor está indisponível no momento. Nada foi apagado; tente mais tarde."


class ProviderTimeout(ProviderError):
    """Tempo limite de conexão ou leitura."""

    code = "provider_timeout"
    message = "O provedor demorou demais para responder. Nada foi apagado; tente novamente."


class ProviderBadResponse(ProviderError):
    """JSON inválido ou formato inesperado."""

    code = "provider_bad_response"
    message = "O provedor devolveu uma resposta inesperada. Nada foi apagado."


#: Mensagem de cada código gravado no estado da sincronização.
MESSAGES: dict[str, str] = {
    error.code: error.message
    for error in (
        ProviderError,
        ProviderRateLimited,
        ProviderAuthError,
        ProviderUnavailable,
        ProviderTimeout,
        ProviderBadResponse,
    )
}
