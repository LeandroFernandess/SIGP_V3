"""CRUD, contadores, agrupamento e ações de ``/api/v1/shopping/`` (RF08)."""

from django.db import IntegrityError, models, transaction
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from sections import services as sections
from shopping.models import ShoppingItem
from shopping.tests.support import CLEAR, URL, ShoppingApiTestCase, detail, make_person


class CreateTests(ShoppingApiTestCase):
    def test_creates_with_the_defaults_and_answers_both_value_and_label(self) -> None:
        response = self.api.post(URL, {"name": "Leite"})

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "id",
                "name",
                "quantity",
                "category",
                "category_label",
                "is_purchased",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual((body["name"], body["quantity"]), ("Leite", 1))
        self.assertEqual((body["category"], body["category_label"]), ("other", "Outros"))
        self.assertIs(body["is_purchased"], False)
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.api.post(URL, {"name": "x"}).json()

        item = ShoppingItem.objects.get(pk=created["id"])
        field = ShoppingItem._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertIs(field.related_model, type(self.user))
        self.assertEqual(item.owner_id, self.user.pk)

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.api.post(URL, {"name": "x", "owner": other.pk, "owner_id": other.pk})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(ShoppingItem.objects.get(pk=response.json()["id"]).owner, self.user)
        self.assertFalse(ShoppingItem.objects.for_user(other).exists())

    def test_purchase_cannot_be_written_directly(self) -> None:
        response = self.api.post(URL, {"name": "x", "is_purchased": True})

        self.assertIs(response.json()["is_purchased"], False)

    def test_quantity_zero_or_less_is_refused(self) -> None:
        """CA-08.1."""
        for quantity in (0, -1):
            with self.subTest(quantity=quantity):
                response = self.api.post(URL, {"name": "x", "quantity": quantity})

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {"quantity"})

        self.assertFalse(ShoppingItem.objects.exists())

    def test_the_database_also_refuses_quantity_zero(self) -> None:
        """CA-08.1 sem passar pelo serializer."""
        with self.assertRaisesMessage(IntegrityError, "shopping_item_quantity_min"):
            with transaction.atomic():
                self.create(quantity=0)

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases = {
            "nome ausente": ({}, "name"),
            "nome vazio": ({"name": ""}, "name"),
            "nome só com espaços": ({"name": "    "}, "name"),
            "nome longo demais": ({"name": "a" * 101}, "name"),
            "quantidade quebrada": ({"name": "x", "quantity": "1.5"}, "quantity"),
            "quantidade que não é número": ({"name": "x", "quantity": "duas"}, "quantity"),
            "quantidade que não cabe no banco": ({"name": "x", "quantity": 2**31}, "quantity"),
            "categoria inventada": ({"name": "x", "category": "lazer"}, "category"),
        }
        for label, (payload, field) in cases.items():
            with self.subTest(label):
                response = self.api.post(URL, payload)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(ShoppingItem.objects.exists())

    def test_the_longest_accepted_name_and_the_trimmed_one(self) -> None:
        self.assertEqual(self.api.post(URL, {"name": "a" * 100}).status_code, 201)

        self.assertEqual(self.api.post(URL, {"name": "  Pão  "}).json()["name"], "Pão")

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, {"name": "x"})

        self.assertEqual(response.json()["code"], "csrf_failed")


class ModelTests(ShoppingApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        item = self.create("segredo")

        self.assertEqual(str(item), f"{self.user.pk}:{item.pk}")


class EditAndDeleteTests(ShoppingApiTestCase):
    def test_edits_and_keeps_the_purchase_out_of_reach(self) -> None:
        item = self.create("antes", category="food")

        response = self.api.patch(
            detail(item), {"name": "depois", "quantity": 3, "is_purchased": True}
        )

        self.assertEqual(response.status_code, 200, response.content)
        item.refresh_from_db()
        self.assertEqual((item.name, item.quantity, item.category), ("depois", 3, "food"))
        self.assertFalse(item.is_purchased)

    def test_put_replaces_the_fields(self) -> None:
        item = self.create("antes", quantity=5)

        response = self.api.put(detail(item), {"name": "depois", "quantity": 2, "category": "pets"})

        self.assertEqual(response.status_code, 200, response.content)
        item.refresh_from_db()
        self.assertEqual((item.name, item.quantity, item.category), ("depois", 2, "pets"))

    def test_an_invalid_edit_changes_nothing(self) -> None:
        item = self.create("antes", quantity=4)

        response = self.api.patch(detail(item), {"quantity": 0})

        self.assertEqual(response.status_code, 400)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 4)

    def test_deletes(self) -> None:
        item = self.create()

        self.assertEqual(self.api.delete(detail(item)).status_code, 204)
        self.assertFalse(ShoppingItem.objects.exists())


class PurchaseTests(ShoppingApiTestCase):
    def test_marks_and_unmarks(self) -> None:
        item = self.create()

        marked = self.api.post(detail(item, "purchase"))
        self.assertEqual(marked.status_code, 200, marked.content)
        self.assertIs(marked.json()["is_purchased"], True)
        self.assertIs(self.api.post(detail(item, "purchase")).json()["is_purchased"], True)

        unmarked = self.api.post(detail(item, "unpurchase"))
        self.assertIs(unmarked.json()["is_purchased"], False)
        item.refresh_from_db()
        self.assertFalse(item.is_purchased)


class ClearPurchasedTests(ShoppingApiTestCase):
    """CA-08.2."""

    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.create("comprado", is_purchased=True)
        self.create("outro comprado", is_purchased=True)
        self.create("a comprar")
        self.create("comprado de Bruno", is_purchased=True, owner=self.other)
        self.create("a comprar de Bruno", owner=self.other)

    def names(self) -> list[str]:
        return sorted(ShoppingItem.objects.values_list("name", flat=True))

    def test_removes_only_the_users_purchased_items(self) -> None:
        response = self.api.post(CLEAR)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json(), {"removed": 2})
        self.assertEqual(self.names(), ["a comprar", "a comprar de Bruno", "comprado de Bruno"])

    def test_without_purchased_items_removes_nothing(self) -> None:
        self.api.post(CLEAR)

        self.assertEqual(self.api.post(CLEAR).json(), {"removed": 0})

    def test_only_post_clears(self) -> None:
        for method in ("get", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.api, method)(CLEAR)

                self.assertEqual(response.status_code, 405)

        self.assertEqual(len(self.names()), 5)


class ListTests(ShoppingApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        other = make_person("bruno@example.com")
        self.create("Sabão", category="cleaning")
        self.create("banana", category="food", is_purchased=True)
        self.create("Ração", category="pets")
        self.create("Arroz", category="food")
        self.create("Suco", category="drinks")
        self.create("de Bruno", category="food", owner=other)

    def test_lists_only_the_users_items_grouped_by_category_in_catalog_order(self) -> None:
        response = self.api.get(URL)

        rows = response.json()["results"]
        self.assertEqual(
            [(row["category"], row["name"]) for row in rows],
            [
                ("food", "Arroz"),
                ("food", "banana"),
                ("drinks", "Suco"),
                ("cleaning", "Sabão"),
                ("pets", "Ração"),
            ],
        )

    def test_purchasing_an_item_does_not_move_it(self) -> None:
        before = [row["id"] for row in self.api.get(URL).json()["results"]]

        item = ShoppingItem.objects.get(name="Arroz")
        self.api.post(detail(item, "purchase"))

        self.assertEqual([row["id"] for row in self.api.get(URL).json()["results"]], before)

    def test_the_counters_cover_every_item_of_the_user_only(self) -> None:
        response = self.api.get(f"{URL}counters/")

        self.assertEqual(response.json(), {"total": 5, "pending": 4, "purchased": 1})

    def test_the_counters_of_someone_without_items_are_zero(self) -> None:
        self.api.force_authenticate(make_person("carla@example.com"))

        self.assertEqual(
            self.api.get(f"{URL}counters/").json(), {"total": 0, "pending": 0, "purchased": 0}
        )

    def test_the_options_give_every_category_with_its_label(self) -> None:
        body = self.api.get(f"{URL}options/").json()

        self.assertEqual(
            [item["label"] for item in body["categories"]],
            [
                "Alimentos",
                "Bebidas",
                "Limpeza",
                "Higiene",
                "Farmácia",
                "Vestuário",
                "Eletrônicos",
                "Animais",
                "Outros",
            ],
        )


class PaginationTests(ShoppingApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeiro", category="food")
        with self.assertNumQueries(3):  # seção ativa, contagem e a página
            self.api.get(URL)
        for index in range(12):
            self.create(f"item {index:02}", category="pets")
            self.create(f"item {index:02}", category="food")

        with self.assertNumQueries(3):
            first = self.api.get(URL).json()
        second = self.api.get(f"{URL}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        rows = first["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in rows}), 25)
        # O agrupamento continua de uma página para a outra.
        self.assertEqual([row["category"] for row in rows], ["food"] * 13 + ["pets"] * 12)


class AccessTests(ShoppingApiTestCase):
    def urls(self) -> list[tuple[str, str]]:
        item = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", f"{URL}counters/"),
            ("get", f"{URL}options/"),
            ("post", CLEAR),
            ("get", detail(item)),
            ("put", detail(item)),
            ("patch", detail(item)),
            ("delete", detail(item)),
            ("post", detail(item, "purchase")),
            ("post", detail(item, "unpurchase")),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method, url in self.urls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, {"name": "x"}, format="json")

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
