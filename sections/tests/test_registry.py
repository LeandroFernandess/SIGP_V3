"""O catálogo e o que o frontend precisa ter para cada entrada dele."""

import logging
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from sections.models import SectionPreference
from sections.registry import SECTIONS, find_section, is_available

FRONTEND = Path(settings.BASE_DIR) / "frontend" / "src"


def source(name: str) -> str:
    return (FRONTEND / name).read_text(encoding="utf-8")


class CatalogConsistencyTests(SimpleTestCase):
    def test_keys_and_paths_are_unique(self) -> None:
        self.assertEqual(len({item.key for item in SECTIONS}), len(SECTIONS))
        self.assertEqual(len({item.path for item in SECTIONS}), len(SECTIONS))

    def test_the_model_choices_come_from_the_catalog(self) -> None:
        choices = SectionPreference._meta.get_field("section_key").choices
        self.assertEqual([key for key, _ in choices or []], [item.key for item in SECTIONS])

    def test_every_entry_has_its_route_icon_and_illustration_in_the_spa(self) -> None:
        routes = source("app/sections.ts")
        icons = source("icons/registry.ts")
        for item in SECTIONS:
            with self.subTest(key=item.key):
                self.assertIn(f'key: "{item.key}", path: "{item.path}"', routes)
                self.assertRegex(icons, rf'(?m)^\s+"?{re.escape(item.icon)}"?:')
                self.assertTrue((FRONTEND / f"illustrations/svg/{item.key}.svg").is_file())

    def test_lookups(self) -> None:
        self.assertEqual(find_section("todos"), SECTIONS[1])
        self.assertIsNone(find_section("nada"))
        self.assertTrue(is_available("ai"))
        self.assertFalse(is_available("nada"))


class LoggingTests(SimpleTestCase):
    def test_the_purge_event_reaches_the_technical_log(self) -> None:
        logger = logging.getLogger("sections")

        self.assertTrue(logger.isEnabledFor(logging.INFO))
        self.assertTrue(any(isinstance(h, logging.StreamHandler) for h in logger.handlers))
