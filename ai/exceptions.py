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


class AIDisabled(APIException):
    """Aceite de um recurso desligado no servidor. Revogar continua valendo."""

    status_code = 400
    default_code = "ai_disabled"
    default_detail = "Este recurso de IA está desligado no momento; não há o que aceitar."


class DailyLimitReached(APIException):
    """O limite do dia acabou (CA-10.14)."""

    status_code = 429
    default_code = "ai_daily_limit"
    default_detail = "Você atingiu o limite de leituras por IA de hoje."


class FiveHourLimitReached(APIException):
    """O limite da janela de 5 horas acabou (D-44)."""

    status_code = 429
    default_code = "ai_five_hour_limit"
    default_detail = "Você atingiu o limite de chamadas por IA do período de 5 horas."


class WeeklyLimitReached(APIException):
    """O limite semanal (de segunda a segunda, em UTC) acabou (D-44)."""

    status_code = 429
    default_code = "ai_weekly_limit"
    default_detail = "Você atingiu o limite semanal de chamadas por IA."


class SharedGoDisabled(APIException):
    """O uso do plano Go pessoal do autor por outros usuários está desligado (D-44).

    A ToS do OpenCode (2026-11-25) proíbe fazer os Serviços ou a chave disponíveis a
    terceiros; sem um provedor próprio, os usuários não têm IA.
    """

    status_code = 503
    default_code = "ai_shared_go_disabled"
    default_detail = (
        "O uso da IA por outros usuários está desligado até a configuração do provedor "
        "ser revista; digite os valores manualmente."
    )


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


class ReportUnreadable(APIException):
    """O arquivo não pôde ser preparado para o modelo (protegido por senha ou corrompido)."""

    status_code = 422
    default_code = "ai_report_unreadable"
    default_detail = READ_FAILED_MESSAGE


class AINotConfigured(APIException):
    """Falta o endereço ou a chave do Hermes (ou do provisionador)."""

    status_code = 503
    default_code = "ai_not_configured"
    default_detail = "A leitura por IA não está configurada; digite os valores manualmente."


class UnsafeProfile(APIException):
    """O Hermes de destino tem ferramenta ligada: o laudo não vai para lá (§15.10)."""

    status_code = 503
    default_code = "ai_profile_unsafe"
    default_detail = (
        "A leitura por IA está bloqueada até a configuração do Hermes ser corrigida; "
        "digite os valores manualmente."
    )
