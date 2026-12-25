"""``manage.py sync_finances``, para o cron diário (CA-24.14)."""

from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.db import IntegrityError
from django.test import override_settings

from finances import services, sync
from finances.models import FinanceAccount, FinanceSyncState, FinanceTransaction
from finances.providers import pluggy_passport as pluggy
from finances.tests import payloads
from finances.tests.support import CLIENT_SECRET, ITEM_ID, FinancesTestCase
from finances.tests.test_sync import standard_provider
from sections import services as sections


class CommandTests(FinancesTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake = self.use_provider(standard_provider())
        patcher = mock.patch.dict(pluggy._clients, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_command(self) -> str:
        out = StringIO()
        call_command("sync_finances", stdout=out)
        return out.getvalue()

    def fail_command(self, fragment: str) -> str:
        with self.assertRaises(CommandError) as raised:
            self.run_command()
        message = str(raised.exception)
        self.assertIn(fragment, message)
        self.assertNotEqual(raised.exception.returncode, 0)
        return message

    def test_it_syncs_the_owner_and_prints_only_counts(self) -> None:
        output = self.run_command()

        self.assertEqual(
            output,
            "Finanças sincronizadas: status=OK accounts=2 bills=1 transactions=3 "
            "investments=2 loans=1\n",
        )
        self.assertEqual(FinanceAccount.objects.for_user(self.owner).count(), 2)

    def test_it_ignores_the_button_wait(self) -> None:
        services.claim_sync_slot(self.owner)

        self.assertIn("status=OK", self.run_command())

    def test_a_provider_failure_exits_with_the_code_and_keeps_the_mirror(self) -> None:
        self.run_command()
        self.fake.fail("/accounts", 423)

        message = self.fail_command("provider_rate_limited")

        for secret in (CLIENT_SECRET, ITEM_ID, "detalhe interno", "chave-de-api"):
            self.assertNotIn(secret, message)
        self.assertEqual(FinanceTransaction.objects.count(), 3)
        self.assertEqual(FinanceSyncState.objects.get().error_code, "provider_rate_limited")

    def test_an_internal_failure_never_carries_the_rows(self) -> None:
        leak = IntegrityError(f"Failing row contains (Mercado, 57.90, {payloads.HOLDER})")
        with mock.patch("finances.sync._save", side_effect=leak):
            message = self.fail_command("internal_error")

        self.assertIn("IntegrityError", message)
        self.assertNotIn("Mercado", message)

    def test_the_owner_must_exist_and_be_a_superuser(self) -> None:
        with override_settings(FINANCES_OWNER_CODE="SIGP999"):
            self.fail_command("SIGP999")
        with override_settings(FINANCES_OWNER_CODE=self.other.code):
            self.fail_command(self.other.code)
        self.assertEqual(self.fake.calls, [])

    def test_the_other_refusals_have_a_clear_message(self) -> None:
        with override_settings(PLUGGY_ITEM_ID=""):
            self.fail_command("credenciais")
        cache.add(sync.lock_key(self.owner), "outra", 60)
        self.fail_command("em andamento")
        cache.delete(sync.lock_key(self.owner))
        sections.set_enabled_sections(self.owner, [])
        self.fail_command("desativada")
        self.assertEqual(self.fake.calls, [])
