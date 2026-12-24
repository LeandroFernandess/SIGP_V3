"""Impacto e exclusão das tarefas ao desativar a seção (D-09, CA-03.8)."""

from django.utils import timezone
from rest_framework.test import APIClient

from sections import services as sections
from sections.purge import get_section_data
from todos.models import Todo
from todos.section_data import TodoData
from todos.tests.support import TodoApiTestCase, make_person

IMPACT = "/api/v1/sections/todos/impact/"
SECTIONS = "/api/v1/sections/"


class SectionDataTests(TodoApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.create("segredo do cofre", owner=self.other)
        self.create("segredo da Ana")
        self.create("outra", is_completed=True, completed_at=timezone.now())

    def test_the_app_registers_its_handler(self) -> None:
        self.assertIsInstance(get_section_data("todos"), TodoData)

    def test_the_impact_counts_only_the_users_tasks_and_never_shows_content(self) -> None:
        body = self.api.get(IMPACT).json()

        self.assertEqual((body["has_data"], body["records"], body["files"]), (True, 2, 0))
        self.assertEqual(body["details"], ["2 tarefas"])
        self.assertNotIn("segredo", str(body))

    def test_the_impact_line_is_singular_for_one(self) -> None:
        Todo.objects.for_user(self.user).filter(title="outra").delete()

        self.assertEqual(TodoData().impact(self.user).details, ("1 tarefa",))

    def test_the_impact_of_someone_without_tasks_has_no_lines(self) -> None:
        impact = TodoData().impact(make_person("carla@example.com"))

        self.assertEqual((impact.records, impact.details), (0, ()))

    def test_disabling_purges_only_this_users_tasks_and_reactivating_starts_empty(self) -> None:
        refused = self.api.put(SECTIONS, {"enabled": []}, format="json")
        self.assertEqual(refused.json()["code"], "confirm_delete_required")
        self.assertEqual(Todo.objects.count(), 3)

        with (
            self.assertLogs("sections", "INFO") as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.api.put(
                SECTIONS, {"enabled": [], "confirm_delete": ["todos"]}, format="json"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Todo.objects.for_user(self.user).count(), 0)
        self.assertEqual(Todo.objects.for_user(self.other).count(), 1)
        self.assertEqual(
            logs.output,
            [f"INFO:sections:sections.purge user={self.user.pk} section=todos rows=2 files=0"],
        )
        sections.set_enabled_sections(self.user, ["todos"])
        client = APIClient()
        client.force_authenticate(self.user)
        self.assertEqual(client.get("/api/v1/todos/").json()["count"], 0)
