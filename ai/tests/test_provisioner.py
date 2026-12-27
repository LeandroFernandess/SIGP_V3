"""``scripts/hermes_provisioner.py``: só cria e apaga perfis, sem ferramentas (§15.10.1).

O servidor roda de verdade numa porta livre do 127.0.0.1; o CLI do Hermes é trocado por
um falso, que cria e apaga a pasta do perfil.
"""

import ast
import hashlib
import hmac
import io
import json
import shutil
import socket
import stat
import subprocess
import tempfile
import threading
import uuid
from contextlib import redirect_stdout
from http.client import HTTPConnection
from pathlib import Path
from typing import Any

from django.test import SimpleTestCase, override_settings

from ai.providers import destinations
from scripts import hermes_provisioner as provisioner

PROVISION_KEY = "chave-do-provisionador"
API_KEY = "chave-do-container"
NAME = f"sigp-u-{uuid.UUID(int=1)}"
ROUTES = {"sigp-go-a": {"model": "go-a", "provider": "opencode-go"}}
TWO_ROUTES = {**ROUTES, "sigp-go-b": {"model": "go-b", "provider": "opencode-go"}}
ROUTES_KEY = "platforms.api_server.extra.model_routes"
#: O que o agente default recebe uma vez.
HARDENING = [
    ["hermes", "config", "set", "platform_toolsets.api_server", "[]"],
    ["hermes", "config", "set", "agent.max_turns", "6"],
    ["hermes", "config", "set", "plugins.disabled", '["hermes-mobile-app-connector"]'],
]


class FakeCLI:
    """O ``hermes profile create|delete`` e ``hermes config set`` do container."""

    def __init__(self, data: Path) -> None:
        self.data = data
        self.calls: list[list[str]] = []
        self.returncode = 0
        self.timeout = False
        #: Só o comando que tiver este argumento falha.
        self.failing = ""

    def __call__(self, args: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        self.options = kwargs
        if self.timeout:
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        returncode = 1 if self.failing in args else self.returncode
        if returncode == 0 and args[1] == "profile":
            if args[2] == "create":
                folder = self.data / "profiles" / args[3]
                folder.mkdir(parents=True)
                (folder / ".env").write_text("# criado pelo Hermes\nOUTRA=1\n", encoding="utf-8")
            else:
                shutil.rmtree(self.data / "profiles" / args[-1])
        return subprocess.CompletedProcess(args, returncode, "", "")

    def config_sets(self) -> list[list[str]]:
        return [call for call in self.calls if call[1:3] == ["config", "set"]]


class ProvisionerTestCase(SimpleTestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)
        self.cli = FakeCLI(self.data)
        self.environment = provisioner.Settings(
            provision_key=PROVISION_KEY,
            api_key=API_KEY,
            data_dir=self.data,
            go_key="chave-go",
            default_model="",
        )
        self.start()

    def start(self) -> None:
        server = provisioner.make_server(self.environment, address=("127.0.0.1", 0), run=self.cli)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.port = server.server_address[1]

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        key: str | None = PROVISION_KEY,
    ) -> tuple[int, Any]:
        connection = HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(connection.close)
        headers = {} if key is None else {"Authorization": f"Bearer {key}"}
        payload = body if isinstance(body, (bytes, type(None))) else json.dumps(body)
        self.log = io.StringIO()
        with redirect_stdout(self.log):
            connection.request(method, path, payload, headers)
            response = connection.getresponse()
            content = response.read()
        return response.status, json.loads(content) if content else None

    def create(self, **extra: Any) -> tuple[int, Any]:
        return self.request("POST", "/profiles", {"name": NAME, **extra})

    def folder(self) -> Path:
        return self.data / "profiles" / NAME

    def env(self) -> dict[str, str]:
        lines = (self.folder() / ".env").read_text(encoding="utf-8").splitlines()
        return dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))

    def config(self) -> dict[str, Any]:
        # JSON é YAML válido: o Hermes lê, e o teste também.
        return json.loads((self.folder() / "config.yaml").read_text(encoding="utf-8"))


class PureFunctionTests(SimpleTestCase):
    def test_only_the_exact_profile_name_is_accepted(self) -> None:
        self.assertTrue(provisioner.valid_name(NAME))
        refused = [
            "default",
            "sigp-u-",
            NAME.upper(),
            NAME + "\n",
            NAME + "/..",
            "../" + NAME,
            "sigp-u-SIGP01",
            "--help",
            NAME[:-1],
        ]
        for name in refused:
            with self.subTest(name=name):
                self.assertFalse(provisioner.valid_name(name))

    @override_settings(HERMES_API_KEY=API_KEY)
    def test_the_key_is_the_one_sigp_derives(self) -> None:
        expected = hmac.new(
            API_KEY.encode(), f"sigp-profile:{NAME}".encode(), hashlib.sha256
        ).hexdigest()
        self.assertEqual(provisioner.profile_key(API_KEY, NAME), expected)
        self.assertEqual(destinations.profile_key(NAME), expected)

    def test_the_configuration_has_no_tools(self) -> None:
        config = json.loads(provisioner.profile_config("go-a"))
        self.assertEqual(config["_config_version"], 61)
        self.assertEqual(config["model"], {"default": "go-a", "provider": "opencode-go"})
        self.assertEqual(
            config["agent"],
            {"max_turns": 6, "disabled_toolsets": ["mobile_device"], "reasoning_effort": "medium"},
        )
        self.assertEqual(config["platform_toolsets"], {"api_server": []})
        self.assertEqual(config["plugins"], {"disabled": ["hermes-mobile-app-connector"]})
        # As rotas do perfil não valem em /p/<perfil>/: são do agente default.
        self.assertNotIn("platforms", config)

    def test_the_chosen_effort_is_written_or_falls_back_to_medium(self) -> None:
        high = json.loads(provisioner.profile_config("go-a", "high"))
        self.assertEqual(high["agent"]["reasoning_effort"], "high")
        fallback = json.loads(provisioner.profile_config("go-a", "max"))
        self.assertEqual(fallback["agent"]["reasoning_effort"], "medium")

    def test_without_a_model_the_provider_stays(self) -> None:
        config = json.loads(provisioner.profile_config(""))
        self.assertEqual(config["model"], {"provider": "opencode-go"})


class CompatibilityTests(SimpleTestCase):
    def test_the_script_parses_with_the_grammar_of_an_older_python(self) -> None:
        # A imagem do Hermes não usa o Python do SIGP.
        source = Path(provisioner.__file__).read_text(encoding="utf-8")
        ast.parse(source, feature_version=(3, 11))


class ServerTests(ProvisionerTestCase):
    def test_health_needs_no_key(self) -> None:
        self.assertEqual(self.request("GET", "/health", key=None), (200, {"status": "ok"}))

    def test_everything_else_needs_the_key(self) -> None:
        for key in (None, "", "errada", API_KEY, "chave-do-provisionadoré"):
            if key is not None and not key.isascii():
                key = key.encode().decode("latin-1")
            with self.subTest(key=key):
                self.assertEqual(self.request("POST", "/profiles", {"name": NAME}, key=key)[0], 401)
                self.assertEqual(self.request("DELETE", f"/profiles/{NAME}", key=key)[0], 401)
        self.assertEqual(self.cli.calls, [])

    def raw_post(self, *headers: str, key: str = PROVISION_KEY) -> str:
        """Um POST montado à mão, que declara um corpo e não o manda; devolve o status."""
        lines = ["POST /profiles HTTP/1.1", "Host: x", f"Authorization: Bearer {key}", *headers]
        with (
            redirect_stdout(io.StringIO()),
            socket.create_connection(("127.0.0.1", self.port), timeout=3) as connection,
        ):
            connection.sendall("\r\n".join([*lines, "", ""]).encode())
            status = connection.makefile("rb").readline().decode()
        return status.split(" ")[1] if status else "sem resposta"

    def test_without_the_key_the_body_is_not_waited_for(self) -> None:
        self.assertEqual(self.raw_post("Content-Length: 100", key="errada"), "401")

    def test_a_length_that_is_not_a_short_number_is_refused(self) -> None:
        for length in ("9" * 5000, "1" * 11, "abc", "-1"):
            with self.subTest(length=length[:12]):
                self.assertEqual(self.raw_post(f"Content-Length: {length}"), "400")
        limit = f"Content-Length: {provisioner.MAX_BODY + 1}"
        self.assertEqual(self.raw_post(limit), "413")
        self.assertEqual(self.cli.calls, [])

    def test_a_refused_body_does_not_cut_the_answer(self) -> None:
        body = b"x" * provisioner.MAX_BODY
        for _ in range(5):
            self.assertEqual(self.request("POST", "/profiles", body, key="errada")[0], 401)

    def test_create_writes_the_profile_and_never_returns_the_key(self) -> None:
        status, body = self.create(default_model="go-a", model_routes=ROUTES)
        self.assertEqual((status, body), (201, {"name": NAME, "status": "created"}))
        self.assertEqual(
            self.cli.calls[0],
            ["hermes", "profile", "create", NAME, "--no-skills", "--no-credentials"],
        )
        derived = provisioner.profile_key(API_KEY, NAME)
        self.assertEqual(
            self.env(),
            {"OUTRA": "1", "API_SERVER_KEY": derived, "OPENCODE_GO_API_KEY": "chave-go"},
        )
        self.assertEqual(self.config()["model"]["default"], "go-a")
        # Sem shell, com tempo limite e sem os segredos do serviço no ambiente do CLI.
        self.assertTrue(self.cli.options["timeout"])
        self.assertNotIn("shell", self.cli.options)
        self.assertNotIn("HERMES_PROVISION_KEY", self.cli.options["env"])
        self.assertNotIn("OPENCODE_GO_API_KEY", self.cli.options["env"])
        self.assertEqual(stat.S_IMODE((self.folder() / ".env").stat().st_mode), 0o600)
        log = self.log.getvalue()
        self.assertIn(f"profile.create name={NAME} status=created", log)
        for secret in (derived, "chave-go", PROVISION_KEY, API_KEY):
            self.assertNotIn(secret, log)
            self.assertNotIn(secret, json.dumps(body))

    def test_creating_again_only_updates(self) -> None:
        self.create(default_model="go-a")
        status, body = self.create(default_model="go-b")
        self.assertEqual((status, body["status"]), (200, "updated"))
        self.assertEqual([call[2] for call in self.cli.calls if call[1] == "profile"], ["create"])
        self.assertEqual(self.config()["model"]["default"], "go-b")
        env = (self.folder() / ".env").read_text(encoding="utf-8")
        self.assertEqual(env.count("API_SERVER_KEY="), 1)

    def test_an_update_without_model_keeps_the_fallback_from_the_environment(self) -> None:
        self.environment = provisioner.Settings(
            PROVISION_KEY, API_KEY, self.data, go_key="", default_model="do-ambiente"
        )
        self.start()
        self.create()
        self.assertEqual(self.config()["model"]["default"], "do-ambiente")
        self.assertNotIn("OPENCODE_GO_API_KEY", self.env())

    def test_bad_requests_never_reach_the_cli(self) -> None:
        bodies: list[Any] = [
            {"name": "default"},
            {"name": f"{NAME}\nprofile.create"},
            {"name": 1},
            {},
            [NAME],
            b"nao e json",
            b"[" * 100_000,
            {"name": NAME, "default_model": "com espaco"},
            {"name": NAME, "model_routes": {"a": {"model": "m", "provider": "openrouter"}}},
            {"name": NAME, "model_routes": {"a b": ROUTES["sigp-go-a"]}},
            {"name": NAME, "model_routes": [1]},
            {"name": NAME, "model_routes": {"a": {**ROUTES["sigp-go-a"], "base_url": "x"}}},
            {"name": NAME, "reasoning_effort": "max"},
            {"name": NAME, "reasoning_effort": 1},
        ]
        for body in bodies:
            with self.subTest(body=str(body)[:60]):
                self.assertEqual(self.request("POST", "/profiles", body)[0], 400)
        self.assertEqual(self.cli.calls, [])
        self.assertNotIn(NAME, self.log.getvalue())

    def test_a_cli_failure_is_a_500_without_details(self) -> None:
        for timeout in (False, True):
            with self.subTest(timeout=timeout):
                self.cli.returncode, self.cli.timeout = 1, timeout
                status, body = self.create()
                self.assertEqual((status, body), (500, {"error": "profile_failed"}))
                self.assertFalse(self.folder().exists())

    def test_delete(self) -> None:
        self.create()
        self.assertEqual(self.request("DELETE", f"/profiles/{NAME}"), (204, None))
        self.assertEqual(self.cli.calls[-1], ["hermes", "profile", "delete", "-y", NAME])
        self.assertIn(f"profile.delete name={NAME} status=deleted", self.log.getvalue())
        self.assertEqual(self.request("DELETE", f"/profiles/{NAME}")[0], 404)
        for name in ("default", "..%2F..", f"{NAME}/x"):
            with self.subTest(name=name):
                self.assertEqual(self.request("DELETE", f"/profiles/{name}")[0], 404)
        deletions = [call for call in self.cli.calls if call[1:3] == ["profile", "delete"]]
        self.assertEqual(len(deletions), 1)

    def test_unknown_routes(self) -> None:
        self.assertEqual(self.request("GET", "/profiles")[0], 404)
        self.assertEqual(self.request("POST", "/outra", {})[0], 404)


class DefaultAgentTests(ProvisionerTestCase):
    """As rotas e o endurecimento vão para o agente default, pelo CLI."""

    def state_file(self) -> Path:
        return self.data / ".sigp-provisioner-state.json"

    def routes_set(self) -> list[dict[str, Any]]:
        return [json.loads(call[4]) for call in self.cli.config_sets() if call[3] == ROUTES_KEY]

    def test_the_first_use_hardens_and_sets_the_routes(self) -> None:
        self.assertEqual(self.create(model_routes=ROUTES)[0], 201)
        self.assertEqual(self.cli.config_sets()[:3], HARDENING)
        self.assertEqual(self.routes_set(), [ROUTES])
        self.assertEqual(len(self.cli.config_sets()), 4)
        # Sem os segredos do serviço, com tempo limite, sem shell.
        self.assertNotIn("HERMES_API_KEY", self.cli.options["env"])
        self.assertNotIn("HERMES_PROVISION_KEY", self.cli.options["env"])
        self.assertTrue(self.cli.options["timeout"])
        self.assertNotIn("shell", self.cli.options)
        self.assertNotIn("platforms", self.config())
        self.assertEqual(stat.S_IMODE(self.state_file().stat().st_mode), 0o600)

    def test_the_same_routes_in_any_order_are_not_applied_again(self) -> None:
        self.create(model_routes=TWO_ROUTES)
        self.cli.calls.clear()
        self.create(model_routes=dict(reversed(TWO_ROUTES.items())))
        self.assertEqual(self.cli.calls, [])

    def test_changed_routes_are_applied_without_hardening_again(self) -> None:
        self.create(model_routes=ROUTES)
        self.cli.calls.clear()
        self.create(model_routes=TWO_ROUTES)
        self.assertEqual(self.routes_set(), [TWO_ROUTES])
        self.assertEqual(len(self.cli.calls), 1)

    def test_an_emptied_catalog_empties_the_routes(self) -> None:
        self.create(model_routes=ROUTES)
        self.cli.calls.clear()
        self.create(model_routes={})
        self.assertEqual(self.routes_set(), [{}])

    def test_a_request_without_routes_leaves_them_alone(self) -> None:
        self.create()
        self.assertEqual(self.cli.config_sets(), HARDENING)

    def test_the_state_survives_a_restart(self) -> None:
        self.create(model_routes=ROUTES)
        self.cli.calls.clear()
        self.start()
        self.create(model_routes=ROUTES)
        self.assertEqual(self.cli.calls, [])

    def test_a_lost_or_broken_state_is_applied_again(self) -> None:
        self.create(model_routes=ROUTES)
        for content in ("{quebrado", "[1]"):
            with self.subTest(content=content):
                self.state_file().write_text(content, encoding="utf-8")
                self.cli.calls.clear()
                self.create(model_routes=ROUTES)
                self.assertEqual(len(self.cli.config_sets()), 4)

    def test_a_failure_to_set_the_routes_is_tried_again(self) -> None:
        self.cli.failing = ROUTES_KEY
        status, body = self.create(model_routes=ROUTES)
        self.assertEqual((status, body), (500, {"error": "profile_failed"}))
        self.cli.failing = ""
        self.cli.calls.clear()
        self.assertEqual(self.create(model_routes=ROUTES)[0], 200)
        # O endurecimento, que tinha dado certo, não se repete.
        self.assertEqual(self.routes_set(), [ROUTES])
        self.assertEqual(len(self.cli.config_sets()), 1)

    def test_a_failure_to_harden_is_tried_again(self) -> None:
        self.cli.failing = "agent.max_turns"
        self.assertEqual(self.create(model_routes=ROUTES)[0], 500)
        self.cli.failing = ""
        self.cli.calls.clear()
        self.assertEqual(self.create(model_routes=ROUTES)[0], 200)
        self.assertEqual(self.cli.config_sets()[:3], HARDENING)
        self.assertEqual(self.routes_set(), [ROUTES])


class StartupTests(SimpleTestCase):
    def test_both_keys_are_required(self) -> None:
        env = {"HERMES_PROVISION_KEY": "a", "HERMES_API_KEY": "b"}
        self.assertEqual(provisioner.Settings.from_env(env).api_key, "b")
        for missing in env:
            with self.subTest(missing=missing), self.assertRaises(SystemExit):
                provisioner.Settings.from_env({**env, missing: ""})

    def test_a_placeholder_from_the_example_is_not_a_key(self) -> None:
        env = {"HERMES_PROVISION_KEY": "a", "HERMES_API_KEY": "b"}
        for name in env:
            with self.subTest(name=name), self.assertRaises(SystemExit):
                provisioner.Settings.from_env({**env, name: f"<{name}>"})
        # A do modelo é opcional: o placeholder só não vai para o perfil.
        placeholder = {**env, "OPENCODE_GO_API_KEY": "<OPENCODE_GO_API_KEY>"}
        self.assertEqual(provisioner.Settings.from_env(placeholder).go_key, "")

    def test_the_default_model_from_either_variable(self) -> None:
        env = {"HERMES_PROVISION_KEY": "a", "HERMES_API_KEY": "b"}
        for extra, expected in (
            ({}, ""),
            ({"HERMES_DEFAULT_MODEL": "do-arquivo", "SIGP_DEFAULT_MODEL": ""}, "do-arquivo"),
            ({"SIGP_DEFAULT_MODEL": "do-env"}, "do-env"),
        ):
            with self.subTest(extra=extra):
                self.assertEqual(
                    provisioner.Settings.from_env({**env, **extra}).default_model, expected
                )
