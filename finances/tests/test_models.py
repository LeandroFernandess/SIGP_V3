"""Restrições e invariantes das models do espelho (PRD §10.2)."""

from django.apps import apps
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase

from base.models import OwnedModel
from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
    FinanceTransaction,
)
from finances.tests import factories
from finances.tests.support import make_owner, onboarded


class ModelTests(TestCase):
    def setUp(self) -> None:
        self.owner = make_owner()
        self.other = onboarded("outra@example.com")
        self.card = factories.card(self.owner)

    def assert_integrity(self, create) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            create()

    def test_the_provider_id_is_unique_per_owner_and_model(self) -> None:
        bill = factories.bill(self.card)
        item = factories.transaction(self.card)

        self.assert_integrity(
            lambda: factories.account(self.owner, provider_id=self.card.provider_id)
        )
        self.assert_integrity(lambda: factories.bill(self.card, provider_id=bill.provider_id))
        self.assert_integrity(
            lambda: factories.transaction(self.card, provider_id=item.provider_id)
        )
        # Outra pessoa pode ter o mesmo id do provedor.
        factories.account(self.other, provider_id=self.card.provider_id)

    def test_investments_and_loans_are_unique_per_owner(self) -> None:
        investment = factories.investment(self.owner)
        loan = factories.loan(self.owner)

        self.assert_integrity(
            lambda: factories.investment(self.owner, provider_id=investment.provider_id)
        )
        self.assert_integrity(lambda: factories.loan(self.owner, provider_id=loan.provider_id))
        factories.investment(self.other, provider_id=investment.provider_id)
        factories.loan(self.other, provider_id=loan.provider_id)

    def test_investments_and_loans_keep_only_identifiers_in_their_names(self) -> None:
        for record in (
            factories.investment(self.owner, name="CDB Segredo"),
            factories.loan(self.owner, product_name="Contrato Segredo"),
        ):
            with self.subTest(model=type(record).__name__):
                self.assertEqual(str(record), f"{self.owner.pk}:{record.pk}")

    def test_investments_and_loans_have_no_column_for_identifiers_of_people(self) -> None:
        """CA-24.23: nem coluna há para o que não pode ser guardado."""
        forbidden = {
            "holder",
            "owner_name",
            "issuer_cnpj",
            "code",
            "isin",
            "number",
            "contract_number",
            "ipoc_code",
            "cnpj_consignee",
            "metadata",
        }
        for model in (FinanceInvestment, FinanceLoan):
            with self.subTest(model=model.__name__):
                names = {field.name for field in model._meta.get_fields()}
                self.assertEqual(names & forbidden, set())

    def test_the_sync_state_counts_investments_and_loans(self) -> None:
        state = factories.sync_state(self.owner)

        self.assertEqual((state.investments_count, state.loans_count), (0, 0))
        self.assertIsInstance(state, FinanceSyncState)

    def test_there_is_one_sync_state_per_owner(self) -> None:
        factories.sync_state(self.owner)

        self.assert_integrity(lambda: factories.sync_state(self.owner))

    def test_a_bill_of_another_owners_account_is_invalid(self) -> None:
        bill = factories.bill(self.card)
        bill.owner = self.other

        with self.assertRaises(ValidationError):
            bill.full_clean(exclude=["payments", "finance_charges"])

    def test_a_transaction_of_another_owners_account_or_bill_is_invalid(self) -> None:
        item = factories.transaction(self.card)
        item.owner = self.other
        with self.assertRaises(ValidationError):
            item.full_clean()

        other_card = factories.card(self.owner, number_last4="2222")
        item.owner = self.owner
        item.bill = factories.bill(other_card)
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_deleting_a_bill_keeps_its_transactions(self) -> None:
        bill = factories.bill(self.card)
        item = factories.transaction(self.card, bill=bill)

        bill.delete()

        item.refresh_from_db()
        self.assertIsNone(item.bill)

    def test_deleting_an_account_takes_its_bills_and_transactions(self) -> None:
        factories.transaction(self.card, bill=factories.bill(self.card))

        self.card.delete()

        self.assertFalse(FinanceBill.objects.exists())
        self.assertFalse(FinanceTransaction.objects.exists())

    def test_the_names_have_only_identifiers(self) -> None:
        bill = factories.bill(self.card)
        item = factories.transaction(self.card, description="Farmácia Segredo", card_last4="9876")
        state = factories.sync_state(self.owner)

        for record in (self.card, bill, item, state):
            with self.subTest(model=type(record).__name__):
                self.assertEqual(str(record), f"{self.owner.pk}:{record.pk}")

    def test_the_indexes_of_the_data_model_exist(self) -> None:
        expected: dict[type[OwnedModel], set[tuple[str, ...]]] = {
            FinanceAccount: {("owner", "account_type")},
            FinanceBill: {("owner", "account", "-due_date")},
            FinanceTransaction: {
                ("owner", "account", "-date"),
                ("owner", "bill"),
                ("owner", "status"),
            },
            FinanceInvestment: {("owner", "status")},
            FinanceLoan: {("owner", "kind")},
        }
        for model, fields in expected.items():
            with self.subTest(model=model.__name__):
                declared = {tuple(index.fields) for index in model._meta.indexes}
                self.assertLessEqual(fields, declared)


class AdminTests(SimpleTestCase):
    """CA-24.16: dados financeiros nunca aparecem no Django Admin."""

    def test_no_finances_model_is_registered(self) -> None:
        models = list(apps.get_app_config("finances").get_models())

        self.assertEqual(len(models), 6)
        for model in models:
            with self.subTest(model=model.__name__):
                self.assertTrue(issubclass(model, OwnedModel))
                self.assertFalse(admin.site.is_registered(model))

    def test_the_app_has_no_admin_module(self) -> None:
        from pathlib import Path

        import finances

        self.assertFalse((Path(finances.__file__).parent / "admin.py").exists())
