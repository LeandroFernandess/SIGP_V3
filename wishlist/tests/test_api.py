"""CRUD, preço, prioridade, ordenação, soma e opções de ``/api/v1/wishlist/`` (RF14)."""

from decimal import Decimal

from django.db import IntegrityError, models, transaction
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from sections import services as sections
from wishlist.models import WishlistItem
from wishlist.tests.support import (
    SUMMARY,
    URL,
    WishlistApiTestCase,
    detail,
    make_person,
)


class CreateTests(WishlistApiTestCase):
    def test_creates_with_the_defaults_and_answers_both_value_and_label(self) -> None:
        response = self.api.post(URL, {"title": "Bicicleta"})

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "id",
                "title",
                "description",
                "link",
                "estimated_price",
                "priority",
                "priority_label",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual((body["title"], body["description"], body["link"]), ("Bicicleta", "", ""))
        self.assertIsNone(body["estimated_price"])
        self.assertEqual((body["priority"], body["priority_label"]), (2, "Média"))
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])

    def test_the_price_travels_as_a_decimal_string(self) -> None:
        for sent, expected in (
            ("1234.5", "1234.50"),
            ("0", "0.00"),
            ("9999999999.99", "9999999999.99"),
            (None, None),
        ):
            with self.subTest(sent=sent):
                response = self.api.post(
                    URL, {"title": "x", "estimated_price": sent}, format="json"
                )

                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()["estimated_price"], expected)

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.api.post(URL, {"title": "x"}).json()

        item = WishlistItem.objects.get(pk=created["id"])
        field = WishlistItem._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertIs(field.related_model, type(self.user))
        self.assertEqual(item.owner_id, self.user.pk)

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.api.post(URL, {"title": "x", "owner": other.pk, "owner_id": other.pk})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(WishlistItem.objects.get(pk=response.json()["id"]).owner, self.user)
        self.assertFalse(WishlistItem.objects.for_user(other).exists())

    def test_a_negative_price_is_refused_on_the_field(self) -> None:
        """CA-14.1."""
        for price in ("-0.01", "-100"):
            with self.subTest(price=price):
                response = self.api.post(URL, {"title": "x", "estimated_price": price})

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {"estimated_price"})

        self.assertFalse(WishlistItem.objects.exists())

    def test_a_negative_price_answers_with_the_correct_typo_fixed(self) -> None:
        """A mensagem de campo em português sai sem o erro de digitação do catálogo do DRF."""
        response = self.api.post(URL, {"title": "x", "estimated_price": "-1"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["fields"]["estimated_price"],
            ["Certifique-se de que este valor seja maior ou igual a 0."],
        )

    def test_a_negative_zero_is_stored_and_answered_as_zero(self) -> None:
        response = self.api.post(URL, {"title": "x", "estimated_price": "-0.00"})

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["estimated_price"], "0.00")
        self.assertEqual(
            WishlistItem.objects.get(pk=response.json()["id"]).estimated_price, Decimal("0.00")
        )

    def test_the_database_also_refuses_a_negative_price(self) -> None:
        """CA-14.1 sem passar pelo serializer."""
        with self.assertRaisesMessage(IntegrityError, "wishlist_item_price_not_negative"):
            with transaction.atomic():
                self.create(estimated_price=Decimal("-0.01"))

    def test_the_database_accepts_no_price_and_zero(self) -> None:
        self.create(estimated_price=None)
        self.create(estimated_price=Decimal("0"))

        self.assertEqual(WishlistItem.objects.count(), 2)

    def test_the_database_refuses_a_priority_outside_one_to_three(self) -> None:
        for priority in (0, 4):
            with (
                self.subTest(priority=priority),
                self.assertRaisesMessage(IntegrityError, "wishlist_item_priority_range"),
                transaction.atomic(),
            ):
                self.create(priority=priority)

    def test_only_http_and_https_links_are_accepted(self) -> None:
        for link in (
            "javascript:alert(1)",
            "data:text/html,x",
            "ftp://example.com/x",
            "file:///etc/passwd",
            "example.com",
        ):
            with self.subTest(link=link):
                response = self.api.post(URL, {"title": "x", "link": link})

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {"link"})

        self.assertFalse(WishlistItem.objects.exists())

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases = {
            "título ausente": ({}, "title"),
            "título vazio": ({"title": ""}, "title"),
            "título só com espaços": ({"title": "    "}, "title"),
            "título longo demais": ({"title": "a" * 201}, "title"),
            "descrição longa demais": ({"title": "x", "description": "a" * 2001}, "description"),
            "link longo demais": (
                {"title": "x", "link": "https://example.com/" + "a" * 1981},
                "link",
            ),
            "preço em palavras": ({"title": "x", "estimated_price": "caro"}, "estimated_price"),
            "preço com vírgula": ({"title": "x", "estimated_price": "1,50"}, "estimated_price"),
            "preço com três casas": ({"title": "x", "estimated_price": "1.005"}, "estimated_price"),
            "preço grande demais": (
                {"title": "x", "estimated_price": "10000000000.00"},
                "estimated_price",
            ),
            "preço NaN": ({"title": "x", "estimated_price": "NaN"}, "estimated_price"),
            "preço infinito": ({"title": "x", "estimated_price": "Infinity"}, "estimated_price"),
            "prioridade zero": ({"title": "x", "priority": 0}, "priority"),
            "prioridade quatro": ({"title": "x", "priority": 4}, "priority"),
            "prioridade em texto": ({"title": "x", "priority": "alta"}, "priority"),
            "prioridade nula": ({"title": "x", "priority": None}, "priority"),
        }
        for label, (payload, field) in cases.items():
            with self.subTest(label):
                response = self.api.post(URL, payload, format="json")

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(WishlistItem.objects.exists())

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, {"title": "x"})

        self.assertEqual(response.json()["code"], "csrf_failed")


class ModelTests(WishlistApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        item = self.create("segredo")

        self.assertEqual(str(item), f"{self.user.pk}:{item.pk}")


class EditAndDeleteTests(WishlistApiTestCase):
    def test_edits_only_what_was_sent_and_clears_the_price(self) -> None:
        item = self.create("antes", estimated_price=Decimal("10"), priority=1, description="d")

        response = self.api.patch(detail(item), {"estimated_price": None}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        item.refresh_from_db()
        self.assertIsNone(item.estimated_price)
        self.assertEqual((item.title, item.priority, item.description), ("antes", 1, "d"))

    def test_put_replaces_the_fields(self) -> None:
        item = self.create("antes")

        response = self.api.put(
            detail(item),
            {
                "title": "depois",
                "link": "https://example.com/x",
                "estimated_price": "99.90",
                "priority": 3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["priority_label"], "Baixa")
        item.refresh_from_db()
        self.assertEqual(
            (item.title, item.link, item.estimated_price, item.priority),
            ("depois", "https://example.com/x", Decimal("99.90"), 3),
        )

    def test_an_invalid_edit_changes_nothing(self) -> None:
        item = self.create("antes", estimated_price=Decimal("5"))

        response = self.api.patch(detail(item), {"estimated_price": "-1"})

        self.assertEqual(response.status_code, 400)
        item.refresh_from_db()
        self.assertEqual(item.estimated_price, Decimal("5"))

    def test_shows_one(self) -> None:
        item = self.create("um", priority=1)

        body = self.api.get(detail(item)).json()

        self.assertEqual((body["title"], body["priority_label"]), ("um", "Alta"))

    def test_deletes(self) -> None:
        item = self.create()

        self.assertEqual(self.api.delete(detail(item)).status_code, 204)
        self.assertFalse(WishlistItem.objects.exists())


class OrderingTests(WishlistApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        other = make_person("bruno@example.com")
        self.create("viagem", priority=1, estimated_price=Decimal("3000"))
        self.create("Abajur", priority=3, estimated_price=Decimal("80"))
        self.create("bicicleta", priority=1, estimated_price=Decimal("1500"))
        self.create("Curso", priority=2, estimated_price=None)
        self.create("de Bruno", priority=1, estimated_price=Decimal("1"), owner=other)

    def titles(self, query: str = "") -> list[str]:
        response = self.api.get(f"{URL}{query}")
        self.assertEqual(response.status_code, 200, response.content)
        return [row["title"] for row in response.json()["results"]]

    def test_by_priority_then_title_is_the_default(self) -> None:
        expected = ["bicicleta", "viagem", "Curso", "Abajur"]

        self.assertEqual(self.titles(), expected)
        self.assertEqual(self.titles("?ordering=priority"), expected)
        self.assertEqual(self.titles("?ordering="), expected)

    def test_by_price_with_the_unpriced_last_both_ways(self) -> None:
        self.assertEqual(self.titles("?ordering=price"), ["Abajur", "bicicleta", "viagem", "Curso"])
        self.assertEqual(
            self.titles("?ordering=-price"), ["viagem", "bicicleta", "Abajur", "Curso"]
        )

    def test_an_unknown_ordering_answers_400_on_the_field(self) -> None:
        for value in ("title", "owner", "-priority"):
            with self.subTest(value=value):
                response = self.api.get(f"{URL}?ordering={value}")

                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()["fields"]), {"ordering"})

    def test_the_options_give_priorities_and_orderings_with_their_labels(self) -> None:
        body = self.api.get(f"{URL}options/").json()

        self.assertEqual(
            body,
            {
                "priorities": [
                    {"value": 1, "label": "Alta"},
                    {"value": 2, "label": "Média"},
                    {"value": 3, "label": "Baixa"},
                ],
                "orderings": [
                    {"value": "priority", "label": "Prioridade"},
                    {"value": "price", "label": "Menor preço"},
                    {"value": "-price", "label": "Maior preço"},
                ],
            },
        )


class SummaryTests(WishlistApiTestCase):
    """CA-14.1: a soma vem do servidor, em ``Decimal``."""

    def summary(self) -> dict[str, object]:
        response = self.api.get(SUMMARY)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_adds_only_the_users_prices(self) -> None:
        other = make_person("bruno@example.com")
        for price in ("0.10", "0.20", "1000.00"):
            self.create(estimated_price=Decimal(price))
        self.create(estimated_price=None)
        self.create(estimated_price=Decimal("5000"), owner=other)

        # 0,10 + 0,20 em float daria 0,30000000000000004.
        self.assertEqual(self.summary(), {"total": "1000.30", "count": 4, "priced": 3})

    def test_without_items_or_prices_the_total_is_zero(self) -> None:
        self.assertEqual(self.summary(), {"total": "0.00", "count": 0, "priced": 0})

        self.create()

        self.assertEqual(self.summary(), {"total": "0.00", "count": 1, "priced": 0})

    def test_covers_every_page_and_may_pass_the_size_of_one_price(self) -> None:
        for _ in range(25):
            self.create(estimated_price=Decimal("9999999999.99"))

        self.assertEqual(self.summary(), {"total": "249999999999.75", "count": 25, "priced": 25})

    def test_takes_the_same_queries_whatever_the_number_of_items(self) -> None:
        with self.assertNumQueries(2):  # seção ativa e a soma
            self.api.get(SUMMARY)
        for index in range(30):
            self.create(f"item {index}", estimated_price=Decimal("1"))

        with self.assertNumQueries(2):
            self.api.get(SUMMARY)


class PaginationTests(WishlistApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeiro")
        with self.assertNumQueries(3):  # seção ativa, contagem e a página
            self.api.get(URL)
        for index in range(24):
            self.create(f"item {index:02}", estimated_price=Decimal(index))

        with self.assertNumQueries(3):
            first = self.api.get(f"{URL}?ordering=price").json()
        second = self.api.get(f"{URL}?ordering=price&page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        rows = first["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in rows}), 25)


class AccessTests(WishlistApiTestCase):
    def urls(self) -> list[tuple[str, str]]:
        item = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", SUMMARY),
            ("get", f"{URL}options/"),
            ("get", detail(item)),
            ("put", detail(item)),
            ("patch", detail(item)),
            ("delete", detail(item)),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method, url in self.urls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, {"title": "x"}, format="json")

                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["code"], code)

    def test_without_a_session_401(self) -> None:
        self.assert_refused(APIClient(), 401, "not_authenticated")

    def test_with_the_onboarding_pending_403(self) -> None:
        client = APIClient()
        client.force_authenticate(make_user("novo@example.com"))

        self.assert_refused(client, 403, "onboarding_required")

    def test_with_the_section_disabled_403(self) -> None:
        sections.set_enabled_sections(self.user, [])

        self.assert_refused(self.api, 403, "section_inactive")
