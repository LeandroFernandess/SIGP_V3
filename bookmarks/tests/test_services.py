"""As escritas passam pela trava da seção, mesmo chamadas fora da API."""

from django.http import Http404

from bookmarks import services
from bookmarks.models import Bookmark
from bookmarks.tests.support import BookmarkApiTestCase, make_person
from sections import services as sections
from sections.models import SectionPreference

DATA = {"title": "x", "url": "https://example.org"}


class SectionDisabledTests(BookmarkApiTestCase):
    def test_every_write_is_refused_once_the_section_is_off(self) -> None:
        bookmark = self.create("fica")
        # Só a preferência: o registro fica, para as ações terem o que atingir.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)
        writes = {
            "criar": lambda: services.create_bookmark(self.user, DATA),
            "editar": lambda: services.update_bookmark(self.user, bookmark.pk, DATA),
            "excluir": lambda: services.delete_bookmark(self.user, bookmark.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(sections.SectionInactive):
                write()

        self.assertEqual(list(Bookmark.objects.values_list("title", flat=True)), ["fica"])


class OwnershipTests(BookmarkApiTestCase):
    def test_a_write_on_someone_elses_record_is_not_found(self) -> None:
        other = make_person("bruno@example.com")
        bookmark = self.create("de Bruno", owner=other)
        writes = {
            "editar": lambda: services.update_bookmark(self.user, bookmark.pk, DATA),
            "excluir": lambda: services.delete_bookmark(self.user, bookmark.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(Http404):
                write()

        bookmark.refresh_from_db()
        self.assertEqual(bookmark.title, "de Bruno")

    def test_editing_a_record_deleted_meanwhile_does_not_recreate_it(self) -> None:
        bookmark = self.create("some")
        pk = bookmark.pk
        services.delete_bookmark(self.user, pk)

        with self.assertRaises(Http404):
            services.update_bookmark(self.user, pk, {"title": "de volta"})

        self.assertFalse(Bookmark.objects.exists())
