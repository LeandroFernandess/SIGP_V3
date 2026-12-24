"""CRUD, filtros, contadores e ações de ``/api/v1/todos/`` (RF07)."""

from datetime import datetime, timedelta
from typing import cast
from unittest import mock

from django.db import models
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from sections import services as sections
from todos.models import Todo
from todos.tests.support import URL, TodoApiTestCase, detail, make_person


class CreateTests(TodoApiTestCase):
    def test_creates_with_the_defaults_and_answers_both_value_and_label(self) -> None:
        response = self.api.post(URL, {"title": "Renovar a CNH"})

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "id",
                "title",
                "description",
                "category",
                "category_label",
                "priority",
                "priority_label",
                "is_completed",
                "completed_at",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual(body["title"], "Renovar a CNH")
        self.assertEqual(body["description"], "")
        self.assertEqual((body["category"], body["category_label"]), ("other", "Outros"))
        self.assertEqual((body["priority"], body["priority_label"]), ("medium", "Média"))
        self.assertIs(body["is_completed"], False)
        self.assertIsNone(body["completed_at"])
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.api.post(URL, {"title": "x"}).json()

        todo = Todo.objects.get(pk=created["id"])
        field = Todo._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertIs(field.related_model, type(self.user))
        self.assertEqual(todo.owner_id, self.user.pk)

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.api.post(URL, {"title": "x", "owner": other.pk, "owner_id": other.pk})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Todo.objects.get(pk=response.json()["id"]).owner, self.user)
        self.assertFalse(Todo.objects.for_user(other).exists())

    def test_completion_cannot_be_written_directly(self) -> None:
        response = self.api.post(
            URL, {"title": "x", "is_completed": True, "completed_at": "2020-01-01T00:00:00Z"}
        )

        self.assertEqual(response.status_code, 201)
        self.assertIs(response.json()["is_completed"], False)
        self.assertIsNone(response.json()["completed_at"])

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases = {
            "título ausente": ({}, "title"),
            "título vazio": ({"title": ""}, "title"),
            "título só com espaços": ({"title": "   \t  "}, "title"),
            "título longo demais": ({"title": "a" * 201}, "title"),
            "descrição longa demais": ({"title": "x", "description": "a" * 2001}, "description"),
            "categoria inventada": ({"title": "x", "category": "lazer"}, "category"),
            "prioridade inventada": ({"title": "x", "priority": "urgente"}, "priority"),
        }
        for name, (payload, field) in cases.items():
            with self.subTest(name):
                response = self.api.post(URL, payload)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(Todo.objects.exists())

    def test_the_longest_accepted_title_and_the_trimmed_one(self) -> None:
        self.assertEqual(self.api.post(URL, {"title": "a" * 200}).status_code, 201)

        response = self.api.post(URL, {"title": "  Pagar conta  "})

        self.assertEqual(response.json()["title"], "Pagar conta")

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, {"title": "x"})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")


class ModelTests(TodoApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        todo = self.create("segredo", description="segredo")

        self.assertEqual(str(todo), f"{self.user.pk}:{todo.pk}")


class EditAndDeleteTests(TodoApiTestCase):
    def test_edits_and_keeps_completion_out_of_reach(self) -> None:
        todo = self.create("antes", category="work")

        response = self.api.patch(
            detail(todo), {"title": "depois", "priority": "high", "is_completed": True}
        )

        self.assertEqual(response.status_code, 200, response.content)
        todo.refresh_from_db()
        self.assertEqual((todo.title, todo.priority, todo.category), ("depois", "high", "work"))
        self.assertFalse(todo.is_completed)
        self.assertIsNone(todo.completed_at)

    def test_put_replaces_the_fields(self) -> None:
        todo = self.create("antes", description="velha", category="work")

        response = self.api.put(
            detail(todo), {"title": "depois", "description": "nova", "category": "health"}
        )

        self.assertEqual(response.status_code, 200, response.content)
        todo.refresh_from_db()
        self.assertEqual(
            (todo.title, todo.description, todo.category), ("depois", "nova", "health")
        )

    def test_an_invalid_edit_changes_nothing(self) -> None:
        todo = self.create("antes")

        response = self.api.patch(detail(todo), {"title": "  "})

        self.assertEqual(response.status_code, 400)
        todo.refresh_from_db()
        self.assertEqual(todo.title, "antes")

    def test_deletes(self) -> None:
        todo = self.create()

        response = self.api.delete(detail(todo))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Todo.objects.exists())


class CompletionTests(TodoApiTestCase):
    """CA-07.1."""

    def test_completing_fills_the_date_and_reopening_clears_it(self) -> None:
        todo = self.create()
        before = timezone.now()

        completed = self.api.post(detail(todo, "complete"))

        self.assertEqual(completed.status_code, 200, completed.content)
        self.assertIs(completed.json()["is_completed"], True)
        todo.refresh_from_db()
        completed_at = cast(datetime, todo.completed_at)
        self.assertGreaterEqual(completed_at, before)
        self.assertLessEqual(completed_at, timezone.now())

        reopened = self.api.post(detail(todo, "reopen"))

        self.assertEqual(reopened.status_code, 200)
        self.assertIs(reopened.json()["is_completed"], False)
        self.assertIsNone(reopened.json()["completed_at"])
        todo.refresh_from_db()
        self.assertFalse(todo.is_completed)
        self.assertIsNone(todo.completed_at)

    def test_completing_twice_keeps_the_first_date(self) -> None:
        first = timezone.now() - timedelta(days=3)
        todo = self.create(is_completed=True, completed_at=first)

        response = self.api.post(detail(todo, "complete"))

        self.assertEqual(response.status_code, 200)
        todo.refresh_from_db()
        self.assertEqual(todo.completed_at, first)

    def test_reopening_a_pending_task_is_harmless(self) -> None:
        todo = self.create()

        response = self.api.post(detail(todo, "reopen"))

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()["is_completed"], False)

    def test_editing_a_completed_task_keeps_its_completion(self) -> None:
        first = timezone.now() - timedelta(days=3)
        todo = self.create(is_completed=True, completed_at=first)

        self.api.patch(detail(todo), {"title": "novo"})

        todo.refresh_from_db()
        self.assertEqual((todo.is_completed, todo.completed_at), (True, first))


class ListTests(TodoApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        done = {"is_completed": True, "completed_at": timezone.now()}
        self.high_pending = self.create("alta pendente", priority="high", category="work")
        self.high_done = self.create("alta feita", priority="high", category="work", **done)
        self.low_pending = self.create("baixa pendente", priority="low", category="health")
        self.medium_done = self.create("média feita", **done)
        other = make_person("bruno@example.com")
        self.create("de Bruno", priority="high", owner=other)

    def titles(self, query: str = "") -> list[str]:
        response = self.api.get(f"{URL}{query}")
        self.assertEqual(response.status_code, 200, response.content)
        return [row["title"] for row in response.json()["results"]]

    def test_lists_only_the_users_own_newest_first(self) -> None:
        self.assertEqual(
            self.titles(), ["média feita", "baixa pendente", "alta feita", "alta pendente"]
        )

    def test_filters_by_status_category_and_priority(self) -> None:
        cases = {
            "?status=all": 4,
            "?status=pending": 2,
            "?status=completed": 2,
            "?category=work": 2,
            "?priority=low": 1,
            "?priority=high&category=work": 2,
            "?status=pending&category=finance": 0,
        }
        for query, total in cases.items():
            with self.subTest(query=query):
                self.assertEqual(len(self.titles(query)), total)

    def test_pending_and_high_priority(self) -> None:
        """CA-07.2."""
        self.assertEqual(self.titles("?status=pending&priority=high"), ["alta pendente"])

    def test_an_unknown_filter_value_is_refused_on_the_parameter(self) -> None:
        for name, value in (("status", "feitas"), ("category", "lazer"), ("priority", "urgente")):
            with self.subTest(name=name):
                response = self.api.get(URL, {name: value})

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {name})

    def test_the_filters_do_not_hide_a_record_from_its_detail(self) -> None:
        response = self.api.get(detail(self.high_done) + "?status=pending")

        self.assertEqual(response.status_code, 200)

    def test_the_counters_cover_every_record_of_the_user_only(self) -> None:
        response = self.api.get(f"{URL}counters/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"total": 4, "pending": 2, "completed": 2})

    def test_the_counters_of_someone_without_tasks_are_zero(self) -> None:
        self.api.force_authenticate(make_person("carla@example.com"))

        self.assertEqual(
            self.api.get(f"{URL}counters/").json(), {"total": 0, "pending": 0, "completed": 0}
        )

    def test_the_options_give_every_choice_with_its_label(self) -> None:
        response = self.api.get(f"{URL}options/")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(
            body["statuses"],
            [
                {"value": "all", "label": "Todas"},
                {"value": "pending", "label": "Pendentes"},
                {"value": "completed", "label": "Concluídas"},
            ],
        )
        self.assertEqual(
            [item["label"] for item in body["categories"]],
            [
                "Pessoal",
                "Trabalho",
                "Estudos",
                "Saúde",
                "Finanças",
                "Compras",
                "Projetos",
                "Outros",
            ],
        )
        self.assertEqual(
            body["priorities"],
            [
                {"value": "high", "label": "Alta"},
                {"value": "medium", "label": "Média"},
                {"value": "low", "label": "Baixa"},
            ],
        )


class PaginationTests(TodoApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeira")
        with self.assertNumQueries(3):  # seção ativa, contagem e a página
            self.api.get(URL)
        for index in range(24):
            self.create(f"tarefa {index}")

        with self.assertNumQueries(3):
            first = self.api.get(URL).json()
        second = self.api.get(f"{URL}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        ids = [row["id"] for row in first["results"] + second["results"]]
        self.assertEqual(len(set(ids)), 25)

    def test_records_created_in_the_same_instant_keep_a_stable_order(self) -> None:
        now = timezone.now()
        with mock.patch("django.utils.timezone.now", return_value=now):
            rows = [self.create(f"tarefa {index}") for index in range(25)]

        pages = [self.api.get(f"{URL}?page={page}").json()["results"] for page in (1, 2)]

        self.assertEqual(
            [row["id"] for page in pages for row in page], [row.pk for row in reversed(rows)]
        )


class AccessTests(TodoApiTestCase):
    def urls(self) -> list[tuple[str, str]]:
        todo = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", f"{URL}counters/"),
            ("get", f"{URL}options/"),
            ("get", detail(todo)),
            ("put", detail(todo)),
            ("patch", detail(todo)),
            ("delete", detail(todo)),
            ("post", detail(todo, "complete")),
            ("post", detail(todo, "reopen")),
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
