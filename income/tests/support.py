"""Base dos testes de Renda mensal: uma pessoa com a seção ativa e o cliente dela."""

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections

URL = "/api/v1/income/salary/"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["income"])
    return user


class SalaryApiTestCase(TestCase):
    def setUp(self) -> None:
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
