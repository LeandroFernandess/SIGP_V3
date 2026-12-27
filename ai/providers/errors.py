"""Falhas do Hermes e do provisionador, com código estável e mensagem sem dados.

``billable`` diz se o pedido chegou ao modelo (e portanto conta no limite diário e pode
ter custo); ``tokens_*`` são o que a resposta informou, quando informou.
"""


class AIError(Exception):
    """Base das falhas do provedor."""

    code = "ai_provider_error"
    status = 502
    billable = False
    message = "O Hermes falhou."

    def __init__(self, tokens_in: int = 0, tokens_out: int = 0) -> None:
        """Usa sempre a mensagem da classe."""
        super().__init__(self.message)
        self.tokens_in = tokens_in
        self.tokens_out = tokens_out


class NotConfigured(AIError):
    """Falta endereço ou chave do destino."""

    code = "ai_not_configured"
    status = 503
    message = "O destino da IA não está configurado no servidor."


class SharedGoDisabled(AIError):
    """O plano Go pessoal do autor não pode ser usado por outros usuários (D-44)."""

    code = "ai_shared_go_disabled"
    status = 503
    message = "O compartilhamento do plano Go com outros usuários está desligado."


class ProviderUnavailable(AIError):
    """Não houve conexão."""

    code = "ai_provider_unavailable"
    message = "Não foi possível falar com o Hermes."


class ProviderTimeout(AIError):
    """O modelo demorou mais que o tempo limite."""

    code = "ai_provider_timeout"
    status = 504
    billable = True
    message = "O Hermes demorou mais que o tempo limite."


class ProviderRejected(AIError):
    """HTTP diferente de 200."""

    code = "ai_provider_rejected"
    message = "O Hermes recusou o pedido."


class ProviderFailed(AIError):
    """HTTP 200 com o modelo falhando (``finish_reason`` de erro ou ``hermes.failed``)."""

    code = "ai_provider_failed"
    billable = True
    message = "O modelo falhou ou recusou o pedido."


class ProviderBadResponse(AIError):
    """A resposta não está no formato esperado."""

    code = "ai_bad_response"
    billable = True
    message = "O Hermes devolveu uma resposta inesperada."
