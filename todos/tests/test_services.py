"""As escritas passam pela trava da seção, mesmo chamadas fora da API."""

from django.http import Http404

from sections import services as sections
from sections.models import SectionPreference
from todos import services
from todos.models import Todo
from todos.tests.support import TodoApiTestCase, make_person


class SectionDisabledTests(TodoApiTestCase):
    def test_every_write_is_refused_once_the_section_is_off(self) -> None:
        todo = self.create("fica")
        # Só a preferência: o registro fica, para as ações terem o que atingir.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)
        writes = {
            "criar": lambda: services.create_todo(self.user, {"title": "x"}),
            "editar": lambda: services.update_todo(self.user, todo.pk, {"title": "x"}),
            "excluir": lambda: services.delete_todo(self.user, todo.pk),
            "concluir": lambda: services.complete_todo(self.user, todo.pk),
            "reabrir": lambda: services.reopen_todo(self.user, todo.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(sections.SectionInactive):
                write()

        self.assertEqual(list(Todo.objects.values_list("title", "is_completed")), [("fica", False)])


class OwnershipTests(TodoApiTestCase):
    def test_a_write_on_someone_elses_record_is_not_found(self) -> None:
        other = make_person("bruno@example.com")
        todo = self.create("de Bruno", owner=other)
        writes = {
            "editar": lambda: services.update_todo(self.user, todo.pk, {"title": "x"}),
            "excluir": lambda: services.delete_todo(self.user, todo.pk),
            "concluir": lambda: services.complete_todo(self.user, todo.pk),
            "reabrir": lambda: services.reopen_todo(self.user, todo.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(Http404):
                write()

        todo.refresh_from_db()
        self.assertEqual((todo.title, todo.is_completed), ("de Bruno", False))

    def test_editing_a_record_deleted_meanwhile_does_not_recreate_it(self) -> None:
        todo = self.create("some")
        pk = todo.pk
        services.delete_todo(self.user, pk)

        with self.assertRaises(Http404):
            services.update_todo(self.user, pk, {"title": "de volta"})

        self.assertFalse(Todo.objects.exists())
