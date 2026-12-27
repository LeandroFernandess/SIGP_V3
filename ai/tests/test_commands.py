"""``ai_model`` (catálogo sem admin) e ``ai_check`` (ferramentas e capacidades)."""

from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command

from ai.models import AIModelOption
from ai.providers import errors
from ai.providers.simulated import SimulatedHermes
from ai.tests.support import AITestCase


def run(*args: str) -> str:
    out = StringIO()
    call_command(*args, stdout=out)
    return out.getvalue()


class ModelCommandTests(AITestCase):
    def test_add_list_set_default_and_remove(self) -> None:
        run("ai_model", "add", "go-a", "--label", "Modelo A", "--pdf", "--image",
            "--zero-retention", "--for-users", "--default")  # fmt: skip
        run("ai_model", "add", "zen-b", "--plan", "zen", "--alias", "sigp-zen-b",
            "--retention-note", "30 dias")  # fmt: skip
        a, b = AIModelOption.objects.order_by("key")
        self.assertEqual(
            (
                a.label,
                a.plan,
                a.accepts_pdf,
                a.accepts_image,
                a.zero_retention,
                a.is_default,
                a.available_to_users,
            ),
            ("Modelo A", "go", True, True, True, True, True),
        )
        self.assertEqual(
            (b.label, b.plan, b.alias, b.zero_retention, b.available_to_users),
            ("zen-b", "zen", "sigp-zen-b", False, False),
        )

        listing = run("ai_model", "list")
        for text in ("go-a", "zen-b", "sigp-zen-b", "padrão", "para todos"):
            self.assertIn(text, listing)

        run("ai_model", "set-default", "zen-b")
        self.assertEqual([m.key for m in AIModelOption.objects.filter(is_default=True)], ["zen-b"])
        run("ai_model", "remove", "zen-b")
        self.assertEqual(AIModelOption.objects.count(), 1)

    def test_only_one_model_is_released_to_all(self) -> None:
        run("ai_model", "add", "go-a", "--for-users")
        with self.assertRaises(CommandError):
            run("ai_model", "add", "go-b", "--for-users")
        with self.assertRaises(CommandError):
            run("ai_model", "add", "zen-c", "--plan", "zen", "--for-users")

    def test_the_default_plan_is_the_go(self) -> None:
        run("ai_model", "add", "m")
        self.assertEqual(AIModelOption.objects.get().plan, "go")

    def test_set_default_does_not_revive_an_old_shared_model_over_the_active_one(self) -> None:
        run("ai_model", "add", "go-a", "--for-users")
        AIModelOption.objects.filter(key="go-a").update(active=False)
        run("ai_model", "add", "go-b", "--for-users")
        with self.assertRaises(CommandError) as caught:
            run("ai_model", "set-default", "go-a")
        self.assertIn("go-b", str(caught.exception))
        self.assertFalse(AIModelOption.objects.get(key="go-a").active)
        self.assertTrue(AIModelOption.objects.get(key="go-b").active)
        # Um modelo que não é liberado para todos continua podendo ser o padrão.
        run("ai_model", "add", "go-c")
        run("ai_model", "set-default", "go-c")
        self.assertEqual([m.key for m in AIModelOption.objects.filter(is_default=True)], ["go-c"])

    def test_a_new_default_replaces_the_old_one(self) -> None:
        run("ai_model", "add", "a", "--default")
        run("ai_model", "add", "b", "--default")
        self.assertEqual([m.key for m in AIModelOption.objects.filter(is_default=True)], ["b"])

    def test_refusals(self) -> None:
        run("ai_model", "add", "a")
        for args in (
            ("add", "a"),
            ("add", "com espaço"),
            ("set-default", "nao-existe"),
            ("remove", "nao-existe"),
        ):
            with self.subTest(args=args), self.assertRaises(CommandError):
                run("ai_model", *args)

    def test_an_empty_catalog(self) -> None:
        self.assertIn("Nenhum modelo", run("ai_model", "list"))


class CheckCommandTests(AITestCase):
    def test_a_clean_profile(self) -> None:
        out = run("ai_check", self.user.code)
        self.assertIn(f"sigp-u-{self.user.user_uuid}", out)
        self.assertIn("Nenhum problema", out)
        self.assertNotIn("chave-do-container", out)

    def test_an_enabled_tool_fails_the_command(self) -> None:
        with patch("ai.management.commands.ai_check.client_for") as factory:
            factory.return_value = SimulatedHermes(toolsets=["terminal"])
            with self.assertRaises(CommandError) as caught:
                run("ai_check", self.user.code.lower())
        self.assertIn("terminal", str(caught.exception))

    def test_an_unexpected_skill_fails_the_command(self) -> None:
        with patch("ai.management.commands.ai_check.client_for") as factory:
            factory.return_value = SimulatedHermes(skills=["hermes-agent", "outra"])
            with self.assertRaises(CommandError) as caught:
                run("ai_check", self.user.code)
        self.assertIn("outra", str(caught.exception))

    def test_an_unreachable_hermes_fails_the_command(self) -> None:
        with patch("ai.management.commands.ai_check.client_for") as factory:
            factory.side_effect = errors.NotConfigured()
            with self.assertRaises(CommandError):
                run("ai_check", self.user.code)

    def test_unknown_code(self) -> None:
        with self.assertRaises(CommandError):
            run("ai_check", "SIGP000")
