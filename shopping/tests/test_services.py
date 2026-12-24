"""As escritas passam pela trava da seção, mesmo chamadas fora da API."""

from django.http import Http404

from sections import services as sections
from sections.models import SectionPreference
from shopping import services
from shopping.models import ShoppingItem
from shopping.tests.support import ShoppingApiTestCase, make_person


class SectionDisabledTests(ShoppingApiTestCase):
    def test_every_write_is_refused_once_the_section_is_off(self) -> None:
        item = self.create("fica", is_purchased=True)
        # Só a preferência: o registro fica, para as ações terem o que atingir.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)
        writes = {
            "criar": lambda: services.create_item(self.user, {"name": "x"}),
            "editar": lambda: services.update_item(self.user, item.pk, {"name": "x"}),
            "excluir": lambda: services.delete_item(self.user, item.pk),
            "comprar": lambda: services.set_purchased(self.user, item.pk, True),
            "descomprar": lambda: services.set_purchased(self.user, item.pk, False),
            "limpar": lambda: services.clear_purchased(self.user),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(sections.SectionInactive):
                write()

        self.assertEqual(
            list(ShoppingItem.objects.values_list("name", "is_purchased")), [("fica", True)]
        )


class OwnershipTests(ShoppingApiTestCase):
    def test_a_write_on_someone_elses_record_is_not_found(self) -> None:
        other = make_person("bruno@example.com")
        item = self.create("de Bruno", owner=other)
        writes = {
            "editar": lambda: services.update_item(self.user, item.pk, {"name": "x"}),
            "excluir": lambda: services.delete_item(self.user, item.pk),
            "comprar": lambda: services.set_purchased(self.user, item.pk, True),
        }
        for name, write in writes.items():
            with self.subTest(name), self.assertRaises(Http404):
                write()

        item.refresh_from_db()
        self.assertEqual((item.name, item.is_purchased), ("de Bruno", False))

    def test_editing_a_record_deleted_meanwhile_does_not_recreate_it(self) -> None:
        item = self.create("some")
        pk = item.pk
        services.delete_item(self.user, pk)

        with self.assertRaises(Http404):
            services.update_item(self.user, pk, {"name": "de volta"})

        self.assertFalse(ShoppingItem.objects.exists())
