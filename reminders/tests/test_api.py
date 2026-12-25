"""CRUD, "Feito hoje", opções e paginação de ``/api/v1/reminders/`` (RF15)."""

from datetime import date
from typing import Any
from unittest import mock

from django.db import IntegrityError, models, transaction
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from reminders import services
from reminders.models import MAX_INTERVAL, Reminder
from reminders.tests.support import URL, ReminderApiTestCase, detail, make_person
from sections import services as sections

FIELDS = {
    "id",
    "title",
    "category",
    "category_label",
    "repeat",
    "interval_value",
    "interval_unit",
    "interval_unit_label",
    "interval_label",
    "last_done_on",
    "done_on",
    "notes",
    "next_due_on",
    "status",
    "status_label",
    "created_at",
    "updated_at",
}

VALID = {
    "title": "Trocar filtro",
    "interval_value": 1,
    "interval_unit": "months",
    "last_done_on": "2026-11-30",
}


def frozen(day: date) -> Any:
    """Congela o "hoje" do serviço de lembretes."""
    return mock.patch.object(services, "today", return_value=day)


class CreateTests(ReminderApiTestCase):
    def test_creates_with_the_defaults_and_answers_the_computed_fields(self) -> None:
        with frozen(date(2026, 12, 25)):
            response = self.api.post(URL, VALID)

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(set(body), FIELDS)
        self.assertEqual(body["title"], "Trocar filtro")
        self.assertEqual((body["category"], body["category_label"]), ("other", "Outros"))
        self.assertEqual((body["interval_unit"], body["interval_unit_label"]), ("months", "Meses"))
        self.assertEqual(body["interval_label"], "a cada 1 mês")
        self.assertEqual((body["repeat"], body["done_on"]), (True, None))
        self.assertEqual(body["notes"], "")
        # 30/11 + 1 mês = 30/12; de 25/12 faltam 5 dias.
        self.assertEqual(body["next_due_on"], "2026-12-30")
        self.assertEqual((body["status"], body["status_label"]), ("upcoming", "Próximo"))
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])

    def test_ca_15_1_the_api_computes_the_month_end(self) -> None:
        with frozen(date(2027, 1, 1)):
            response = self.api.post(
                URL,
                {
                    "title": "IPVA",
                    "interval_value": 1,
                    "interval_unit": "months",
                    "last_done_on": "2027-01-31",
                },
            )

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["next_due_on"], "2027-02-28")
        self.assertEqual(response.json()["status_label"], "Em dia")

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.api.post(URL, VALID).json()

        reminder = Reminder.objects.get(pk=created["id"])
        field = Reminder._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertEqual(reminder.owner_id, self.user.pk)

    def test_the_computed_fields_sent_by_the_client_are_ignored(self) -> None:
        payload = {**VALID, "status": "overdue", "next_due_on": "2000-01-01", "status_label": "x"}

        with frozen(date(2026, 12, 25)):
            response = self.api.post(URL, payload)

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual((body["next_due_on"], body["status"]), ("2026-12-30", "upcoming"))

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.api.post(URL, {**VALID, "owner": other.pk, "owner_id": other.pk})

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Reminder.objects.get(pk=response.json()["id"]).owner, self.user)
        self.assertFalse(Reminder.objects.for_user(other).exists())

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases: dict[str, tuple[dict[str, object], str]] = {
            "título ausente": ({**VALID, "title": None}, "title"),
            "título vazio": ({**VALID, "title": ""}, "title"),
            "título só com espaços": ({**VALID, "title": "   "}, "title"),
            "título longo demais": ({**VALID, "title": "a" * 201}, "title"),
            "categoria inventada": ({**VALID, "category": "lazer"}, "category"),
            "intervalo ausente": (
                {k: v for k, v in VALID.items() if k != "interval_value"},
                "interval_value",
            ),
            "intervalo zero": ({**VALID, "interval_value": 0}, "interval_value"),
            "intervalo negativo": ({**VALID, "interval_value": -1}, "interval_value"),
            "intervalo acima do teto": (
                {**VALID, "interval_value": MAX_INTERVAL + 1},
                "interval_value",
            ),
            "intervalo texto": ({**VALID, "interval_value": "muito"}, "interval_value"),
            "intervalo nulo em quem repete": ({**VALID, "interval_value": None}, "interval_value"),
            "unidade ausente": (
                {k: v for k, v in VALID.items() if k != "interval_unit"},
                "interval_unit",
            ),
            "unidade inventada": ({**VALID, "interval_unit": "decadas"}, "interval_unit"),
            "última vez ausente": (
                {k: v for k, v in VALID.items() if k != "last_done_on"},
                "last_done_on",
            ),
            "última vez impossível": ({**VALID, "last_done_on": "2026-02-31"}, "last_done_on"),
            "observações longas demais": ({**VALID, "notes": "a" * 2001}, "notes"),
            "lembrete único sem data": ({"title": "x", "repeat": False}, "last_done_on"),
        }
        for label, (payload, field) in cases.items():
            with self.subTest(label):
                response = self.api.post(URL, payload)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(Reminder.objects.exists())

    def test_the_manual_validators_and_the_model_constraints_agree(self) -> None:
        ok = self.api.post(
            URL, {**VALID, "title": "a" * 200, "notes": "b" * 2000, "interval_value": MAX_INTERVAL}
        )
        self.assertEqual(ok.status_code, 201, ok.content)

        for value in (0, MAX_INTERVAL + 1):
            with self.subTest(value=value), self.assertRaises(IntegrityError):
                with transaction.atomic():
                    Reminder.objects.create(
                        owner=self.user,
                        title="x",
                        interval_value=value,
                        interval_unit="days",
                        last_done_on=date(2026, 1, 1),
                    )

    def test_a_date_whose_next_due_passes_the_calendar_is_refused_on_the_field(self) -> None:
        cases = [
            ("9999-12-31", 1, "years"),
            ("9999-12-31", 1, "months"),
            ("9999-12-31", 1, "weeks"),
            ("9999-12-31", 1, "days"),
            ("9001-01-01", 1000, "years"),
        ]
        for day, value, unit in cases:
            with self.subTest(day=day, value=value, unit=unit):
                response = self.api.post(
                    URL,
                    {
                        "title": "x",
                        "interval_value": value,
                        "interval_unit": unit,
                        "last_done_on": day,
                    },
                )

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(
                    response.json()["fields"],
                    {"last_done_on": ["A data com este intervalo passa do limite do calendário."]},
                )

        self.assertFalse(Reminder.objects.exists())

    def test_patching_into_an_overflowing_combination_is_refused(self) -> None:
        reminder = self.create("x", last_done_on=date(2026, 1, 1))

        response = self.api.patch(detail(reminder), {"last_done_on": "9999-12-31"})

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(set(response.json()["fields"]), {"last_done_on"})
        reminder.refresh_from_db()
        self.assertEqual(reminder.last_done_on, date(2026, 1, 1))

        near = self.create("y", last_done_on=date(9999, 1, 1))
        response = self.api.patch(detail(near), {"interval_value": 1000, "interval_unit": "years"})

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(set(response.json()["fields"]), {"last_done_on"})
        near.refresh_from_db()
        self.assertEqual(near.interval_value, 1)

    def test_a_one_time_reminder_has_no_interval_and_is_due_on_its_own_date(self) -> None:
        """CA-15.4: o lembrete único não tem intervalo e vence no próprio dia."""
        with frozen(date(2026, 12, 25)):
            response = self.api.post(
                URL,
                {
                    "title": "Teste ergométrico",
                    "category": "health",
                    "repeat": False,
                    "last_done_on": "2026-12-30",
                },
            )

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual((body["repeat"], body["done_on"]), (False, None))
        self.assertIsNone(body["interval_value"])
        self.assertIsNone(body["interval_unit"])
        self.assertIsNone(body["interval_unit_label"])
        self.assertEqual(body["interval_label"], "única vez")
        self.assertEqual(body["next_due_on"], "2026-12-30")
        self.assertEqual((body["status"], body["status_label"]), ("upcoming", "Próximo"))

    def test_a_one_time_reminder_drops_any_interval_sent(self) -> None:
        response = self.api.post(
            URL,
            {
                "title": "Abrir conta",
                "repeat": False,
                "interval_value": 5,
                "interval_unit": "months",
                "last_done_on": "2027-01-15",
            },
        )

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertIsNone(body["interval_value"])
        self.assertIsNone(body["interval_unit"])
        reminder = Reminder.objects.get(pk=body["id"])
        self.assertEqual(
            (reminder.repeat, reminder.interval_value, reminder.interval_unit),
            (False, None, None),
        )

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(URL, VALID, content_type="application/json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")


class ModelTests(ReminderApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        reminder = self.create("segredo")

        self.assertEqual(str(reminder), f"{self.user.pk}:{reminder.pk}")

    def test_the_index_by_owner_and_last_done_on_exists(self) -> None:
        """PRD §10.2."""
        fields = [tuple(index.fields) for index in Reminder._meta.indexes]

        self.assertIn(("owner", "last_done_on"), fields)
        self.assertIn(("owner", "-created_at"), fields)

    def test_the_constraints_tie_the_interval_to_the_kind(self) -> None:
        """Quem repete precisa de intervalo; o único não aceita intervalo nem feito."""
        invalid: list[dict[str, Any]] = [
            {"title": "sem intervalo"},
            {
                "title": "único com intervalo",
                "repeat": False,
                "interval_value": 1,
                "interval_unit": "months",
            },
            {
                "title": "repetição já feita",
                "interval_value": 1,
                "interval_unit": "months",
                "done_on": date(2026, 1, 2),
            },
        ]
        for fields in invalid:
            with self.subTest(fields["title"]), self.assertRaises(IntegrityError):
                with transaction.atomic():
                    Reminder.objects.create(
                        owner=self.user, last_done_on=date(2026, 1, 1), **fields
                    )

        one_time = Reminder.objects.create(
            owner=self.user,
            title="único",
            repeat=False,
            last_done_on=date(2026, 1, 1),
            done_on=date(2026, 1, 2),
        )
        self.assertEqual((one_time.repeat, one_time.done_on), (False, date(2026, 1, 2)))


class EditAndDeleteTests(ReminderApiTestCase):
    def test_shows_one_with_the_computed_fields(self) -> None:
        reminder = self.create("Trocar filtro", last_done_on=date(2027, 1, 31))

        with frozen(date(2027, 2, 21)):
            body = self.api.get(detail(reminder)).json()

        self.assertEqual(body["title"], "Trocar filtro")
        self.assertEqual(body["next_due_on"], "2027-02-28")
        self.assertEqual((body["status"], body["status_label"]), ("upcoming", "Próximo"))

    def test_patch_edits_only_what_was_sent(self) -> None:
        reminder = self.create("antes", category="home", notes="nota")

        response = self.api.patch(detail(reminder), {"title": "depois"})

        self.assertEqual(response.status_code, 200, response.content)
        reminder.refresh_from_db()
        self.assertEqual(
            (reminder.title, reminder.category, reminder.notes), ("depois", "home", "nota")
        )

    def test_put_replaces_all_the_fields(self) -> None:
        reminder = self.create("antes", interval_value=5, interval_unit="days")

        response = self.api.put(
            detail(reminder),
            {
                "title": "depois",
                "category": "vehicle",
                "interval_value": 2,
                "interval_unit": "years",
                "last_done_on": "2026-12-01",
                "notes": "ver",
            },
        )

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["category_label"], "Veículo")
        self.assertEqual(body["interval_label"], "a cada 2 anos")
        reminder.refresh_from_db()
        self.assertEqual((reminder.title, reminder.interval_value), ("depois", 2))

    def test_deletes(self) -> None:
        reminder = self.create()

        self.assertEqual(self.api.delete(detail(reminder)).status_code, 204)
        self.assertFalse(Reminder.objects.exists())

    def test_put_patch_and_delete_require_csrf(self) -> None:
        reminder = self.create()
        client, _ = csrf_client()
        client.force_login(self.user)
        full = {
            "title": "invasão",
            "category": "home",
            "interval_value": 1,
            "interval_unit": "days",
            "last_done_on": "2026-01-01",
            "notes": "",
        }
        requests = [
            ("put", detail(reminder), full),
            ("patch", detail(reminder), {"title": "invasão"}),
            ("delete", detail(reminder), None),
        ]
        for method, url, payload in requests:
            with self.subTest(method=method):
                response = (
                    client.delete(url)
                    if payload is None
                    else getattr(client, method)(url, payload, content_type="application/json")
                )

                self.assertEqual(response.status_code, 403, response.content)
                self.assertEqual(response.json()["code"], "csrf_failed")

        reminder.refresh_from_db()
        self.assertEqual(reminder.title, "Lembrete")


class ListTests(ReminderApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.create("segundo", last_done_on=date(2026, 3, 10))
        self.create("primeiro", last_done_on=date(2026, 1, 1))
        self.create("terceiro", last_done_on=date(2026, 3, 10))
        self.create("de Bruno", owner=self.other)

    def titles(self) -> list[str]:
        with frozen(date(2026, 12, 25)):
            response = self.api.get(URL)

        self.assertEqual(response.status_code, 200, response.content)
        return [row["title"] for row in response.json()["results"]]

    def test_lists_only_the_users_reminders_oldest_done_first(self) -> None:
        self.assertEqual(self.titles(), ["primeiro", "segundo", "terceiro"])

    def test_done_one_time_reminders_go_to_the_end_of_the_list(self) -> None:
        Reminder.objects.create(
            owner=self.user,
            title="feito",
            repeat=False,
            last_done_on=date(2025, 12, 1),
            done_on=date(2026, 2, 1),
        )

        self.assertEqual(self.titles(), ["primeiro", "segundo", "terceiro", "feito"])

    def test_the_options_give_every_choice_with_its_label(self) -> None:
        body = self.api.get(f"{URL}options/").json()

        self.assertEqual(
            body,
            {
                "categories": [
                    {"value": "home", "label": "Casa"},
                    {"value": "documents", "label": "Documentos"},
                    {"value": "personal", "label": "Pessoal"},
                    {"value": "health", "label": "Saúde"},
                    {"value": "vehicle", "label": "Veículo"},
                    {"value": "other", "label": "Outros"},
                ],
                "units": [
                    {"value": "days", "label": "Dias"},
                    {"value": "weeks", "label": "Semanas"},
                    {"value": "months", "label": "Meses"},
                    {"value": "years", "label": "Anos"},
                ],
                "statuses": [
                    {"value": "overdue", "label": "Vencido"},
                    {"value": "upcoming", "label": "Próximo"},
                    {"value": "on_time", "label": "Em dia"},
                    {"value": "done", "label": "Feito"},
                ],
            },
        )


class PaginationTests(ReminderApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeiro")
        with frozen(date(2026, 12, 25)), self.assertNumQueries(3):  # seção, contagem, página
            self.api.get(URL)
        for index in range(24):
            self.create(f"lembrete {index:02}")

        with frozen(date(2026, 12, 25)):
            with self.assertNumQueries(3):
                first = self.api.get(URL).json()
            second = self.api.get(f"{URL}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        rows = first["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in rows}), 25)


class DoneTests(ReminderApiTestCase):
    def test_ca_15_2_done_today_sets_the_last_done_and_the_status_becomes_on_time(self) -> None:
        reminder = self.create("Trocar óleo", last_done_on=date(2026, 1, 1), interval_value=1)

        with frozen(date(2026, 12, 25)):
            response = self.api.post(detail(reminder, "done"))

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["last_done_on"], "2026-12-25")
        self.assertEqual(body["next_due_on"], "2027-01-25")
        self.assertEqual((body["status"], body["status_label"]), ("on_time", "Em dia"))
        reminder.refresh_from_db()
        self.assertEqual(reminder.last_done_on, date(2026, 12, 25))

    def test_repeating_done_on_the_same_day_changes_nothing_else(self) -> None:
        reminder = self.create("Trocar óleo", last_done_on=date(2026, 1, 1))

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            again = self.api.post(detail(reminder, "done"))

        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.json()["last_done_on"], "2026-12-25")
        self.assertEqual(Reminder.objects.count(), 1)

    def test_done_requires_csrf(self) -> None:
        reminder = self.create()
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.post(detail(reminder, "done"))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
        reminder.refresh_from_db()
        self.assertEqual(reminder.last_done_on, date(2026, 1, 31))


class OneTimeTests(ReminderApiTestCase):
    """Lembrete único (RF15, CA-15.4 a CA-15.6)."""

    def one_time(self, title: str = "Teste ergométrico", **fields: Any) -> Reminder:
        fields.setdefault("last_done_on", date(2026, 12, 28))
        return self.create(title, repeat=False, interval_value=None, interval_unit=None, **fields)

    def test_the_status_follows_its_own_date(self) -> None:
        """CA-15.4: o vencimento é a própria data."""
        reminder = self.one_time()
        cases = [
            (date(2026, 12, 20), ("on_time", "Em dia")),
            (date(2026, 12, 27), ("upcoming", "Próximo")),
            (date(2026, 12, 28), ("upcoming", "Próximo")),
            (date(2026, 12, 29), ("overdue", "Vencido")),
        ]
        for day, expected in cases:
            with self.subTest(day), frozen(day):
                body = self.api.get(detail(reminder)).json()

                self.assertEqual((body["status"], body["status_label"]), expected)
                self.assertEqual(body["next_due_on"], "2026-12-28")
                self.assertEqual(body["interval_label"], "única vez")

    def test_done_on_sent_by_the_client_is_ignored(self) -> None:
        created = self.api.post(
            URL,
            {
                "title": "Exame",
                "repeat": False,
                "last_done_on": "2027-01-15",
                "done_on": "2026-12-01",
            },
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertIsNone(created.json()["done_on"])

        reminder = Reminder.objects.get(pk=created.json()["id"])
        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            response = self.api.patch(detail(reminder), {"done_on": "2020-01-01"})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["done_on"], "2026-12-25")

    def test_patching_a_one_time_reminder_with_an_interval_drops_it(self) -> None:
        reminder = self.one_time()

        response = self.api.patch(detail(reminder), {"interval_value": 3, "interval_unit": "days"})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["interval_value"])
        self.assertIsNone(response.json()["interval_unit"])
        reminder.refresh_from_db()
        self.assertEqual((reminder.interval_value, reminder.interval_unit), (None, None))

    def test_feito_hoje_marks_it_done_without_moving_the_date(self) -> None:
        reminder = self.one_time()

        with frozen(date(2026, 12, 25)):
            response = self.api.post(detail(reminder, "done"))

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["done_on"], "2026-12-25")
        self.assertEqual(body["last_done_on"], "2026-12-28")
        self.assertEqual(body["next_due_on"], "2026-12-28")
        self.assertEqual((body["status"], body["status_label"]), ("done", "Feito"))
        reminder.refresh_from_db()
        self.assertEqual(
            (reminder.done_on, reminder.last_done_on), (date(2026, 12, 25), date(2026, 12, 28))
        )

    def test_feito_again_keeps_the_first_date(self) -> None:
        reminder = self.one_time()

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
        with frozen(date(2026, 12, 31)):
            again = self.api.post(detail(reminder, "done"))

        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.json()["done_on"], "2026-12-25")
        self.assertEqual(again.json()["status"], "done")

    def test_a_done_one_time_reminder_is_no_longer_overdue(self) -> None:
        reminder = self.one_time(last_done_on=date(2026, 1, 1))

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            body = self.api.get(detail(reminder)).json()

        self.assertEqual((body["status"], body["status_label"]), ("done", "Feito"))

    def test_changing_the_date_reopens_a_done_one_time_reminder(self) -> None:
        """CA-15.5: mudar a data de um único já feito o reabre."""
        reminder = self.one_time(last_done_on=date(2026, 1, 1))

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            response = self.api.patch(detail(reminder), {"last_done_on": "2027-01-15"})

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertIsNone(body["done_on"])
        self.assertEqual(body["next_due_on"], "2027-01-15")
        self.assertEqual((body["status"], body["status_label"]), ("on_time", "Em dia"))

    def test_editing_the_title_keeps_it_done(self) -> None:
        reminder = self.one_time()

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            response = self.api.patch(detail(reminder), {"title": "Teste ergométrico em jejum"})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["done_on"], "2026-12-25")
        self.assertEqual(response.json()["status"], "done")

    def test_turning_a_recurring_reminder_into_one_time_clears_the_interval(self) -> None:
        reminder = self.create("Trocar filtro", last_done_on=date(2026, 12, 1))

        with frozen(date(2026, 12, 25)):
            response = self.api.patch(detail(reminder), {"repeat": False})

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["repeat"], False)
        self.assertIsNone(body["interval_value"])
        self.assertIsNone(body["interval_unit"])
        self.assertEqual(body["interval_label"], "única vez")
        self.assertEqual(body["next_due_on"], "2026-12-01")
        self.assertEqual((body["status"], body["status_label"]), ("overdue", "Vencido"))

    def test_turning_a_one_time_reminder_into_recurring_asks_for_the_interval(self) -> None:
        reminder = self.one_time()

        refused = self.api.patch(detail(reminder), {"repeat": True})

        self.assertEqual(refused.status_code, 400, refused.content)
        self.assertEqual(
            refused.json()["fields"],
            {
                "interval_value": ["Informe o intervalo ou marque o lembrete como único."],
                "interval_unit": ["Escolha a unidade do intervalo."],
            },
        )
        reminder.refresh_from_db()
        self.assertEqual((reminder.repeat, reminder.done_on), (False, None))

        with frozen(date(2026, 12, 25)):
            accepted = self.api.patch(
                detail(reminder), {"repeat": True, "interval_value": 2, "interval_unit": "weeks"}
            )

        self.assertEqual(accepted.status_code, 200, accepted.content)
        body = accepted.json()
        self.assertEqual((body["repeat"], body["interval_label"]), (True, "a cada 2 semanas"))
        # 28/12 + 2 semanas = 11/01/2027.
        self.assertEqual(body["next_due_on"], "2027-01-11")
        self.assertEqual(body["status"], "on_time")

    def test_turning_a_done_one_time_reminder_into_recurring_clears_the_done_date(self) -> None:
        reminder = self.one_time(last_done_on=date(2026, 1, 1))

        with frozen(date(2026, 12, 25)):
            self.api.post(detail(reminder, "done"))
            response = self.api.patch(
                detail(reminder),
                {"repeat": True, "interval_value": 1, "interval_unit": "months"},
            )

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertIsNone(body["done_on"])
        self.assertEqual(body["next_due_on"], "2026-02-01")
        self.assertEqual((body["status"], body["status_label"]), ("overdue", "Vencido"))


class AccessTests(ReminderApiTestCase):
    def urls(self) -> list[tuple[str, str]]:
        reminder = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", f"{URL}options/"),
            ("get", detail(reminder)),
            ("put", detail(reminder)),
            ("patch", detail(reminder)),
            ("delete", detail(reminder)),
            ("post", detail(reminder, "done")),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        payload = {**VALID, "title": "invasão", "interval_value": 1, "last_done_on": "2026-01-01"}
        for method, url in self.urls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, payload, format="json")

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
