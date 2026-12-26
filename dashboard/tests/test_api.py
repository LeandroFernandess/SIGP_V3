"""``GET /api/v1/dashboard/``: os cartões das seções ativas (RF06, CA-06.1)."""

from datetime import date
from decimal import Decimal
from typing import Any, cast
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests import samples
from base.tests.utils import make_user, use_temporary_media
from bookmarks.models import Bookmark
from dashboard import cards
from documents import services as documents
from income.models import MonthlySalary
from reminders.models import Reminder
from sections import registry
from sections import services as sections
from shopping.models import ShoppingItem
from todos.models import Todo
from wishlist.models import WishlistItem

URL = "/api/v1/dashboard/"


class DashboardTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com", onboarding_completed_at=timezone.now())
        sections.set_enabled_sections(self.user, ["todos", "shopping", "vault"])
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def add_todos(self, user: User, pending: int, completed: int = 0) -> None:
        for index in range(pending + completed):
            Todo.objects.create(owner=user, title=f"t{index}", is_completed=index >= pending)

    def add_items(self, user: User, pending: int, purchased: int = 0) -> None:
        for index in range(pending + purchased):
            ShoppingItem.objects.create(owner=user, name=f"i{index}", is_purchased=index >= pending)

    def cards(self) -> list[dict[str, Any]]:
        response = self.api.get(URL)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["cards"]


class DashboardApiTests(DashboardTestCase):
    def test_counts_only_the_pending_records_of_the_user(self) -> None:
        """CA-06.1: "3 pendentes"."""
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        self.add_todos(self.user, pending=3, completed=2)
        self.add_items(self.user, pending=2, purchased=4)
        self.add_todos(other, pending=7)
        self.add_items(other, pending=9)

        self.assertEqual(
            self.cards(),
            [
                {
                    "key": "shopping",
                    "label": "Compras",
                    "icon": "cart",
                    "path": "/compras",
                    "count": 2,
                    "summary": "2 itens a comprar",
                },
                {
                    "key": "todos",
                    "label": "Lista de tarefas",
                    "icon": "list-checks",
                    "path": "/tarefas",
                    "count": 3,
                    "summary": "3 pendentes",
                },
            ],
        )

    def test_singular_and_zero(self) -> None:
        self.add_todos(self.user, pending=1)
        self.add_items(self.user, pending=1)
        self.assertEqual(
            [card["summary"] for card in self.cards()], ["1 item a comprar", "1 pendente"]
        )

        Todo.objects.all().delete()
        ShoppingItem.objects.all().delete()

        self.assertEqual(
            [card["summary"] for card in self.cards()], ["0 itens a comprar", "0 pendentes"]
        )

    def test_a_disabled_section_has_no_card(self) -> None:
        sections.set_enabled_sections(self.user, ["shopping"])

        self.assertEqual([card["key"] for card in self.cards()], ["shopping"])

        sections.set_enabled_sections(self.user, [])
        self.assertEqual(self.cards(), [])

    def test_an_enabled_section_without_a_card_is_left_out(self) -> None:
        sections.set_enabled_sections(self.user, ["vault", "studies"])

        self.assertEqual(self.cards(), [])

    def test_the_order_is_the_catalog_one(self) -> None:
        reordered = (
            registry.find_section("todos"),
            registry.find_section("shopping"),
        )
        with mock.patch.object(registry, "SECTIONS", reordered):
            self.assertEqual([card["key"] for card in self.cards()], ["todos", "shopping"])

    def test_the_queries_do_not_grow_with_the_records(self) -> None:
        with self.assertNumQueries(3):  # seções ativas e um total por cartão
            self.api.get(URL)
        self.add_todos(self.user, pending=30)
        self.add_items(self.user, pending=30)

        with self.assertNumQueries(3):
            self.api.get(URL)

    def test_requires_a_session_and_a_completed_onboarding(self) -> None:
        anonymous = APIClient().get(URL)
        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(anonymous.json()["code"], "not_authenticated")

        client = APIClient()
        client.force_authenticate(make_user("novo@example.com"))
        response = client.get(URL)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "onboarding_required")

    def test_is_read_only(self) -> None:
        self.assertEqual(self.api.post(URL).status_code, 405)


class BookmarkAndWishlistCardTests(DashboardTestCase):
    """RF06: os cartões das seções da Sprint 7."""

    def setUp(self) -> None:
        super().setUp()
        # Fora da ordem do catálogo de propósito.
        sections.set_enabled_sections(self.user, ["wishlist", "bookmarks", "todos", "shopping"])

    def add(self, user: User, links: int, wishes: int) -> None:
        for index in range(links):
            Bookmark.objects.create(owner=user, title=f"l{index}", url="https://example.com")
        for index in range(wishes):
            WishlistItem.objects.create(owner=user, title=f"w{index}")

    def card(self, key: str) -> dict[str, Any]:
        return next(card for card in self.cards() if card["key"] == key)

    def test_counts_only_the_records_of_the_user(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        self.add(self.user, links=3, wishes=2)
        self.add(other, links=7, wishes=9)

        self.assertEqual(
            self.card("bookmarks"),
            {
                "key": "bookmarks",
                "label": "Links úteis",
                "icon": "link",
                "path": "/links",
                "count": 3,
                "summary": "3 links",
            },
        )
        self.assertEqual(
            self.card("wishlist"),
            {
                "key": "wishlist",
                "label": "Lista de desejos",
                "icon": "heart",
                "path": "/desejos",
                "count": 2,
                "summary": "2 itens",
            },
        )

    def test_singular_and_zero(self) -> None:
        self.add(self.user, links=1, wishes=1)
        self.assertEqual(self.card("bookmarks")["summary"], "1 link")
        self.assertEqual(self.card("wishlist")["summary"], "1 item")

        Bookmark.objects.all().delete()
        WishlistItem.objects.all().delete()

        self.assertEqual(self.card("bookmarks")["summary"], "0 links")
        self.assertEqual(self.card("wishlist")["summary"], "0 itens")

    def test_the_order_is_the_catalog_one(self) -> None:
        self.assertEqual(
            [card["key"] for card in self.cards()],
            ["shopping", "todos", "bookmarks", "wishlist"],
        )

    def test_a_disabled_section_has_no_card(self) -> None:
        sections.set_enabled_sections(self.user, ["wishlist"])

        self.assertEqual([card["key"] for card in self.cards()], ["wishlist"])

    def test_the_queries_do_not_grow_with_the_records(self) -> None:
        with self.assertNumQueries(5):  # seções ativas e um total por cartão
            self.api.get(URL)
        self.add(self.user, links=30, wishes=30)

        with self.assertNumQueries(5):
            self.api.get(URL)


class CardRegistryTests(SimpleTestCase):
    def test_refuses_unknown_sections_and_a_second_provider(self) -> None:
        def provider(user: User) -> cards.CardContent:
            return cards.CardContent(count=None, summary="x")

        with self.assertRaises(ImproperlyConfigured):
            cards.register_card("nada", provider)
        with self.assertRaises(ImproperlyConfigured):
            cards.register_card("todos", provider)

        current = cast(cards.CardProvider, cards.get_card("todos"))
        # Repetir o mesmo é inofensivo (``ready`` chamado de novo).
        cards.register_card("todos", current)
        self.assertIsNone(cards.get_card("vault"))


class IncomeAndReminderCardTests(DashboardTestCase):
    """RF06: os cartões de Renda mensal e Lembretes (Sprint 8)."""

    def setUp(self) -> None:
        super().setUp()
        sections.set_enabled_sections(self.user, ["income", "reminders"])

    def card(self, key: str) -> dict[str, Any]:
        return next(card for card in self.cards() if card["key"] == key)

    def add_reminder(self, user: User, title: str, last_done_on: date, **fields: Any) -> None:
        fields.setdefault("interval_value", 1)
        fields.setdefault("interval_unit", "months")
        Reminder.objects.create(owner=user, title=title, last_done_on=last_done_on, **fields)

    def test_income_card_says_when_there_is_no_salary(self) -> None:
        self.assertEqual(
            self.card("income"),
            {
                "key": "income",
                "label": "Renda mensal",
                "icon": "wallet",
                "path": "/renda",
                "count": None,
                "summary": "Sem salário cadastrado",
            },
        )

    def test_income_card_shows_the_salary_of_the_user_only(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        MonthlySalary.objects.create(owner=self.user, amount=Decimal("4250.50"))
        MonthlySalary.objects.create(owner=other, amount=Decimal("9999.99"))

        card = self.card("income")

        self.assertEqual(card["summary"], "salário mensal R$ 4.250,50")
        self.assertIsNone(card["count"])

    def test_reminders_card_counts_overdue_and_upcoming_only_of_the_user(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        # Com hoje = 25/12/2026:
        self.add_reminder(self.user, "vencido 1", date(2026, 11, 1))  # vence 01/12
        self.add_reminder(self.user, "vencido 2", date(2026, 1, 1), interval_value=3)  # 01/04
        self.add_reminder(
            self.user, "próximo", date(2026, 12, 20), interval_value=10, interval_unit="days"
        )  # 30/12: 5 dias
        self.add_reminder(self.user, "em dia", date(2026, 12, 25))  # 25/01/2027
        self.add_reminder(other, "de outro", date(2026, 1, 1))

        with mock.patch("reminders.services.today", return_value=date(2026, 12, 25)):
            card = self.card("reminders")

        self.assertEqual(
            card,
            {
                "key": "reminders",
                "label": "Lembretes",
                "icon": "bell",
                "path": "/lembretes",
                "count": 2,
                "summary": "2 vencidos, 1 próximo",
            },
        )

    def test_ca_15_3_a_reminder_due_in_five_days_appears_as_upcoming(self) -> None:
        self.add_reminder(
            self.user,
            "vence em 5 dias",
            date(2026, 12, 20),
            interval_value=10,
            interval_unit="days",
        )

        with mock.patch("reminders.services.today", return_value=date(2026, 12, 25)):
            card = self.card("reminders")

        self.assertEqual(card["summary"], "0 vencidos, 1 próximo")

    def test_singular_and_zero(self) -> None:
        with mock.patch("reminders.services.today", return_value=date(2026, 12, 25)):
            self.assertEqual(self.card("reminders")["summary"], "0 vencidos")
            self.add_reminder(self.user, "um", date(2026, 1, 1))
            self.assertEqual(self.card("reminders")["summary"], "1 vencido")

    def test_one_time_reminders_count_until_they_are_done(self) -> None:
        """CA-15.4: o único vence no próprio dia e, feito, sai da contagem."""
        self.add_reminder(
            self.user,
            "exame",
            date(2026, 12, 20),
            repeat=False,
            interval_value=None,
            interval_unit=None,
        )  # venceu em 20/12: vencido
        self.add_reminder(
            self.user,
            "consulta",
            date(2026, 12, 30),
            repeat=False,
            interval_value=None,
            interval_unit=None,
        )  # 5 dias: próximo

        with mock.patch("reminders.services.today", return_value=date(2026, 12, 25)):
            self.assertEqual(self.card("reminders")["summary"], "1 vencido, 1 próximo")

            Reminder.objects.filter(title="exame").update(done_on=date(2026, 12, 23))
            self.assertEqual(self.card("reminders")["summary"], "0 vencidos, 1 próximo")

            Reminder.objects.filter(title="consulta").update(done_on=date(2026, 12, 25))
            self.assertEqual(self.card("reminders")["summary"], "0 vencidos")

    def test_the_order_is_the_catalog_one_and_a_disabled_section_has_no_card(self) -> None:
        self.assertEqual([card["key"] for card in self.cards()], ["income", "reminders"])

        sections.set_enabled_sections(self.user, ["reminders"])

        self.assertEqual([card["key"] for card in self.cards()], ["reminders"])

    def test_the_queries_do_not_grow_with_the_records(self) -> None:
        with mock.patch("reminders.services.today", return_value=date(2026, 12, 25)):
            with self.assertNumQueries(3):  # seções ativas e uma consulta por cartão
                self.api.get(URL)
            MonthlySalary.objects.create(owner=self.user, amount=Decimal("100.00"))
            for index in range(30):
                self.add_reminder(self.user, f"l{index}", date(2026, 1, 1))
            with self.assertNumQueries(3):
                self.api.get(URL)


class DocumentCardTests(DashboardTestCase):
    def setUp(self) -> None:
        super().setUp()
        use_temporary_media(self)
        sections.set_enabled_sections(self.user, ["todos", "documents", "bookmarks"])

    def add_documents(self, user: User, count: int) -> None:
        pdf = samples.valid_samples()["pdf"]
        for index in range(count):
            documents.create_document(
                user, {"name": f"d{index}", "file": samples.upload("d.pdf", pdf)}
            )

    def card(self) -> dict[str, Any]:
        return next(card for card in self.cards() if card["key"] == "documents")

    def test_counts_only_the_documents_of_the_user(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        sections.set_enabled_sections(other, ["documents"])
        self.add_documents(self.user, 2)
        self.add_documents(other, 5)

        self.assertEqual(
            self.card(),
            {
                "key": "documents",
                "label": "Documentos",
                "icon": "folder",
                "path": "/documentos",
                "count": 2,
                "summary": "2 documentos",
            },
        )

    def test_singular_and_zero(self) -> None:
        self.assertEqual((self.card()["count"], self.card()["summary"]), (0, "0 documentos"))
        self.add_documents(self.user, 1)
        self.assertEqual(self.card()["summary"], "1 documento")

    def test_the_order_is_the_catalog_one_and_a_disabled_section_has_no_card(self) -> None:
        self.assertEqual(
            [card["key"] for card in self.cards()], ["todos", "documents", "bookmarks"]
        )

        sections.set_enabled_sections(self.user, ["todos", "bookmarks"])

        self.assertEqual([card["key"] for card in self.cards()], ["todos", "bookmarks"])
