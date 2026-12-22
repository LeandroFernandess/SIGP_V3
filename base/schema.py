"""Extensões do drf-spectacular."""

from typing import Any

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SessionScheme(OpenApiAuthenticationExtension):  # type: ignore[no-untyped-call]  # sem tipos
    """Documenta a autenticação por cookie de sessão."""

    target_class = "base.authentication.SessionAuthentication"
    name = "cookieAuth"

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:
        """Retorna a definição OpenAPI do cookie de sessão."""
        return {"type": "apiKey", "in": "cookie", "name": "sessionid"}
