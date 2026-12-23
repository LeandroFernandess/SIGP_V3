"""Google de mentira, para testes e E2E (``GOOGLE_OAUTH_SIMULATED=true``).

O fluxo é o real do allauth; só o lado do Google muda: a página de autorização é
uma view local e as chamadas de token e ``userinfo`` são respondidas em memória,
sem rede. Quem "é" a pessoa vem do cookie :data:`IDENTITY_COOKIE`, no formato de
query string: ``email``, ``name``, ``given_name``, ``family_name``, ``sub``,
``verified``, ``auth_time`` e ``error``.
"""

import base64
import hashlib
import json
from typing import Any, Self
from urllib.parse import parse_qsl, urlencode

from django.conf import settings
from django.core import signing
from django.http import (
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseNotAllowed,
    HttpResponseRedirect,
)
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

IDENTITY_COOKIE = "sigp_google_simulado"
DEFAULT_EMAIL = "pessoa.simulada@example.com"
_SALT = "accounts.google_simulator"
_CODE_MAX_AGE = 300


# Não altera nada. Sem a isenção, o CSRF responderia 403 antes do 404.
@csrf_exempt
def authorize(request: HttpRequest) -> HttpResponse:
    """No lugar da tela do Google: volta na hora para o callback."""
    # Desligado, a rota não existe, qualquer que seja o método.
    if not settings.GOOGLE_OAUTH_SIMULATED:
        raise Http404
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    cookie = request.COOKIES.get(IDENTITY_COOKIE, "")
    identity = dict(parse_qsl(cookie, keep_blank_values=True))
    params = {"state": request.GET.get("state", "")}
    if error := identity.get("error"):
        params["error"] = error
    else:
        identity.setdefault("email", DEFAULT_EMAIL)
        identity["code_challenge"] = request.GET.get("code_challenge", "")
        params["code"] = signing.dumps(identity, salt=_SALT)
    # O destino é sempre o callback local, qualquer que seja o redirect_uri pedido.
    return HttpResponseRedirect(f"{reverse('google_callback')}?{urlencode(params)}")


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def _unsigned_jwt(claims: dict[str, Any]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"e30.{body}."


def _profile(identity: dict[str, str]) -> dict[str, Any]:
    email = identity["email"]
    return {
        "id": identity.get("sub") or hashlib.sha256(email.lower().encode()).hexdigest()[:21],
        "email": email,
        "verified_email": identity.get("verified", "true") == "true",
        "name": identity.get("name", "Pessoa Simulada"),
        "given_name": identity.get("given_name", ""),
        "family_name": identity.get("family_name", ""),
    }


class SimulatedResponse:
    """O pouco de ``requests.Response`` que o allauth lê."""

    def __init__(self, status_code: int, body: dict[str, Any]) -> None:
        """Guarda o corpo como JSON."""
        self.status_code = status_code
        self.ok = status_code < 400
        self.headers = {"content-type": "application/json"}
        self.text = json.dumps(body)
        self.content = self.text.encode()

    def json(self) -> Any:
        """Corpo decodificado."""
        return json.loads(self.text)


class SimulatedGoogleSession:
    """Responde como os endpoints de token e ``userinfo`` do Google."""

    def __enter__(self) -> Self:
        """Usada como ``requests.Session``."""
        return self

    def __exit__(self, *args: object) -> None:
        """Nada a fechar."""

    def request(
        self, method: str, url: str, data: dict[str, str] | None = None, **kwargs: Any
    ) -> SimulatedResponse:
        """Troca o código pelo token, conferindo o PKCE como o Google faria."""
        try:
            identity = signing.loads((data or {})["code"], salt=_SALT, max_age=_CODE_MAX_AGE)
        except KeyError, signing.BadSignature:
            return SimulatedResponse(400, {"error": "invalid_grant"})
        if identity.pop("code_challenge") != _challenge((data or {}).get("code_verifier", "")):
            return SimulatedResponse(400, {"error": "invalid_grant"})
        body: dict[str, Any] = {
            "access_token": signing.dumps(identity, salt=_SALT),
            "expires_in": 3599,
            "token_type": "Bearer",
        }
        if auth_time := identity.get("auth_time"):
            body["id_token"] = _unsigned_jwt({"auth_time": int(auth_time)})
        return SimulatedResponse(200, body)

    def get(self, url: str, headers: dict[str, str] | None = None) -> SimulatedResponse:
        """Devolve o perfil do token."""
        token = (headers or {}).get("Authorization", "").removeprefix("Bearer ")
        try:
            identity = signing.loads(token, salt=_SALT, max_age=_CODE_MAX_AGE)
        except signing.BadSignature:
            return SimulatedResponse(401, {"error": "invalid_token"})
        return SimulatedResponse(200, _profile(identity))
