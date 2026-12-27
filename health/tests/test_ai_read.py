"""``POST /api/v1/health/exams/<id>/ai-read/`` (CA-10.11 a CA-10.16)."""

import json
import logging
from typing import Any
from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APIClient

from accounts.models import User
from ai.models import AILimit, AIUsage
from ai.providers.simulated import SIMULATED_REPORT, SimulatedHermes
from ai.tests.support import AI_SETTINGS, make_model
from base.tests import samples
from health.ai import read_report
from health.models import ExamResult, HealthMarker, MedicalExam
from health.tests.support import (
    REPORT_TEXT,
    HealthApiTestCase,
    detail,
    make_person,
    text_pdf,
)
from sections.models import SectionPreference

FAILED = "Não foi possível ler este laudo; digite os valores manualmente."


def ai_read(exam: MedicalExam) -> str:
    return f"{detail(exam)}ai-read/"


@override_settings(**AI_SETTINGS)
class AiReadTestCase(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.consent()
        self.model = make_model(
            "go-a", hermes_alias="sigp-go-a", is_default=True, available_to_users=True
        )
        self.report = self.exam(content=text_pdf(REPORT_TEXT))
        self.hermes = SimulatedHermes()
        patcher = patch("health.ai.client_for", lambda user: self.hermes)
        patcher.start()
        self.addCleanup(patcher.stop)

    def consent(self, *, ai: bool = True, health: bool = True) -> None:
        moment = self.user.date_joined
        self.user.ai_consented_at = moment if ai else None
        self.user.health_ai_consented_at = moment if health else None
        self.user.save()

    def read(self, exam: MedicalExam | None = None) -> Any:
        return self.api.post(ai_read(exam or self.report))

    def stored(self) -> tuple[list[Any], int, int]:
        return (
            list(MedicalExam.objects.values()),
            ExamResult.objects.count(),
            HealthMarker.objects.count(),
        )


class SuggestionTests(AiReadTestCase):
    def test_five_suggestions_and_nothing_saved(self) -> None:
        before = self.stored()
        response = self.read()
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(len(body["results"]), 5)
        self.assertEqual(
            (body["model"], body["pages"], body["collected_on"], body["lab"]),
            ("go-a", 1, "2026-03-10", "Laboratório Simulado"),
        )
        self.assertEqual(body["results"][3]["value"], "250000")
        flagged = [item for item in body["results"] if item["needs_review"]]
        self.assertEqual(
            [(item["marker"], item["review_reasons"]) for item in flagged],
            [("TSH", ["Valor não numérico"])],
        )
        self.assertEqual(self.stored(), before)

        call = self.hermes.calls[0]
        self.assertEqual(
            (call["model"], call["timeout"], call["reasoning_effort"]),
            ("sigp-go-a", 50, "medium"),
        )
        self.assertIn("Glicose em jejum: 92", call["messages"][1]["content"][0]["text"])
        usage = AIUsage.objects.get()
        self.assertEqual(
            (usage.owner, usage.feature, usage.model, usage.tokens_in, usage.tokens_out),
            (self.user, "health_read", "go-a", 1200, 300),
        )

    def test_the_chosen_effort_goes_to_the_hermes(self) -> None:
        self.user.ai_reasoning_effort = "high"
        self.user.save(update_fields=["ai_reasoning_effort"])
        self.assertEqual(self.read().status_code, 200)
        self.assertEqual(self.hermes.calls[0]["reasoning_effort"], "high")

    def test_an_image_report_goes_as_image(self) -> None:
        exam = self.exam(filename="foto.png", content=samples.image_bytes("PNG"))
        self.assertEqual(self.read(exam).status_code, 200)
        part = self.hermes.calls[0]["messages"][1]["content"][1]
        self.assertTrue(part["image_url"]["url"].startswith("data:image/png;base64,"))

    def test_a_scanned_pdf_only_needs_a_model_that_reads_images(self) -> None:
        # O que vai para o modelo são as páginas em imagem, não o PDF.
        self.model.accepts_pdf = False
        self.model.save()
        response = self.read(self.exam(content=text_pdf("")))
        self.assertEqual(response.status_code, 200, response.content)
        part = self.hermes.calls[0]["messages"][1]["content"][1]
        self.assertTrue(part["image_url"]["url"].startswith("data:image/"))

    def test_problems_are_flagged_with_their_reasons(self) -> None:
        answer = {
            "results": [
                {"marker": "A", "value": "n/d", "unit": "u"},
                {"marker": "B", "value": "1", "unit": ""},
                {"marker": "C", "value": "1", "unit": "u", "reference_min": "9",
                 "reference_max": "1"},
            ]
        }  # fmt: skip
        self.hermes = SimulatedHermes(content=json.dumps(answer))
        reasons = [item["review_reasons"] for item in self.read().json()["results"]]
        self.assertEqual(
            reasons,
            [["Valor não numérico"], ["Unidade vazia"], ["Faixa de referência invertida"]],
        )


class RefusalTests(AiReadTestCase):
    def assert_refused(self, status: int, code: str, exam: MedicalExam | None = None) -> Any:
        before = self.stored()
        response = self.read(exam)
        self.assertEqual((response.status_code, response.json()["code"]), (status, code))
        self.assertEqual(self.hermes.calls, [])
        self.assertEqual(self.stored(), before)
        return response.json()

    def test_without_both_consents_nothing_is_sent(self) -> None:
        for ai_consent, health in ((False, False), (True, False), (False, True)):
            with self.subTest(ai=ai_consent, health=health):
                self.consent(ai=ai_consent, health=health)
                self.assert_refused(403, "ai_consent_required")
        self.assertEqual(AIUsage.objects.count(), 0)

    def test_consent_revoked_while_the_report_is_prepared(self) -> None:
        def revoke(*args: Any, **kwargs: Any) -> None:
            # Outro pedido da mesma pessoa, gravado enquanto este preparava o laudo.
            User.objects.filter(pk=self.user.pk).update(
                ai_consented_at=None, health_ai_consented_at=None
            )

        with (
            patch("health.ai.ensure_profile", revoke),
            patch("ai.services.profiles.delete_profile") as delete_profile,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.read()
        found = (response.status_code, response.json()["code"])
        self.assertEqual(found, (403, "ai_consent_required"))
        self.assertEqual(self.hermes.calls, [])
        self.assertFalse(AIUsage.objects.exists())
        # O perfil que o preparo possa ter recriado é apagado de novo.
        delete_profile.assert_called_once()

    @override_settings(HEALTH_AI_DAILY_LIMIT=2)
    def test_the_daily_limit_says_when_it_returns(self) -> None:
        self.assertEqual(self.read().status_code, 200)
        self.assertEqual(self.read().status_code, 200)
        self.hermes.calls.clear()
        body = self.assert_refused(429, "ai_daily_limit")
        self.assertIn("volta em", body["detail"])

    @override_settings(HEALTH_AI_5H_LIMIT=1)
    def test_the_five_hour_limit_says_when_it_returns(self) -> None:
        self.assertEqual(self.read().status_code, 200)
        self.hermes.calls.clear()
        body = self.assert_refused(429, "ai_five_hour_limit")
        self.assertIn("volta em", body["detail"])

    @override_settings(HERMES_SHARED_GO_ENABLED=False, HERMES_SIMULATED=False)
    def test_the_shared_go_plan_is_refused_when_it_is_off(self) -> None:
        self.assert_refused(503, "ai_shared_go_disabled")

    def test_the_limit_of_the_person_wins(self) -> None:
        AILimit.objects.create(user=self.user, daily_messages=1)
        self.read()
        self.hermes.calls.clear()
        self.assert_refused(429, "ai_daily_limit")

    def test_without_a_suitable_model(self) -> None:
        self.model.zero_retention = False
        self.model.save()
        self.assert_refused(503, "ai_model_unavailable")

    @override_settings(HERMES_SIMULATED=False, HERMES_API_BASE_URL="")
    def test_without_hermes_configured(self) -> None:
        self.assert_refused(503, "ai_not_configured")

    def test_tools_enabled_on_the_destination_stop_the_report(self) -> None:
        self.hermes = SimulatedHermes(toolsets=["terminal"])
        with self.assertLogs("health", "WARNING"):
            body = self.assert_refused(503, "ai_profile_unsafe")
        self.assertIn("manualmente", body["detail"])
        self.assertEqual(AIUsage.objects.count(), 0)

    def test_an_unexpected_skill_on_the_destination_stops_the_report(self) -> None:
        self.hermes = SimulatedHermes(skills=["hermes-agent", "navegar"])
        with self.assertLogs("health", "WARNING") as logs:
            self.assert_refused(503, "ai_profile_unsafe")
        self.assertIn("reason=unexpected_skills", logs.output[0])
        self.assertEqual(AIUsage.objects.count(), 0)

    def test_a_blocked_destination_does_not_even_open_the_file(self) -> None:
        self.hermes = SimulatedHermes(toolsets=["terminal"])
        with patch("health.ai.read_report") as prepare, self.assertLogs("health", "WARNING"):
            self.read()
        prepare.assert_not_called()

    def test_an_unreadable_report(self) -> None:
        exam = self.exam(content=b"%PDF-1.7\nquebrado")
        body = self.assert_refused(422, "ai_report_unreadable", exam)
        self.assertEqual(body["detail"], FAILED)
        # Preparar o arquivo já gastou servidor: conta, mesmo sem chegar ao modelo.
        usage = AIUsage.objects.get()
        self.assertEqual((usage.model, usage.tokens_in, usage.tokens_out), ("go-a", 0, 0))

    @override_settings(HEALTH_AI_DAILY_LIMIT=2)
    def test_unreadable_reports_stop_at_the_daily_limit(self) -> None:
        exam = self.exam(content=b"%PDF-1.7\nquebrado")
        self.assert_refused(422, "ai_report_unreadable", exam)
        self.assert_refused(422, "ai_report_unreadable", exam)
        with patch("health.ai.read_report") as prepare:
            self.assert_refused(429, "ai_daily_limit", exam)
        prepare.assert_not_called()

    def test_the_reading_is_reserved_before_the_file_is_prepared(self) -> None:
        reserved: list[int] = []

        def prepare(data: bytes, extension: str) -> Any:
            reserved.append(AIUsage.objects.count())
            return read_report(data, extension)

        with patch("health.ai.read_report", prepare):
            self.assertEqual(self.read().status_code, 200)
        self.assertEqual(reserved, [1])

    def test_a_model_that_cannot_read_the_prepared_report_gives_the_place_back(self) -> None:
        self.model.accepts_pdf = False
        self.model.save()
        self.assert_refused(503, "ai_model_unavailable")
        self.assertEqual(AIUsage.objects.count(), 0)

    def test_a_report_missing_from_disk(self) -> None:
        self.report.report_file.storage.delete(self.report.report_file.name)
        self.assert_refused(404, "not_found")


class ProviderFailureTests(AiReadTestCase):
    def test_each_failure_answers_with_the_message_and_keeps_the_database(self) -> None:
        cases = [
            (SimulatedHermes(mode="error"), 502, "ai_provider_failed", 1),
            (SimulatedHermes(mode="timeout"), 504, "ai_provider_timeout", 1),
            (SimulatedHermes(mode="unavailable"), 502, "ai_provider_unavailable", 0),
            (SimulatedHermes(mode="rejected"), 502, "ai_provider_rejected", 0),
            (SimulatedHermes(content="não sei"), 502, "ai_bad_response", 1),
        ]
        for hermes, status, code, counted in cases:
            with self.subTest(code=code):
                AIUsage.objects.all().delete()
                self.hermes = hermes
                before = self.stored()
                response = self.read()
                self.assertEqual(
                    (response.status_code, response.json()),
                    (status, {"code": code, "detail": FAILED, "fields": {}}),
                )
                self.assertEqual(self.stored(), before)
                # Só o que chegou ao modelo conta no limite do dia.
                self.assertEqual(AIUsage.objects.count(), counted)

    @override_settings(HERMES_SIMULATED=False)
    def test_the_profile_is_ensured_with_the_chosen_model(self) -> None:
        with patch("health.ai.ensure_profile") as ensure:
            self.assertEqual(self.read().status_code, 200)
        ensure.assert_called_once_with(self.user, default_model="go-a")

    @override_settings(HERMES_SIMULATED=False)
    def test_the_profile_follows_the_model_the_report_needs(self) -> None:
        # Dois modelos no catálogo: é o caso do dono, que pode usar qualquer um.
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        self.model.accepts_image = False
        self.model.save()
        make_model("go-b", hermes_alias="sigp-go-b")
        exam = self.exam(content=text_pdf(""))
        with override_settings(FINANCES_OWNER_CODE=self.user.code):
            with patch("health.ai.ensure_profile") as ensure:
                self.assertEqual(self.read(exam).status_code, 200)
        self.assertEqual(ensure.call_args.kwargs, {"default_model": "go-b"})
        self.assertEqual(AIUsage.objects.get().model, "go-b")
        self.assertEqual(self.hermes.calls[0]["model"], "sigp-go-b")

    @override_settings(HERMES_SIMULATED=False, HERMES_PROVISION_KEY="")
    def test_a_provisioner_without_configuration(self) -> None:
        response = self.read()
        self.assertEqual(
            (response.status_code, response.json()["code"]), (503, "ai_not_configured")
        )
        self.assertEqual(self.hermes.calls, [])


class AccessTests(AiReadTestCase):
    def test_the_feature_flags_hide_the_endpoint(self) -> None:
        for flag in ("AI_ENABLED", "HEALTH_AI_ENABLED"):
            with self.subTest(flag=flag), override_settings(**{flag: False}):
                self.assertEqual(self.read().status_code, 404)
        self.assertEqual(self.hermes.calls, [])

    def test_anonymous_and_newcomers(self) -> None:
        self.assertEqual(APIClient().post(ai_read(self.report)).status_code, 401)
        with override_settings(HEALTH_AI_ENABLED=False):
            self.assertEqual(APIClient().post(ai_read(self.report)).status_code, 401)
        self.user.onboarding_completed_at = None
        self.user.save()
        self.assertEqual(self.read().json()["code"], "onboarding_required")

    def test_another_persons_exam_is_404(self) -> None:
        other = make_person("outra@example.com")
        theirs = self.exam(owner=other, content=text_pdf(REPORT_TEXT))
        self.assertEqual(self.read(theirs).status_code, 404)
        self.assertEqual(self.hermes.calls, [])

    def test_an_inactive_section_is_404(self) -> None:
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)
        self.assertEqual(self.read().status_code, 404)
        self.assertEqual(self.hermes.calls, [])

    def test_only_post(self) -> None:
        self.assertEqual(self.api.get(ai_read(self.report)).status_code, 405)


class LogTests(AiReadTestCase):
    def captured(self) -> str:
        """Tudo o que qualquer logger escreveu durante uma leitura."""
        with self.assertLogs(level=logging.DEBUG) as logs:
            self.read()
        return "\n".join(logs.output)

    def test_no_value_of_the_report_reaches_the_logs(self) -> None:
        for hermes, status in (
            (SimulatedHermes(), "ok"),
            (SimulatedHermes(mode="error"), "erro"),
            (SimulatedHermes(content="Glicose 92 mg/dL, não é JSON"), "erro"),
        ):
            with self.subTest(status=status):
                self.hermes = hermes
                text = self.captured()
                self.assertIn(
                    f"health.ai_read user={self.user.pk} exam={self.report.pk} pages=1", text
                )
                self.assertIn(f"status={status}", text)
                secrets = [
                    "Glicose",
                    "210,5",
                    "210.5",
                    "mg/dL",
                    "Laboratorio",
                    "laudo.pdf",
                    "mUI/L",
                ]
                secrets += [item["marker"] for item in SIMULATED_REPORT["results"]]
                for secret in secrets:
                    self.assertNotIn(secret, text)

    def test_the_line_carries_the_tokens(self) -> None:
        self.assertIn("tokens_in=1200 tokens_out=300 status=ok", self.captured())
