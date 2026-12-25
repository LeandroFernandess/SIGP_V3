"""CRUD, filtro, opções e paginação de ``/api/v1/bookmarks/`` (RF12)."""

from django.db import models
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from bookmarks.models import Bookmark
from bookmarks.tests.support import URL, BookmarkApiTestCase, detail, make_person
from sections import services as sections

SITE = "https://example.com/pagina?x=1"


class CreateTests(BookmarkApiTestCase):
    def test_creates_with_the_defaults_and_answers_both_value_and_label(self) -> None:
        response = self.api.post(URL, {"title": "Banco", "url": SITE})

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "id",
                "title",
                "url",
                "category",
                "category_label",
                "description",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual((body["title"], body["url"], body["description"]), ("Banco", SITE, ""))
        self.assertEqual((body["category"], body["category_label"]), ("other", "Outros"))
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.api.post(URL, {"title": "x", "url": SITE}).json()

        bookmark = Bookmark.objects.get(pk=created["id"])
        field = Bookmark._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertIs(field.related_model, type(self.user))
        self.assertEqual(bookmark.owner_id, self.user.pk)

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.api.post(
            URL, {"title": "x", "url": SITE, "owner": other.pk, "owner_id": other.pk}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Bookmark.objects.get(pk=response.json()["id"]).owner, self.user)
        self.assertFalse(Bookmark.objects.for_user(other).exists())

    def test_only_http_and_https_addresses_are_accepted(self) -> None:
        """CA-12.1."""
        for url in (
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "ftp://example.com/x",
            "file:///etc/passwd",
            "example.com",
            "//example.com",
        ):
            with self.subTest(url=url):
                response = self.api.post(URL, {"title": "x", "url": url})

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(
                    response.json()["fields"],
                    {"url": ["Informe um endereço completo, começando com http:// ou https://."]},
                )

        self.assertFalse(Bookmark.objects.exists())

    def test_an_edit_cannot_slip_a_script_address_in(self) -> None:
        """CA-12.1 na edição."""
        bookmark = self.create(url=SITE)

        for method in ("patch", "put"):
            with self.subTest(method=method):
                response = getattr(self.api, method)(
                    detail(bookmark), {"title": "x", "url": "javascript:alert(1)"}
                )

                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()["fields"]), {"url"})

        bookmark.refresh_from_db()
        self.assertEqual(bookmark.url, SITE)

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases = {
            "título ausente": ({"url": SITE}, "title"),
            "título vazio": ({"title": "", "url": SITE}, "title"),
            "título só com espaços": ({"title": "    ", "url": SITE}, "title"),
            "título longo demais": ({"title": "a" * 201, "url": SITE}, "title"),
            "endereço ausente": ({"title": "x"}, "url"),
            "endereço vazio": ({"title": "x", "url": ""}, "url"),
            "endereço só com espaços": ({"title": "x", "url": "   "}, "url"),
            "endereço longo demais": (
                {"title": "x", "url": "https://example.com/" + "a" * 1981},
                "url",
            ),
            "categoria inventada": ({"title": "x", "url": SITE, "category": "lazer"}, "category"),
            "descrição longa demais": (
                {"title": "x", "url": SITE, "description": "a" * 2001},
                "description",
            ),
        }
        for label, (payload, field) in cases.items():
            with self.subTest(label):
                response = self.api.post(URL, payload)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(Bookmark.objects.exists())

    def test_the_longest_accepted_values_and_the_trimmed_ones(self) -> None:
        longest = "https://example.com/" + "a" * 1980
        self.assertEqual(len(longest), 2000)
        response = self.api.post(
            URL, {"title": "a" * 200, "url": longest, "description": "b" * 2000}
        )
        self.assertEqual(response.status_code, 201, response.content)

        trimmed = self.api.post(URL, {"title": "  Pão  ", "url": f"  {SITE}  "}).json()
        self.assertEqual((trimmed["title"], trimmed["url"]), ("Pão", SITE))

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, {"title": "x", "url": SITE})

        self.assertEqual(response.json()["code"], "csrf_failed")


class ModelTests(BookmarkApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        bookmark = self.create("segredo")

        self.assertEqual(str(bookmark), f"{self.user.pk}:{bookmark.pk}")

    def test_the_index_by_owner_and_category_exists(self) -> None:
        """PRD §10.2."""
        fields = [tuple(index.fields) for index in Bookmark._meta.indexes]

        self.assertIn(("owner", "category"), fields)
        self.assertIn(("owner", "-created_at"), fields)


class EditAndDeleteTests(BookmarkApiTestCase):
    def test_edits_only_what_was_sent(self) -> None:
        bookmark = self.create("antes", category="work", description="nota")

        response = self.api.patch(detail(bookmark), {"title": "depois"})

        self.assertEqual(response.status_code, 200, response.content)
        bookmark.refresh_from_db()
        self.assertEqual(
            (bookmark.title, bookmark.category, bookmark.description), ("depois", "work", "nota")
        )

    def test_put_replaces_the_fields(self) -> None:
        bookmark = self.create("antes")

        response = self.api.put(
            detail(bookmark),
            {"title": "depois", "url": SITE, "category": "videos", "description": "ver"},
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["category_label"], "Vídeos")
        bookmark.refresh_from_db()
        self.assertEqual((bookmark.title, bookmark.url), ("depois", SITE))

    def test_shows_one(self) -> None:
        bookmark = self.create("um", category="social")

        body = self.api.get(detail(bookmark)).json()

        self.assertEqual((body["title"], body["category_label"]), ("um", "Social"))

    def test_deletes(self) -> None:
        bookmark = self.create()

        self.assertEqual(self.api.delete(detail(bookmark)).status_code, 204)
        self.assertFalse(Bookmark.objects.exists())


class ListTests(BookmarkApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        other = make_person("bruno@example.com")
        self.create("primeiro", category="work")
        self.create("segundo", category="videos")
        self.create("terceiro", category="work")
        self.create("de Bruno", category="work", owner=other)

    def titles(self, query: str = "") -> list[str]:
        response = self.api.get(f"{URL}{query}")
        self.assertEqual(response.status_code, 200, response.content)
        return [row["title"] for row in response.json()["results"]]

    def test_lists_only_the_users_links_newest_first(self) -> None:
        self.assertEqual(self.titles(), ["terceiro", "segundo", "primeiro"])

    def test_filters_by_category(self) -> None:
        self.assertEqual(self.titles("?category=work"), ["terceiro", "primeiro"])
        self.assertEqual(self.titles("?category=videos"), ["segundo"])
        self.assertEqual(self.titles("?category=studies"), [])

    def test_an_empty_filter_is_no_filter(self) -> None:
        self.assertEqual(len(self.titles("?category=")), 3)

    def test_an_unknown_category_answers_400_on_the_field(self) -> None:
        response = self.api.get(f"{URL}?category=lazer")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"category"})

    def test_the_options_give_every_category_with_its_label(self) -> None:
        body = self.api.get(f"{URL}options/").json()

        self.assertEqual(
            body,
            {
                "categories": [
                    {"value": "shopping", "label": "Compras"},
                    {"value": "entertainment", "label": "Entretenimento"},
                    {"value": "studies", "label": "Estudos"},
                    {"value": "social", "label": "Social"},
                    {"value": "work", "label": "Trabalho"},
                    {"value": "utilities", "label": "Utilitários"},
                    {"value": "videos", "label": "Vídeos"},
                    {"value": "other", "label": "Outros"},
                ]
            },
        )


class PaginationTests(BookmarkApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeiro")
        with self.assertNumQueries(3):  # seção ativa, contagem e a página
            self.api.get(URL)
        for index in range(24):
            self.create(f"link {index:02}")

        with self.assertNumQueries(3):
            first = self.api.get(URL).json()
        second = self.api.get(f"{URL}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        rows = first["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in rows}), 25)


class AccessTests(BookmarkApiTestCase):
    def urls(self) -> list[tuple[str, str]]:
        bookmark = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", f"{URL}options/"),
            ("get", detail(bookmark)),
            ("put", detail(bookmark)),
            ("patch", detail(bookmark)),
            ("delete", detail(bookmark)),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method, url in self.urls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, {"title": "x", "url": SITE}, format="json")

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
