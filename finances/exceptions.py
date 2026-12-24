"""Recusas das Finanças que não vêm do provedor."""


class NotFinancesOwner(Exception):
    """Só o dono das Finanças sincroniza."""


class FinancesNotConfigured(Exception):
    """Faltam as credenciais do Pluggy Passport."""


class SyncInProgress(Exception):
    """Já há uma sincronização em andamento."""


class SyncFailed(Exception):
    """Erro do SIGP durante a sincronização. Leva só o nome da classe original.

    A mensagem de um erro do banco pode trazer a linha recusada, com descrição e valor,
    e acabaria no log.
    """
