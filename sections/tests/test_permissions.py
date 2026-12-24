"""CA-03.1 e CA-03.4 no lado da API, com um endpoint de domínio de teste."""

from typing import Any

from django.test import TestCase, override_settings
from django.urls import include, path
from django.utils import timezone
from rest_framework import serializers
from rest_framework.routers import SimpleRouter
from rest_framework.test import APIClient

from base.api import OwnedViewSet, section_is_enabled
from base.tests.utils import make_user
from sections import services
from sections.models import SectionPreference


class RowSerializer(serializers.ModelSerializer[SectionPreference]):
    class Meta:
        model = SectionPreference
        fields = ["id"]


class VaultViewSet(OwnedViewSet):
    queryset = SectionPreference.objects.all()
    serializer_class = RowSerializer
    section_key = "vault"


router = SimpleRouter()
router.register("api/v1/vault", VaultViewSet, basename="vault")
urlpatterns: list[Any] = [path("", include(router.urls))]


@override_settings(ROOT_URLCONF=__name__)
class DomainEndpointTests(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def get(self) -> Any:
        return self.api.get("/api/v1/vault/")

    def test_a_new_user_is_told_to_finish_the_onboarding(self) -> None:
        response = self.get()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "onboarding_required")

    def test_an_inactive_section_is_refused_and_an_active_one_answers(self) -> None:
        services.set_enabled_sections(self.user, ["todos"])

        response = self.get()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "section_inactive")

        services.set_enabled_sections(self.user, ["todos", "vault"])
        self.assertEqual(self.get().status_code, 200)

        services.set_enabled_sections(self.user, ["todos"])
        self.assertEqual(self.get().json()["code"], "section_inactive")

    def test_another_users_choice_does_not_open_the_section(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        services.set_enabled_sections(other, ["vault"])
        services.set_enabled_sections(self.user, [])

        self.assertEqual(self.get().json()["code"], "section_inactive")
        self.assertTrue(section_is_enabled(other, "vault"))
        self.assertFalse(section_is_enabled(self.user, "vault"))
