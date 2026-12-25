"""As escritas passam pela trava da seção, mesmo chamadas fora da API."""

from django.http import Http404

from sections import services as sections
from sections.models import SectionPreference
from wishlist import services
from wishlist.models import WishlistItem
from wishlist.tests.support import WishlistApiTestCase, make_person


class SectionDisabledTests(WishlistApiTestCase):
    def test_every_write_is_refused_once_the_section_is_off(self) -> None:
        item = self.create("fica")
        # Só a preferência: o registro fica, para as ações terem o que atingir.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)
        writes = {
            "criar": lambda: services.create_item(self.user, {"title": "x"}),
            "editar": lambda: services.update_item(self.user, item.pk, {"title": "x"}),
            "excluir": lambda: services.delete_item(self.user, item.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(sections.SectionInactive):
                write()

        self.assertEqual(list(WishlistItem.objects.values_list("title", flat=True)), ["fica"])


class OwnershipTests(WishlistApiTestCase):
    def test_a_write_on_someone_elses_record_is_not_found(self) -> None:
        other = make_person("bruno@example.com")
        item = self.create("de Bruno", owner=other)
        writes = {
            "editar": lambda: services.update_item(self.user, item.pk, {"title": "x"}),
            "excluir": lambda: services.delete_item(self.user, item.pk),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(Http404):
                write()

        item.refresh_from_db()
        self.assertEqual(item.title, "de Bruno")

    def test_editing_a_record_deleted_meanwhile_does_not_recreate_it(self) -> None:
        item = self.create("some")
        pk = item.pk
        services.delete_item(self.user, pk)

        with self.assertRaises(Http404):
            services.update_item(self.user, pk, {"title": "de volta"})

        self.assertFalse(WishlistItem.objects.exists())
