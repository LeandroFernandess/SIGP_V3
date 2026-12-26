"""Recusas da IA na API, no formato de erro do SIGP (PRD §11.2).

As mensagens são para a pessoa: nunca levam corpo de resposta, URL, chave ou conteúdo.
"""

from rest_framework.exceptions import APIException

#: O texto do PRD §15.9 para qualquer falha na leitura.
READ_FAILED_MESSAGE = "Não foi possível ler este laudo; digite os valores manualmente."


class ConsentRequired(APIException):
    """Faltam os consentimentos (CA-10.13): nada é enviado ao provedor."""

    status_code = 403
    default_code = "ai_consent_required"
    default_detail = "Aceite o envio do laudo para a IA antes de pedir a leitura."


class DailyLimitReached(APIException):
    """O limite do dia acabou (CA-10.14)."""

    status_code = 429
    default_code = "ai_daily_limit"
    default_detail = "Você atingiu o limite de leituras por IA de hoje."


class ModelUnavailable(APIException):
    """Nenhum modelo do catálogo serve para este pedido."""

    status_code = 503
    default_code = "ai_model_unavailable"
    default_detail = (
        "Não há um modelo de IA disponível para este laudo; digite os valores manualmente."
    )


class ReadFailed(APIException):
    """Falha na leitura, com o código e o status do que aconteceu."""

    status_code = 502
    default_code = "ai_provider_error"
    default_detail = READ_FAILED_MESSAGE

    def __init__(self, code: str, status_code: int = 502) -> None:
        """``code`` identifica a causa; a mensagem é sempre a mesma."""
        super().__init__(READ_FAILED_MESSAGE, code)
        self.status_code = status_code
