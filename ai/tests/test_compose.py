"""CA-16.16: o que o ``docker-compose.yml`` dá ao Hermes, conferido sem subir nada."""

import re
from typing import Any

import yaml
from django.conf import settings
from django.test import SimpleTestCase

#: A imagem testada na VPS antes da Sprint 9C.
IMAGE = (
    "nousresearch/hermes-agent@sha256:"
    "ddd4943cdf27b97202d3d045490bc4413cddfffd7d91ba7b04f06964b977ec6f"
)
_SECRETS_OF_THE_ERP = ("DATABASE", "POSTGRES", "DJANGO", "VAULT", "GOOGLE", "PLUGGY", "EMAIL")


def read(name: str) -> str:
    return (settings.BASE_DIR / name).read_text(encoding="utf-8")


class ComposeTests(SimpleTestCase):
    def setUp(self) -> None:
        self.compose: dict[str, Any] = yaml.safe_load(read("docker-compose.yml"))
        self.services = self.compose["services"]
        self.hermes = self.services["hermes"]
        self.provisioner = self.services["hermes-provisioner"]

    def test_the_hermes_containers_publish_no_port(self) -> None:
        for service in (self.hermes, self.provisioner):
            self.assertNotIn("ports", service)
            self.assertNotIn("network_mode", service)
        self.assertEqual(self.hermes["image"], IMAGE)
        self.assertEqual(self.provisioner["image"], IMAGE)
        self.assertEqual(self.hermes["command"], "gateway run")

    def test_they_receive_no_credential_of_the_erp(self) -> None:
        for service in (self.hermes, self.provisioner):
            names = " ".join(service["environment"])
            for secret in _SECRETS_OF_THE_ERP:
                self.assertNotIn(secret, names)
            # O ``.env`` do SIGP não entra: só o ``.env.hermes``, que é opcional.
            self.assertEqual(service["env_file"], [{"path": ".env.hermes", "required": False}])
            self.assertEqual(service["volumes"][0], "hermes_data:/opt/data")

    def test_networks_keep_the_database_away(self) -> None:
        self.assertIs(self.compose["networks"]["sigp_internal"]["internal"], True)
        self.assertEqual(self.hermes["networks"], ["sigp_internal", "hermes_egress"])
        self.assertEqual(self.provisioner["networks"], ["sigp_internal"])
        self.assertEqual(self.services["app"]["networks"], ["default", "sigp_internal"])
        # Sem ``networks``, o banco fica só na rede ``default``.
        self.assertNotIn("networks", self.services["db"])
        self.assertNotIn("networks", self.services["frontend"])

    def test_cors_is_never_set(self) -> None:
        for name in ("docker-compose.yml", ".env.example", ".env.hermes.example"):
            self.assertNotIn("API_SERVER_CORS_ORIGINS", read(name), name)

    def test_the_keys_are_required_and_the_provisioner_is_unprivileged(self) -> None:
        self.assertIn("${HERMES_API_KEY:?", self.hermes["environment"]["API_SERVER_KEY"])
        self.assertEqual(self.provisioner["user"], "10000:10000")
        for name in ("HERMES_PROVISION_KEY", "HERMES_API_KEY"):
            self.assertIn(f"${{{name}:?", self.provisioner["environment"][name])
        self.assertIn(
            "./scripts/hermes_provisioner.py:/opt/sigp/hermes_provisioner.py:ro",
            self.provisioner["volumes"],
        )
        # ``environment`` vence o ``env_file``: com este nome aqui, o modelo do
        # ``.env.hermes`` seria apagado.
        self.assertNotIn("HERMES_DEFAULT_MODEL", self.provisioner["environment"])

    def test_the_examples_carry_only_placeholders(self) -> None:
        self.assertIn("!.env.hermes.example", read(".gitignore").splitlines())
        hermes = [
            line
            for line in read(".env.hermes.example").splitlines()
            if line and not line.startswith("#")
        ]
        self.assertEqual(
            hermes,
            ["OPENCODE_GO_API_KEY=<OPENCODE_GO_API_KEY>", "HERMES_DEFAULT_MODEL="],
        )
        example = read(".env.example")
        for line in (
            "HERMES_PROVISION_KEY=<HERMES_PROVISION_KEY>",
            "HERMES_PROVISION_URL=",
            "HERMES_SIMULATED=false",
            "AI_TIMEOUT_SECONDS=50",
            "HERMES_DEFAULT_MODEL=",
        ):
            self.assertIn(line, example.splitlines())
        # Um placeholder de URL aqui venceria o padrão do Compose.
        self.assertIsNone(re.search(r"^HERMES_API_BASE_URL=.+$", example, re.MULTILINE))

    def test_the_ci_stack_uses_the_simulator_and_does_not_start_hermes(self) -> None:
        workflow = read(".github/workflows/ci.yml")
        for line in (
            "HERMES_SIMULATED=true",
            "AI_ENABLED=true",
            "HEALTH_AI_ENABLED=true",
            "docker compose up -d --build app frontend db",
            "loaddata frontend/e2e/ai-models.json",
        ):
            self.assertIn(line, workflow)
