"""``GET`` e ``PUT /api/v1/income/salary/`` (RF09, CA-09.1 a CA-09.3)."""

from datetime import UTC, datetime
from decimal import Decimal
from unittest import mock

from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from income.models import MonthlySalary
from income.serializers import SalaryUpdateSerializer
from income.tests.support import URL, SalaryApiTestCase, make_person
from sections import services as sections


class EmptySalaryTests(SalaryApiTestCase):
    def test_without_a_salary_get_returns_nulls(self) -> None:
        response = self.api.get(URL)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json(), {"amount": None, "updated_at": None})
        self.assertFalse(MonthlySalary.objects.exists())


class SaveSalaryTests(SalaryApiTestCase):
    def test_ca_09_1_put_saves_and_answers_the_decimal_as_text(self) -> None:
        response = self.api.put(URL, {"amount": "4250.50"}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(set(body), {"amount", "updated_at"})
        self.assertEqual(body["amount"], "4250.50")
        self.assertTrue(body["updated_at"])
        salary = MonthlySalary.objects.get(owner=self.user)
        self.assertEqual(salary.amount, Decimal("4250.50"))

        self.assertEqual(self.api.get(URL).json(), body)

    def test_the_salary_goes_as_a_decimal_string_never_a_float(self) -> None:
        self.assertEqual(self.api.put(URL, {"amount": "4250.5"}).json()["amount"], "4250.50")
        self.assertEqual(self.api.put(URL, {"amount": "4250"}).json()["amount"], "4250.00")

    def test_the_largest_value_fits_the_column(self) -> None:
        response = self.api.put(URL, {"amount": "9999999999.99"})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["amount"], "9999999999.99")

    def test_ca_09_3_saving_again_replaces_the_only_record(self) -> None:
        first = self.api.put(URL, {"amount": "4250.50"}).json()

        second = self.api.put(URL, {"amount": "5000.00"}).json()

        self.assertEqual(MonthlySalary.objects.filter(owner=self.user).count(), 1)
        salary = MonthlySalary.objects.get(owner=self.user)
        self.assertEqual(salary.amount, Decimal("5000.00"))
        self.assertEqual(second["amount"], "5000.00")
        self.assertNotEqual(second["updated_at"], first["updated_at"])
        self.assertEqual(self.api.get(URL).json()["amount"], "5000.00")

    def test_ca_09_2_zero_and_negative_are_refused_on_the_field(self) -> None:
        for amount in ("0", "0.00", "-0.00", "-0.01", "-10"):
            with self.subTest(amount=amount):
                response = self.api.put(URL, {"amount": amount})

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(
                    response.json()["fields"], {"amount": ["Informe um valor maior que zero."]}
                )

        self.assertFalse(MonthlySalary.objects.exists())

    def test_the_serializer_alone_also_refuses_non_positive(self) -> None:
        serializer = SalaryUpdateSerializer(data={"amount": "0.00"})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"amount": ["Informe um valor maior que zero."]})

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        cases = {
            "ausente": {},
            "vazio": {"amount": ""},
            "texto": {"amount": "muito"},
            "três casas": {"amount": "10.123"},
            "acima da coluna": {"amount": "10000000000.00"},
        }
        for label, payload in cases.items():
            with self.subTest(label):
                response = self.api.put(URL, payload)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {"amount"})

        self.assertFalse(MonthlySalary.objects.exists())

    def test_the_owner_sent_by_the_client_is_ignored(self) -> None:
        other = make_person("bruno@example.com")

        response = self.api.put(URL, {"amount": "4250.50", "owner": other.pk, "owner_id": other.pk})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(MonthlySalary.objects.get().owner, self.user)
        self.assertFalse(MonthlySalary.objects.for_user(other).exists())

    def test_the_model_refuses_non_positive_and_a_second_record(self) -> None:
        for amount in ("0.00", "-1.00"):
            with self.subTest(amount=amount), self.assertRaises(IntegrityError):
                with transaction.atomic():
                    MonthlySalary.objects.create(owner=self.user, amount=Decimal(amount))

        MonthlySalary.objects.create(owner=self.user, amount=Decimal("100.00"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            MonthlySalary.objects.create(owner=self.user, amount=Decimal("200.00"))

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.put(URL, {"amount": "4250.50"}, content_type="application/json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")

    def test_one_person_s_salary_is_invisible_and_untouched_for_another(self) -> None:
        self.api.put(URL, {"amount": "4250.50"})
        other = make_person("bruno@example.com")
        theirs = APIClient()
        theirs.force_authenticate(other)

        self.assertEqual(theirs.get(URL).json(), {"amount": None, "updated_at": None})

        self.assertEqual(theirs.put(URL, {"amount": "9000.00"}).status_code, 200)
        self.assertEqual(MonthlySalary.objects.get(owner=self.user).amount, Decimal("4250.50"))
        self.assertEqual(MonthlySalary.objects.get(owner=other).amount, Decimal("9000.00"))
        self.assertEqual(MonthlySalary.objects.count(), 2)

    def test_the_record_names_only_ids(self) -> None:
        salary = MonthlySalary.objects.create(owner=self.user, amount=Decimal("4250.50"))

        self.assertEqual(str(salary), f"{self.user.pk}:{salary.pk}")


class SalaryAccessTests(SalaryApiTestCase):
    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method in ("get", "put"):
            with self.subTest(method=method):
                response = getattr(client, method)(URL, {"amount": "4250.50"}, format="json")

                self.assertEqual(response.status_code, status, response.content)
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

    def test_updated_at_moves_with_the_clock(self) -> None:
        moment = datetime(2026, 12, 25, 15, 0, tzinfo=UTC)

        with mock.patch("django.utils.timezone.now", return_value=moment):
            first = self.api.put(URL, {"amount": "4250.50"}).json()

        self.assertEqual(first["updated_at"], "2026-12-25T12:00:00-03:00")
