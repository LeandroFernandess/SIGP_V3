"""CA-SEC.1: registro de outra pessoa é 404 em todo método, e não muda."""

from typing import Any

from rest_framework.test import APIClient

from base.tests import samples
from base.tests.utils import make_user
from health.models import ExamResult, HealthMarker, MedicalExam
from health.tests.support import (
    COMPARE_EXAMS,
    COMPARE_PERIODS,
    EXAMS,
    MARKERS,
    OPTIONS,
    PDF,
    HealthApiTestCase,
    detail,
    make_person,
    marker_url,
    report,
    result,
)
from sections.models import SectionPreference

PERIODS = "?from1=2000-01-01&to1=2100-01-01&from2=2000-01-01&to2=2100-01-01"


class OtherUsersRecordsTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.theirs = self.exam(
            "2026-01-01",
            "de outra pessoa",
            [result("Alheio", "7")],
            owner=self.owner,
            specialty="Urologia",
        )
        self.their_marker = self.marker("Alheio", self.owner)
        self.mine = self.exam(results=[result("Meu", "1")])

    def snapshot(self) -> tuple[list[Any], list[Any], list[Any], bytes]:
        return (
            list(MedicalExam.objects.for_user(self.owner).values()),
            list(HealthMarker.objects.for_user(self.owner).values()),
            list(ExamResult.objects.for_user(self.owner).values()),
            self.bytes_of(self.theirs),
        )

    def test_every_method_answers_404_and_changes_nothing(self) -> None:
        before = self.snapshot()
        marker = self.their_marker
        calls = [
            ("get", detail(self.theirs)),
            ("put", detail(self.theirs)),
            ("patch", detail(self.theirs)),
            ("delete", detail(self.theirs)),
            ("get", report(self.theirs)),
            ("get", f"{report(self.theirs)}?inline=1"),
            ("patch", marker_url(marker)),
            ("post", marker_url(marker, "merge/")),
            ("get", marker_url(marker, "history/")),
            ("get", f"{COMPARE_EXAMS}?a={self.theirs.pk}&b={self.mine.pk}"),
            ("get", f"{COMPARE_PERIODS}{PERIODS}&markers={marker.pk}"),
        ]
        for method, url in calls:
            with self.subTest(method=method, url=url), self.captureOnCommitCallbacks(execute=True):
                data: dict[str, Any] = {
                    "name": "invasão",
                    "collected_on": "2000-01-01",
                    "report_file": samples.upload("x.pdf", PDF),
                    "target": self.marker("Meu").pk,
                }
                # Num GET, o cliente trocaria a query string pelos dados.
                if method == "get":
                    response = self.api.get(url)
                else:
                    response = getattr(self.api, method)(url, data, format="multipart")

                self.assertEqual(response.status_code, 404, response.content)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_their_marker_is_not_a_valid_merge_target(self) -> None:
        response = self.api.post(
            marker_url(self.marker("Meu"), "merge/"), {"target": self.their_marker.pk}
        )

        self.assertEqual(response.status_code, 400)

    def test_lists_filters_and_options_never_show_them(self) -> None:
        for url in (EXAMS, f"{EXAMS}?specialty=Urologia", f"{MARKERS}?search=alheio"):
            with self.subTest(url):
                self.assertNotIn("Alheio", self.api.get(url).content.decode())
                self.assertNotIn("outra pessoa", self.api.get(url).content.decode())
        options = self.api.get(OPTIONS).json()
        self.assertEqual(options["specialties"], [])
        self.assertEqual([item["id"] for item in options["exams"]], [self.mine.pk])
        rows = self.api.get(f"{COMPARE_PERIODS}{PERIODS}").json()["rows"]
        self.assertEqual([row["marker"] for row in rows], ["Meu"])


class AccessTests(HealthApiTestCase):
    def calls(self) -> list[tuple[str, str]]:
        exam = self.exam(results=[result("A", "1"), result("B", "1")])
        a = self.marker("A")
        return [
            ("get", EXAMS),
            ("post", EXAMS),
            ("get", OPTIONS),
            ("get", detail(exam)),
            ("put", detail(exam)),
            ("patch", detail(exam)),
            ("delete", detail(exam)),
            ("get", report(exam)),
            ("get", MARKERS),
            ("patch", marker_url(a)),
            ("post", marker_url(a, "merge/")),
            ("get", marker_url(a, "history/")),
            ("get", COMPARE_EXAMS),
            ("get", COMPARE_PERIODS),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method, url in self.calls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, {"name": "x"}, format="json")

                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["code"], code)

    def test_without_a_session_401(self) -> None:
        self.assert_refused(APIClient(), 401, "not_authenticated")

    def test_with_the_onboarding_pending_403(self) -> None:
        client = APIClient()
        client.force_authenticate(make_user("novo@example.com"))

        self.assert_refused(client, 403, "onboarding_required")

    def test_with_the_section_disabled_403_including_the_report(self) -> None:
        calls = self.calls()
        # Direto na preferência: desativar pelo service apagaria os dados.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)

        for method, url in calls:
            with self.subTest(method=method, url=url):
                response = getattr(self.api, method)(url, {"name": "x"}, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["code"], "section_inactive")
