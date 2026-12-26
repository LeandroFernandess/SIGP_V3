"""A fixture do catálogo que o E2E carrega: um modelo que serve para ler laudos."""

from django.conf import settings
from django.core.management import call_command

from ai import services
from ai.tests.support import AITestCase


class E2EFixtureTests(AITestCase):
    def test_it_offers_a_model_for_pdf_and_image(self) -> None:
        call_command("loaddata", settings.BASE_DIR / "frontend/e2e/ai-models.json", verbosity=0)
        chosen = services.select_model(self.user, needs_pdf=True, needs_image=True)
        self.assertTrue(chosen.zero_retention and chosen.is_default)
