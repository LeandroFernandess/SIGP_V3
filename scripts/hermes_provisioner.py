"""Provisionador de perfis do Hermes dos usuários do SIGP (PRD §15.10.1).

Roda no container ``hermes-provisioner``, com o Python da imagem do Hermes e só a biblioteca
padrão. Faz duas coisas, com chave própria: cria (ou atualiza) e apaga perfis
``sigp-u-<uuid>``. O SIGP não ganha shell no container.

No agente default, o ouvinte compartilhado, faz duas coisas pelo ``hermes config set``:
tira as ferramentas (uma vez) e mantém as ``model_routes`` do catálogo, que só valem ali,
para todos os prefixos ``/p/<perfil>/``. Cada ``config set`` reinicia o adaptador da API, então
o que já foi aplicado fica num arquivo de estado no volume.

Cada perfil nasce sem ferramentas, sem skills e sem credenciais copiadas; a chave de API
dele é derivada da ``HERMES_API_KEY`` (o SIGP chega à mesma, sem guardá-la). Nenhuma chave,
cabeçalho ou corpo de pedido vai para o log: só o evento, o nome do perfil e o resultado.

A imagem do Hermes pode ter um Python mais antigo que o do SIGP: este arquivo é escrito
para o 3.11 (ver ``per-file-target-version`` no ``pyproject.toml``).
"""

from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

PORT = 8643
#: O CLI está no PATH da imagem.
CLI = "hermes"
CLI_TIMEOUT = 60
#: Folga para as rotas de um catálogo grande.
MAX_BODY = 256 * 1024
#: Um ``Content-Length`` maior que isto não é convertido em número.
MAX_LENGTH_DIGITS = 10
#: Segundos esperando o corpo de um pedido já recusado.
DISCARD_TIMEOUT = 1
MAX_ROUTES = 100
#: Loop de agente curto: cada volta é uma chamada paga ao modelo (§15.10.7).
MAX_TURNS = 6
#: O plano Go do autor é o provedor de todos os perfis (D-43).
GO_PROVIDER = "opencode-go"
#: Potência de raciocínio dos perfis: a média por padrão; a pessoa pode escolher alta (D-44).
REASONING_EFFORT = "medium"
REASONING_EFFORTS = ("low", "medium", "high")
DISABLED_PLUGINS = ["hermes-mobile-app-connector"]
#: O que foi aplicado no agente default, no volume de dados.
STATE_FILE = ".sigp-provisioner-state.json"
ROUTES_KEY = "platforms.api_server.extra.model_routes"
#: Endurecimento do agente default, caso alguém use a chave dele.
DEFAULT_HARDENING = (
    ("platform_toolsets.api_server", "[]"),
    ("agent.max_turns", str(MAX_TURNS)),
    ("plugins.disabled", json.dumps(DISABLED_PLUGINS)),
)
NAME_PATTERN = re.compile(r"sigp-u-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
MODEL_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}")
#: Segredos que o CLI do Hermes não precisa ver.
_HIDDEN_FROM_CLI = ("HERMES_PROVISION_KEY", "HERMES_API_KEY", "OPENCODE_GO_API_KEY")

Runner = Callable[..., "subprocess.CompletedProcess[str]"]


def _configured(value: str) -> str:
    """O valor, ou vazio se for o placeholder do arquivo de exemplo."""
    return "" if "<" in value else value


@dataclass(frozen=True)
class Settings:
    """O que o ambiente do container informa."""

    provision_key: str
    api_key: str
    data_dir: Path
    go_key: str
    default_model: str

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Settings:
        """Lê o ambiente; sem as duas chaves o serviço não sobe.

        Um ``<...>`` copiado do arquivo de exemplo não é chave: seria pública.

        ``SIGP_DEFAULT_MODEL`` vem do ``.env`` pelo Compose e ``HERMES_DEFAULT_MODEL`` do
        ``.env.hermes``: nomes diferentes porque ``environment`` vazio apagaria o ``env_file``.
        """
        provision_key = _configured(env.get("HERMES_PROVISION_KEY", ""))
        api_key = _configured(env.get("HERMES_API_KEY", ""))
        if not provision_key or not api_key:
            raise SystemExit("Defina HERMES_PROVISION_KEY e HERMES_API_KEY.")
        return cls(
            provision_key=provision_key,
            api_key=api_key,
            data_dir=Path(env.get("HERMES_HOME") or "/opt/data"),
            go_key=_configured(env.get("OPENCODE_GO_API_KEY", "").strip()),
            default_model=env.get("SIGP_DEFAULT_MODEL") or env.get("HERMES_DEFAULT_MODEL", ""),
        )


def valid_name(name: str) -> bool:
    """Só ``sigp-u-<uuid em minúsculas>``: o nome vira pasta, argumento e linha de log."""
    return NAME_PATTERN.fullmatch(name) is not None


def valid_model(value: object) -> bool:
    """Id de modelo ou apelido sem espaço, aspas nem quebra de linha."""
    return isinstance(value, str) and MODEL_PATTERN.fullmatch(value) is not None


def valid_routes(routes: object) -> bool:
    """``{apelido: {"model": <id>, "provider": "opencode-go"}}``, e nada além."""
    if not isinstance(routes, dict) or len(routes) > MAX_ROUTES:
        return False
    return all(
        valid_model(alias)
        and isinstance(route, dict)
        and set(route) == {"model", "provider"}
        and valid_model(route["model"])
        and route["provider"] == GO_PROVIDER
        for alias, route in routes.items()
    )


def profile_key(api_key: str, name: str) -> str:
    """``API_SERVER_KEY`` do perfil; igual a ``ai.providers.destinations.profile_key``."""
    return hmac.new(api_key.encode(), f"sigp-profile:{name}".encode(), hashlib.sha256).hexdigest()


def profile_config(model: str, reasoning_effort: str = REASONING_EFFORT) -> str:
    """O ``config.yaml`` do perfil: sem ferramentas, loop curto e potência escolhida (D-44).

    Escrito como JSON, que é YAML válido: assim não há dependência de uma biblioteca de YAML.
    """
    if reasoning_effort not in REASONING_EFFORTS:
        reasoning_effort = REASONING_EFFORT
    config: dict[str, Any] = {
        "_config_version": 61,
        "model": {"provider": GO_PROVIDER},
        "agent": {
            "max_turns": MAX_TURNS,
            "disabled_toolsets": ["mobile_device"],
            "reasoning_effort": reasoning_effort,
        },
        "platform_toolsets": {"api_server": []},
        "plugins": {"disabled": DISABLED_PLUGINS},
    }
    if model:
        config["model"] = {"default": model, "provider": GO_PROVIDER}
    return json.dumps(config, indent=2, sort_keys=True) + "\n"


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _write(path: Path, content: str) -> None:
    """Troca o arquivo de uma vez, legível só pelo dono; sem mudança, não toca."""
    if _read(path) == content:
        return
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".sigp-")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(content)
    os.replace(temporary, path)


def _merged_env(current: str, values: Mapping[str, str]) -> str:
    """As linhas do ``.env`` do perfil, com ``values`` no lugar das anteriores."""
    kept = [line for line in current.splitlines() if line.split("=", 1)[0].strip() not in values]
    return "\n".join([*kept, *(f"{name}={value}" for name, value in values.items())]) + "\n"


class Profiles:
    """Os perfis no volume do Hermes, criados e apagados pelo CLI dele."""

    def __init__(self, settings: Settings, run: Runner) -> None:
        """``run`` é ``subprocess.run`` (trocado nos testes)."""
        self.settings = settings
        self.run = run
        # Um por vez: dois pedidos do mesmo nome não correm o CLI juntos.
        self.lock = threading.Lock()

    def folder(self, name: str) -> Path:
        """Devolve a pasta do perfil no volume."""
        return self.settings.data_dir / "profiles" / name

    def _cli(self, *args: str) -> bool:
        env = {key: value for key, value in os.environ.items() if key not in _HIDDEN_FROM_CLI}
        env["HOME"] = str(self.settings.data_dir)
        try:
            result = self.run(
                [CLI, *args],
                env=env,
                capture_output=True,
                text=True,
                timeout=CLI_TIMEOUT,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            print(f"profile.cli_failed reason={type(error).__name__}", flush=True)
            return False
        return result.returncode == 0

    def _state(self) -> dict[str, Any]:
        """O que já foi aplicado no agente default; ilegível conta como nada."""
        try:
            state = json.loads(_read(self.settings.data_dir / STATE_FILE) or "{}")
        except (ValueError, RecursionError):
            return {}
        return state if isinstance(state, dict) else {}

    def _save_state(self, state: Mapping[str, Any]) -> None:
        _write(self.settings.data_dir / STATE_FILE, json.dumps(state, sort_keys=True) + "\n")

    def _configure_default(self, routes: Mapping[str, Any] | None) -> bool:
        """Endurece o agente default uma vez e mantém nele as rotas do catálogo.

        ``routes`` ``None`` não mexe nas rotas. O que falhar não entra no estado, e o
        próximo pedido tenta de novo.
        """
        state = self._state()
        if state.get("hardened") is not True:
            for key, value in DEFAULT_HARDENING:
                if not self._cli("config", "set", key, value):
                    return False
            state["hardened"] = True
            self._save_state(state)
        if routes is None:
            return True
        wanted = json.dumps(routes, sort_keys=True, separators=(",", ":"))
        if state.get("model_routes") != wanted:
            if not self._cli("config", "set", ROUTES_KEY, wanted):
                return False
            state["model_routes"] = wanted
            self._save_state(state)
        return True

    def ensure(
        self,
        name: str,
        model: str,
        routes: Mapping[str, Any] | None,
        reasoning_effort: str = REASONING_EFFORT,
    ) -> str:
        """Cria o perfil se faltar, grava configuração e chaves e acerta o agente default.

        Devolve o que fez com o perfil, ou ``failed``.
        """
        with self.lock:
            folder = self.folder(name)
            existed = folder.is_dir()
            flags = ("--no-skills", "--no-credentials")
            if not existed and not self._cli("profile", "create", name, *flags):
                return "failed"
            values = {"API_SERVER_KEY": profile_key(self.settings.api_key, name)}
            if self.settings.go_key:
                # Um perfil só lê a chave do modelo do próprio ``.env``.
                values["OPENCODE_GO_API_KEY"] = self.settings.go_key
            try:
                config = profile_config(model or self.settings.default_model, reasoning_effort)
                _write(folder / "config.yaml", config)
                _write(folder / ".env", _merged_env(_read(folder / ".env"), values))
                if not self._configure_default(routes):
                    return "failed"
            except OSError:
                return "failed"
            return "updated" if existed else "created"

    def delete(self, name: str) -> str:
        """Apaga o perfil e a memória dele."""
        with self.lock:
            if not self.folder(name).is_dir():
                return "missing"
            return "deleted" if self._cli("profile", "delete", "-y", name) else "failed"


class Handler(BaseHTTPRequestHandler):
    """``GET /health``, ``POST /profiles`` e ``DELETE /profiles/<nome>``."""

    server: Server
    #: Uma conexão parada não prende uma thread para sempre.
    timeout = 10
    server_version = "sigp-provisioner"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:
        """Nada de linha de requisição: só os eventos do próprio serviço."""

    def _reply(self, status: int, body: Mapping[str, str] | None = None) -> None:
        content = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        if body is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _length(self) -> int:
        """O tamanho declarado do corpo; sem cabeçalho, zero.

        Raises:
            ValueError: não é um número curto, só de dígitos.

        """
        text = self.headers.get("Content-Length", "0")
        if len(text) > MAX_LENGTH_DIGITS or not (text.isascii() and text.isdigit()):
            raise ValueError
        return int(text)

    def _refuse(self, status: int, error: str) -> None:
        """Responde sem usar o corpo e joga fora o que vier dele.

        A resposta sai antes. A leitura, curta e limitada, evita que fechar a conexão com
        bytes pendentes a derrube no outro lado.
        """
        self._reply(status, {"error": error})
        with contextlib.suppress(OSError, ValueError):
            self.connection.settimeout(DISCARD_TIMEOUT)
            self.rfile.read(min(self._length(), MAX_BODY))

    def _authorized(self) -> bool:
        sent = self.headers.get("Authorization", "").encode("latin-1", "replace")
        expected = f"Bearer {self.server.profiles.settings.provision_key}".encode()
        return hmac.compare_digest(sent, expected)

    def do_GET(self) -> None:
        """Só a saúde do serviço, sem chave."""
        if self.path == "/health":
            self._reply(200, {"status": "ok"})
        else:
            self._reply(404 if self._authorized() else 401)

    def do_POST(self) -> None:
        """Cria ou atualiza um perfil; a chave dele nunca é devolvida.

        A chave é conferida antes de qualquer leitura do corpo.
        """
        if not self._authorized():
            self._refuse(401, "unauthorized")
            return
        if self.path != "/profiles":
            self._refuse(404, "not_found")
            return
        try:
            length = self._length()
        except ValueError:
            self._refuse(400, "invalid_length")
            return
        if length > MAX_BODY:
            self._refuse(413, "body_too_large")
            return
        content = self.rfile.read(length)
        try:
            data = json.loads(content)
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, dict):
            self._reply(400, {"error": "invalid_body"})
            return
        name = data.get("name")
        model = data.get("default_model") or ""
        routes = data.get("model_routes")
        effort = data.get("reasoning_effort") or REASONING_EFFORT
        if not (isinstance(name, str) and valid_name(name)):
            self._reply(400, {"error": "invalid_name"})
            return
        if (model and not valid_model(model)) or not (routes is None or valid_routes(routes)):
            self._reply(400, {"error": "invalid_model"})
            return
        if effort not in REASONING_EFFORTS:
            self._reply(400, {"error": "invalid_effort"})
            return
        outcome = self.server.profiles.ensure(name, model, routes, effort)
        print(f"profile.create name={name} status={outcome}", flush=True)
        if outcome == "failed":
            self._reply(500, {"error": "profile_failed"})
            return
        self._reply(201 if outcome == "created" else 200, {"name": name, "status": outcome})

    def do_DELETE(self) -> None:
        """Apaga um perfil."""
        if not self._authorized():
            self._reply(401, {"error": "unauthorized"})
            return
        prefix, _, name = self.path.rpartition("/")
        if prefix != "/profiles" or not valid_name(name):
            self._reply(404, {"error": "not_found"})
            return
        outcome = self.server.profiles.delete(name)
        print(f"profile.delete name={name} status={outcome}", flush=True)
        if outcome == "deleted":
            self._reply(204)
        elif outcome == "missing":
            self._reply(404, {"error": "not_found"})
        else:
            self._reply(500, {"error": "profile_failed"})


class Server(ThreadingHTTPServer):
    """O servidor com os perfis que ele administra."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], profiles: Profiles) -> None:
        """Abre a porta."""
        self.profiles = profiles
        super().__init__(address, Handler)

    def handle_error(self, request: Any, client_address: Any) -> None:
        """Sem traceback: ele poderia trazer pedaços do pedido."""
        print(f"request.failed reason={type(sys.exception()).__name__}", flush=True)


def make_server(
    settings: Settings,
    *,
    # Só a rede interna do Compose alcança o container; nenhuma porta é publicada.
    address: tuple[str, int] = ("0.0.0.0", PORT),  # noqa: S104
    run: Runner = subprocess.run,
) -> Server:
    """O provisionador pronto para ``serve_forever``."""
    return Server(address, Profiles(settings, run))


def main() -> None:
    """Sobe o serviço."""
    settings = Settings.from_env(os.environ)
    # Como PID 1 do container, o SIGTERM sem tratador seria ignorado.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"provisioner.start port={PORT}", flush=True)
    make_server(settings).serve_forever()


if __name__ == "__main__":
    main()
