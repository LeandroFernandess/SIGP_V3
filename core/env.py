"""Leitura das variáveis de ambiente, com suporte a Docker secrets (``NOME_FILE``)."""

import os
from pathlib import Path
from urllib.parse import quote


def env_value(name: str, default: str = "") -> str:
    """Retorna o valor de ``name``.

    Se ``NOME_FILE`` estiver definida, o conteúdo do arquivo tem prioridade sobre
    ``NOME`` (padrão dos Docker secrets). Valor vazio equivale a ausente.
    """
    file_path = os.environ.get(f"{name}_FILE")
    if file_path:
        return Path(file_path).read_text(encoding="utf-8").rstrip("\r\n")
    return os.environ.get(name) or default


def env_bool(name: str, default: bool) -> bool:
    """Lê um booleano (``true``, ``1``, ``yes`` ou ``on``)."""
    value = env_value(name)
    if not value:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    """Lê um número inteiro."""
    value = env_value(name)
    return int(value) if value else default


def env_list(name: str, default: str = "") -> list[str]:
    """Lê uma lista separada por vírgulas, ignorando itens vazios."""
    return [item.strip() for item in env_value(name, default).split(",") if item.strip()]


def database_url() -> str:
    """Retorna ``DATABASE_URL`` ou monta a URL a partir das partes ``POSTGRES_*``.

    Em produção a senha vem de ``POSTGRES_PASSWORD_FILE``, então a URL é montada
    aqui (PRD §14.5).
    """
    url = env_value("DATABASE_URL")
    if url:
        return url
    user = quote(env_value("POSTGRES_USER"), safe="")
    password = quote(env_value("POSTGRES_PASSWORD"), safe="")
    name = env_value("POSTGRES_DB")
    if not (user and password and name):
        return ""
    host = env_value("POSTGRES_HOST", "db")
    port = env_value("POSTGRES_PORT", "5432")
    return f"postgres://{user}:{password}@{host}:{port}/{name}"
