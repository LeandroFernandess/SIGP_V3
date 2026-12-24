"""Cálculos da tela: fatura aberta estimada, vencimentos e parcelamentos (CA-24.9 e 24.12)."""

from datetime import date, timedelta
from decimal import Decimal

from django.core.cache import cache
from django.utils import timezone

from finances import services
from finances.tests import factories
from finances.tests.support import FinancesTestCase

TODAY = date(2026, 12, 24)


class AccountOverviewTests(FinancesTestCase):
    def test_the_open_bill_is_the_signed_sum_of_pending_rows_without_a_bill(self) -> None:
        card = factories.card(self.owner)
        other_card = factories.card(self.owner, name="Outro")
        bank = factories.account(self.owner)
        closed = factories.bill(card)
        for extra in (
            {"amount": Decimal("100.00"), "status": "PENDING"},
            {"amount": Decimal("-20.00"), "status": "PENDING", "transaction_type": "CREDIT"},
            {"amount": Decimal("500.00"), "status": "POSTED"},
            {"amount": Decimal("900.00"), "status": "PENDING", "bill": closed},
        ):
            factories.transaction(card, **extra)
        factories.transaction(bank, status="PENDING", amount=Decimal("7.00"))

        overview = {a.id: a for a in services.accounts_for(self.owner)}

        self.assertEqual(overview[card.pk].open_bill_estimate, Decimal("80.00"))
        self.assertEqual(overview[other_card.pk].open_bill_estimate, Decimal("0.00"))
        self.assertIsNone(overview[bank.pk].open_bill_estimate)
        self.assertIn("estimativa", overview[card.pk].open_bill_note.lower())
        self.assertEqual(overview[bank.pk].open_bill_note, "")

    def test_the_finals_of_each_card_and_the_used_limit(self) -> None:
        card = factories.card(self.owner)
        for final in ("2222", "1111", "2222", None):
            factories.transaction(card, card_last4=final)

        (overview,) = services.accounts_for(self.owner)

        self.assertEqual(overview.card_finals, ["1111", "2222"])
        self.assertEqual(overview.used_credit_limit, Decimal("900.00"))

    def test_the_used_limit_needs_both_values(self) -> None:
        factories.card(self.owner, credit_limit=None)

        (overview,) = services.accounts_for(self.owner)

        self.assertIsNone(overview.used_credit_limit)

    def test_the_inactive_note_says_why(self) -> None:
        idle = factories.card(self.owner, is_active=False, credit_limit=Decimal("0.01"))
        blocked = factories.card(self.owner, is_active=False)
        factories.transaction(blocked)

        overview = {a.id: a for a in services.accounts_for(self.owner)}

        self.assertEqual(
            overview[idle.pk].inactive_note,
            "Cartão sem transações e com limite mínimo — pode estar inativo.",
        )
        self.assertIn("bloqueado", overview[blocked.pk].inactive_note.lower())

    def test_the_reads_do_not_grow_with_the_rows(self) -> None:
        for _ in range(3):
            card = factories.card(self.owner)
            factories.transaction(card, card_last4="1111", status="PENDING")

        with self.assertNumQueries(2):
            services.accounts_for(self.owner)


class UpcomingDueTests(FinancesTestCase):
    def test_future_bills_and_card_due_dates_in_order_without_repeating(self) -> None:
        card = factories.card(self.owner, name="A", balance_due_date=date(2027, 1, 10))
        second = factories.card(self.owner, name="B", balance_due_date=date(2026, 12, 30))
        factories.bill(card, due_date=date(2027, 1, 10), total_amount=Decimal("700.00"))
        factories.bill(card, due_date=date(2026, 12, 10))
        factories.bill(second, due_date=TODAY, total_amount=Decimal("5.00"))
        factories.card(self.owner, is_active=False, balance_due_date=date(2027, 1, 1))
        factories.card(self.owner, balance_due_date=date(2026, 12, 1))

        upcoming = services.upcoming_due(self.owner, TODAY)

        self.assertEqual(
            [(u.kind, u.account_name, u.due_date, u.amount) for u in upcoming],
            [
                ("bill", "B", TODAY, Decimal("5.00")),
                ("card", "B", date(2026, 12, 30), None),
                ("bill", "A", date(2027, 1, 10), Decimal("700.00")),
            ],
        )


class InstallmentTests(FinancesTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.card = factories.card(self.owner)

    def installment(self, number: int, **extra):
        values = {
            "description": "Loja  de Móveis",
            "amount": Decimal("100.00"),
            "status": "POSTED" if number <= 2 else "PENDING",
            "date": TODAY + timedelta(days=30 * (number - 3)),
            "installment_number": number,
            "total_installments": 5,
            "purchase_date": date(2026, 10, 1),
            "card_last4": "1111",
        }
        return factories.transaction(self.card, **{**values, **extra})

    def groups(self):
        return services.installment_groups(self.owner, TODAY)

    def test_a_purchase_becomes_one_group_with_paid_remaining_and_forecasts(self) -> None:
        # CA-24.12.
        for number in range(1, 6):
            self.installment(number)
        self.installment(
            1,
            description="loja de moveis",
            amount=Decimal("100.00"),
            card_last4="1111",
            purchase_date=date(2026, 10, 1),
            total_installments=5,
        )

        (group,) = self.groups()

        self.assertEqual(
            (group.total_installments, group.paid, group.found, group.remaining), (5, 2, 5, 3)
        )
        self.assertEqual(group.amount, Decimal("100.00"))
        self.assertEqual(group.card_last4, "1111")
        self.assertEqual(group.purchase_date, date(2026, 10, 1))
        # A pendente de hoje ainda conta como próxima, mas não como prevista.
        self.assertEqual(group.next_dates, [TODAY + timedelta(days=days) for days in (0, 30, 60)])
        self.assertEqual(
            [(i.number, i.status, i.is_forecast) for i in group.installments],
            [
                (1, "POSTED", False),
                (2, "POSTED", False),
                (3, "PENDING", False),
                (4, "PENDING", True),
                (5, "PENDING", True),
            ],
        )

    def test_the_posted_version_wins_over_a_stale_pending_one(self) -> None:
        self.installment(1, status="PENDING")
        self.installment(1, status="POSTED")

        (group,) = self.groups()

        self.assertEqual([(i.number, i.status) for i in group.installments], [(1, "POSTED")])

    def test_paid_counts_up_to_the_last_posted_number(self) -> None:
        """As primeiras podem ter saído da janela do provedor."""
        self.installment(4, status="POSTED")
        self.installment(5)

        (group,) = self.groups()

        self.assertEqual((group.paid, group.found, group.remaining), (4, 2, 1))

    def test_similar_descriptions_with_other_value_date_or_card_do_not_group(self) -> None:
        self.installment(1)
        self.installment(1, amount=Decimal("101.00"))
        self.installment(1, purchase_date=date(2026, 10, 2))
        self.installment(1, card_last4="2222")
        self.installment(1, total_installments=10)
        self.installment(1, description="Loja de Móveis 2")

        self.assertEqual(len(self.groups()), 6)

    def test_only_card_purchases_in_at_least_two_installments_count(self) -> None:
        self.installment(1, total_installments=1)
        self.installment(1, installment_number=None)
        factories.transaction(
            factories.account(self.owner), installment_number=1, total_installments=3
        )
        factories.transaction(
            factories.card(self.other), installment_number=1, total_installments=3
        )

        self.assertEqual(self.groups(), [])

    def test_ongoing_purchases_come_first_by_next_date(self) -> None:
        for number in (1, 2):
            self.installment(number, description="Quitada", total_installments=2)
        self.installment(3, description="Depois", date=TODAY + timedelta(days=40))
        self.installment(3, description="Antes", date=TODAY + timedelta(days=10))

        self.assertEqual([g.description for g in self.groups()], ["Antes", "Depois", "Quitada"])


class CooldownTests(FinancesTestCase):
    def test_the_second_request_reports_the_remaining_time(self) -> None:
        self.assertIsNone(services.claim_sync_slot(self.owner))

        remaining = services.claim_sync_slot(self.owner)

        self.assertIn(remaining, (299, 300))

    def test_the_remaining_time_goes_down(self) -> None:
        services.claim_sync_slot(self.owner)
        cache.set(services.cooldown_key(self.owner), timezone.now().timestamp() - 250, 300)

        self.assertIn(services.claim_sync_slot(self.owner), (50, 51))

    def test_releasing_frees_the_slot(self) -> None:
        services.claim_sync_slot(self.owner)

        services.release_sync_slot(self.owner)

        self.assertIsNone(services.claim_sync_slot(self.owner))

    def test_the_phrase_of_the_remaining_time(self) -> None:
        for seconds, expected in (
            (300, "5 minutos"),
            (61, "1 minuto e 1 segundo"),
            (60, "1 minuto"),
            (45, "45 segundos"),
            (1, "1 segundo"),
            (125, "2 minutos e 5 segundos"),
        ):
            with self.subTest(seconds=seconds):
                self.assertEqual(services.human_wait(seconds), expected)
