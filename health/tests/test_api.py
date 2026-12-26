"""CRUD, filtros, paginação e opções de ``/api/v1/health/exams/`` (RF10)."""

import json
from typing import Any
from urllib.parse import urlencode

from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests import samples
from health.models import ExamResult, HealthMarker, MedicalExam
from health.tests.support import (
    EXAMS,
    OPTIONS,
    PDF,
    HealthApiTestCase,
    detail,
    make_person,
    result,
)

MEGABYTE = 1024 * 1024

EXAM_FIELDS = {
    "id",
    "collected_on",
    "name",
    "specialty",
    "lab",
    "doctor",
    "notes",
    "original_filename",
    "content_type",
    "size_bytes",
    "results",
    "results_count",
    "out_of_range_count",
    "created_at",
    "updated_at",
}
RESULT_FIELDS = {
    "id",
    "marker_id",
    "marker",
    "value",
    "unit",
    "reference_min",
    "reference_max",
    "notes",
    "status",
    "status_label",
}


class CreateTests(HealthApiTestCase):
    def test_stores_the_report_privately_with_the_results_and_their_situation(self) -> None:
        response = self.send(
            results=[
                result("Glicose em jejum", "92", "mg/dL", "70", "99", "jejum de 8 h"),
                result("Colesterol total", "230.5", "mg/dL", reference_max="190"),
            ],
            specialty="Endocrinologia",
            lab="Laboratório Central",
            doctor="Dra. Lima",
            notes="rotina",
        )

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(set(body), EXAM_FIELDS)
        self.assertEqual(
            (body["collected_on"], body["name"], body["specialty"], body["lab"], body["doctor"]),
            (
                "2026-03-10",
                "Exame de sangue",
                "Endocrinologia",
                "Laboratório Central",
                "Dra. Lima",
            ),
        )
        self.assertEqual(
            (body["original_filename"], body["content_type"], body["size_bytes"]),
            ("laudo.pdf", "application/pdf", len(PDF)),
        )
        self.assertEqual((body["results_count"], body["out_of_range_count"]), (2, 1))
        first, second = body["results"]
        self.assertEqual(set(first), RESULT_FIELDS)
        self.assertEqual(
            (first["marker"], first["value"], first["reference_min"], first["notes"]),
            ("Glicose em jejum", "92.0000", "70.0000", "jejum de 8 h"),
        )
        self.assertEqual((first["status"], first["status_label"]), ("in_range", "Dentro"))
        self.assertEqual((second["reference_min"], second["status_label"]), (None, "Acima"))
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])
        exam = MedicalExam.objects.get(pk=body["id"])
        self.assertRegex(
            exam.report_file.name, rf"^users/{self.user.user_uuid}/health/[0-9a-f-]{{36}}\.pdf$"
        )
        self.assertEqual(self.files(), [exam.report_file.name])
        self.assertNotIn("users/", response.content.decode())

    def test_the_four_situations(self) -> None:
        """CA-10.4, pela API."""
        body = self.send(
            results=[
                result("Abaixo", "1", reference_min="2", reference_max="3"),
                result("Dentro", "2", reference_min="2", reference_max="3"),
                result("Acima", "4", reference_min="2", reference_max="3"),
                result("Sem faixa", "4"),
            ]
        ).json()

        self.assertEqual(
            [(item["status"], item["status_label"]) for item in body["results"]],
            [
                ("low", "Abaixo"),
                ("in_range", "Dentro"),
                ("high", "Acima"),
                ("no_reference", "Sem referência"),
            ],
        )

    def test_without_results_is_a_valid_exam(self) -> None:
        cases: tuple[Any, ...] = (None, [], "")
        for results in cases:
            with self.subTest(results=results):
                response = self.send(results=results)

                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()["results"], [])

    def test_the_report_and_the_collection_date_are_required(self) -> None:
        """CA-10.2."""
        report = samples.upload("a.pdf", PDF)
        for data, format_, fields in (
            ({"name": "x", "collected_on": "2026-01-01"}, "multipart", {"report_file"}),
            ({"name": "x", "report_file": report}, "multipart", {"collected_on"}),
            ({"name": "x", "collected_on": "2026-01-01"}, "json", {"report_file"}),
            ({}, "multipart", {"name", "collected_on", "report_file"}),
        ):
            with self.subTest(fields=fields, format=format_):
                report.seek(0)
                response = self.api.post(EXAMS, data, format=format_)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), fields)

        self.assertFalse(MedicalExam.objects.exists())

    def test_invalid_exam_fields_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "nome vazio": ({"name": ""}, "name"),
            "nome só com espaços": ({"name": "   "}, "name"),
            "nome longo demais": ({"name": "a" * 201}, "name"),
            "data inexistente": ({"collected_on": "2026-02-30"}, "collected_on"),
            "data vazia": ({"collected_on": ""}, "collected_on"),
            "especialidade longa": ({"specialty": "a" * 201}, "specialty"),
            "laboratório longo": ({"lab": "a" * 201}, "lab"),
            "médico longo": ({"doctor": "a" * 201}, "doctor"),
            "observações longas": ({"notes": "a" * 2001}, "notes"),
        }
        for label, (fields, field) in cases.items():
            with self.subTest(label):
                response = self.send(**fields)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertEqual(self.files(), [])

    def test_an_invalid_result_answers_on_its_field_and_nothing_is_saved(self) -> None:
        """CA-10.3: a gravação do exame é uma só."""
        cases: dict[str, tuple[Any, str]] = {
            "valor não numérico": (result(value="abc"), "results.1.value"),
            "valor vazio": (result(value=""), "results.1.value"),
            "valor infinito": (result(value="Infinity"), "results.1.value"),
            "valor NaN": (result(value="NaN"), "results.1.value"),
            "casas demais": (result(value="1.00001"), "results.1.value"),
            "grande demais": (result(value="12345678901"), "results.1.value"),
            "unidade vazia": (result(unit=""), "results.1.unit"),
            "unidade só com espaços": (result(unit="  "), "results.1.unit"),
            "unidade longa": (result(unit="a" * 41), "results.1.unit"),
            "marcador vazio": (result(marker=" "), "results.1.marker"),
            "marcador só com acento": (result(marker="\u0301"), "results.1.marker"),
            "marcador longo": (result(marker="a" * 121), "results.1.marker"),
            "faixa invertida": (
                result(reference_min="100", reference_max="70"),
                "results.1.reference_max",
            ),
            "mínimo não numérico": (result(reference_min="x"), "results.1.reference_min"),
            "observação longa": (result(notes="a" * 201), "results.1.notes"),
            "item que não é objeto": ("texto", "results.1.non_field_errors"),
            "caractere nulo": (result(marker="a\x00b"), "results.1.marker"),
            "surrogate": (result(unit="a\ud800"), "results.1.unit"),
        }
        for label, (bad, field) in cases.items():
            with self.subTest(label):
                response = self.send(results=[result("Outro", "1"), bad])

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field}, response.json())

        self.assertFalse(MedicalExam.objects.exists())
        self.assertFalse(HealthMarker.objects.exists())
        self.assertEqual(self.files(), [])

    def test_a_unit_with_nothing_visible_is_refused(self) -> None:
        """CA-10.3: a unidade é obrigatória e precisa aparecer na tela."""
        for unit in ("\u200b", " \u200b\ufeff ", "\u2060\u00ad", "\x01"):
            with self.subTest(unit=unit):
                response = self.send(results=[result("X", "1", unit)])

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(
                    response.json()["fields"], {"results.0.unit": ["Informe a unidade."]}
                )

        self.assertFalse(MedicalExam.objects.exists())

    def test_the_unit_is_stored_clean(self) -> None:
        response = self.send(
            results=[
                result("Pontas", "1", " mg/dL "),
                result("Invisíveis", "1", "\u200bmg/\ufeffdL\u200b"),
                result("Espaços", "1", "mil  /\u200b mm³"),
            ]
        )

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(
            [item["unit"] for item in response.json()["results"]],
            ["mg/dL", "mg/dL", "mil / mm³"],
        )

    def test_a_result_that_is_not_an_object_is_refused_in_portuguese(self) -> None:
        cases: tuple[Any, ...] = (None, 5, True, "texto", [])
        for item in cases:
            with self.subTest(item=item):
                response = self.send(results=[result("Outro", "1"), item])

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(
                    response.json()["fields"],
                    {"results.1.non_field_errors": ["Cada resultado precisa ser um objeto JSON."]},
                )

        self.assertFalse(MedicalExam.objects.exists())

    def test_missing_result_keys_answer_on_the_field(self) -> None:
        response = self.send(results=[{}])

        self.assertEqual(
            set(response.json()["fields"]),
            {"results.0.marker", "results.0.value", "results.0.unit"},
        )

    def test_the_results_must_be_a_list_within_the_limit(self) -> None:
        for label, results in (
            ("texto quebrado", "[{"),
            ("objeto", json.dumps(result())),
            ("número", "5"),
            ("aninhado demais", "[" * 100_000),
            ("resultados demais", [result()] * 201),
        ):
            with self.subTest(label):
                response = self.send(results=results)

                self.assertEqual(response.status_code, 400, response.content[:300])
                self.assertEqual(set(response.json()["fields"]), {"results"})

        self.assertFalse(MedicalExam.objects.exists())

    def test_two_hundred_results_fit(self) -> None:
        response = self.send(results=[result(f"Marcador {index}") for index in range(200)])

        self.assertEqual(response.status_code, 201, response.content[:300])
        self.assertEqual(response.json()["results_count"], 200)

    def test_numbers_sent_as_json_numbers_keep_their_digits(self) -> None:
        body = self.send(results='[{"marker": "TSH", "value": 0.1234, "unit": "mUI/L"}]').json()

        self.assertEqual(body["results"][0]["value"], "0.1234")

    def test_the_owner_and_other_ids_sent_by_the_client_are_ignored(self) -> None:
        """CA-SEC.4 e CA-10.9."""
        other = make_person("bruno@example.com")
        theirs = self.exam(results=[result("Alheio", "1")], owner=other)
        foreign = self.marker("Alheio", other)

        item = {
            **result("Meu", "1"),
            "marker_id": foreign.pk,
            "exam": theirs.pk,
            "owner": other.pk,
        }
        response = self.send(results=[item], owner=other.pk)

        self.assertEqual(response.status_code, 201, response.content)
        exam = MedicalExam.objects.get(pk=response.json()["id"])
        stored = ExamResult.objects.get(exam=exam)
        self.assertEqual((exam.owner, stored.owner), (self.user, self.user))
        self.assertEqual(stored.marker.owner, self.user)
        self.assertNotEqual(stored.marker_id, foreign.pk)
        self.assertEqual(ExamResult.objects.filter(exam=theirs).count(), 1)

    def test_the_spelling_of_a_marker_does_not_split_it(self) -> None:
        """CA-10.10."""
        first = self.send(results=[result("glicose em jejum", "90")]).json()
        second = self.send(results=[result("  Glicose em  Jejum ", "95")]).json()

        self.assertEqual(HealthMarker.objects.count(), 1)
        self.assertEqual(first["results"][0]["marker_id"], second["results"][0]["marker_id"])
        # A grafia é a da primeira vez.
        self.assertEqual(second["results"][0]["marker"], "glicose em jejum")


class FileTypeTests(HealthApiTestCase):
    """§15.4: PDF e imagens, até 10 MB, pelo conteúdo real."""

    ACCEPTED = ("pdf", "jpg", "jpeg", "png", "webp", "gif", "avif", "heic", "heif")

    def test_a_valid_file_of_each_accepted_type(self) -> None:
        files = samples.valid_samples()
        for extension in self.ACCEPTED:
            with self.subTest(extension):
                response = self.send(f"laudo.{extension}", files[extension])

                self.assertEqual(response.status_code, 201, response.content)
                exam = MedicalExam.objects.get(pk=response.json()["id"])
                self.assertTrue(exam.report_file.name.endswith(f".{extension}"))
                self.assertEqual(exam.size_bytes, len(files[extension]))
                self.assertNotEqual(exam.content_type, "text/html")

    def test_refused_files_leave_nothing_behind(self) -> None:
        files = samples.valid_samples()
        cases = {
            "svg": ("laudo.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>"),
            "documento do Word": ("laudo.docx", files["docx"]),
            "planilha": ("laudo.csv", files["csv"]),
            "sem extensão": ("laudo", PDF),
            "pdf falso": ("laudo.pdf", b"MZ\x90\x00 executavel"),
            "png com texto": ("laudo.png", b"nao sou uma imagem"),
            "acima de 10 MB": ("laudo.pdf", PDF + b"0" * (10 * MEGABYTE)),
            "vazio": ("laudo.pdf", b""),
        }
        for label, (name, content) in cases.items():
            with self.subTest(label):
                response = self.send(name, content)

                self.assertEqual(response.status_code, 400, response.content[:300])
                self.assertEqual(set(response.json()["fields"]), {"report_file"})

        self.assertFalse(MedicalExam.objects.exists())
        self.assertEqual(self.files(), [])

    def test_only_the_name_of_the_original_file_is_kept(self) -> None:
        for sent, kept in (
            ("C:\\pasta\\laudo.pdf", "laudo.pdf"),
            ("../../x.pdf", "x.pdf"),
            ("Laudo do João (2026).pdf", "Laudo do João (2026).pdf"),
            ("a" * 200 + ".pdf", "a" * 200 + ".pdf"),
        ):
            with self.subTest(sent):
                self.assertEqual(self.send(sent).json()["original_filename"], kept)


class UpdateTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.item = self.exam(
            "2026-01-01",
            results=[result("Glicose", "92"), result("HDL", "50")],
            specialty="Clínica",
        )

    def patch(self, data: dict[str, Any], format_: str = "json") -> Any:
        with self.captureOnCommitCallbacks(execute=True):
            return self.api.patch(detail(self.item), data, format=format_)

    def test_patching_the_data_keeps_the_report_and_the_results(self) -> None:
        previous = self.item.report_file.name

        response = self.patch({"name": "Novo nome", "specialty": ""})

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual((body["name"], body["specialty"]), ("Novo nome", ""))
        self.assertEqual(body["results_count"], 2)
        self.assertEqual(self.files(), [previous])

    def test_the_results_sent_replace_the_whole_list(self) -> None:
        response = self.patch({"results": [result("Glicose", "110")]})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(
            [(item["marker"], item["value"]) for item in response.json()["results"]],
            [("Glicose", "110.0000")],
        )
        self.assertEqual(ExamResult.objects.count(), 1)
        # O marcador sem resultados fica, para o autocompletar.
        self.assertTrue(HealthMarker.objects.filter(name="HDL").exists())

        self.assertEqual(self.patch({"results": []}).json()["results"], [])
        self.assertEqual(ExamResult.objects.count(), 0)

    def test_a_multipart_patch_takes_the_results_as_json_text(self) -> None:
        response = self.patch(
            {"results": json.dumps([result("LDL", "130")]), "lab": "Novo"}, "multipart"
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual([item["marker"] for item in response.json()["results"]], ["LDL"])

    def test_an_invalid_result_changes_nothing(self) -> None:
        response = self.patch({"name": "Mudou", "results": [result(value="x")]})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"results.0.value"})
        self.item.refresh_from_db()
        self.assertEqual(self.item.name, "Exame de sangue")
        self.assertEqual(ExamResult.objects.count(), 2)

    def test_an_incomplete_result_is_refused_even_in_a_patch(self) -> None:
        """O ``partial`` do ``PATCH`` não vale para dentro de cada resultado."""
        response = self.patch({"results": [{"marker": "Glicose"}]})

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(set(response.json()["fields"]), {"results.0.value", "results.0.unit"})
        self.assertEqual(ExamResult.objects.count(), 2)

    def test_an_empty_results_field_of_a_form_keeps_the_results(self) -> None:
        response = self.patch({"results": "", "name": "Novo"}, "multipart")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["results_count"], 2)

    def test_a_new_report_replaces_the_old_one(self) -> None:
        previous = self.item.report_file.name
        png = samples.valid_samples()["png"]

        response = self.patch({"report_file": samples.upload("foto.png", png)}, "multipart")

        self.assertEqual(response.status_code, 200, response.content)
        self.item.refresh_from_db()
        self.assertEqual(self.files(), [self.item.report_file.name])
        self.assertNotEqual(self.item.report_file.name, previous)
        self.assertEqual(
            (self.item.original_filename, self.item.content_type, self.item.size_bytes),
            ("foto.png", "image/png", len(png)),
        )
        self.assertEqual(response.json()["results_count"], 2)

    def test_a_refused_new_report_keeps_the_old_one(self) -> None:
        previous = self.item.report_file.name

        response = self.patch({"report_file": samples.upload("x.svg", b"<svg/>")}, "multipart")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.files(), [previous])

    def test_put_replaces_the_data_and_keeps_report_and_results_when_absent(self) -> None:
        response = self.api.put(
            detail(self.item), {"name": "Outro", "collected_on": "2026-02-02"}, format="multipart"
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["collected_on"], "2026-02-02")
        self.assertEqual(response.json()["results_count"], 2)
        self.assertEqual(len(self.files()), 1)

        missing = self.api.put(detail(self.item), {"name": "Outro"}, format="json")
        self.assertEqual(set(missing.json()["fields"]), {"collected_on"})

    def test_deleting_removes_records_and_file(self) -> None:
        with self.captureOnCommitCallbacks(execute=True):
            response = self.api.delete(detail(self.item))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(MedicalExam.objects.exists())
        self.assertFalse(ExamResult.objects.exists())
        self.assertEqual(self.files(), [])


class ListTests(HealthApiTestCase):
    def names(self, **params: str) -> list[str]:
        response = self.api.get(f"{EXAMS}?{urlencode(params)}")
        self.assertEqual(response.status_code, 200, response.content)
        return [item["name"] for item in response.json()["results"]]

    def setUp(self) -> None:
        super().setUp()
        self.exam("2024-06-01", "antigo", specialty="Cardiologia")
        self.exam("2026-01-01", "novo A", specialty="Endocrinologia")
        self.exam("2025-03-15", "meio", [result(value="120", reference_max="99")])
        self.exam("2026-01-01", "novo B", specialty="Cardiologia")
        self.other = make_person("bruno@example.com")
        self.exam("2027-01-01", "de outra pessoa", owner=self.other, specialty="Urologia")

    def test_newest_collection_first_then_newest_id(self) -> None:
        self.assertEqual(self.names(), ["novo B", "novo A", "meio", "antigo"])

    def test_filters_by_period_with_both_ends_included_and_by_specialty(self) -> None:
        self.assertEqual(
            self.names(**{"from": "2025-03-15", "to": "2026-01-01"}),
            ["novo B", "novo A", "meio"],
        )
        self.assertEqual(self.names(to="2025-03-14"), ["antigo"])
        self.assertEqual(self.names(specialty="Cardiologia"), ["novo B", "antigo"])
        self.assertEqual(self.names(specialty="Cardiologia", **{"from": "2025-01-01"}), ["novo B"])
        self.assertEqual(self.names(specialty="Urologia"), [])

    def test_invalid_filters_answer_400_on_the_field(self) -> None:
        for query, field in (
            ("from=ontem", "from"),
            ("to=2026-13-01", "to"),
            ("from=2026-02-01&to=2026-01-01", "to"),
        ):
            with self.subTest(query):
                response = self.api.get(f"{EXAMS}?{query}")

                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()["fields"]), {field})

    def test_each_item_counts_the_results_and_the_ones_out_of_range(self) -> None:
        body = self.api.get(EXAMS).json()

        counts = {
            item["name"]: (item["results_count"], item["out_of_range_count"])
            for item in body["results"]
        }
        self.assertEqual(counts["meio"], (1, 1))
        self.assertEqual(counts["antigo"], (0, 0))

    def test_twenty_per_page_with_constant_queries(self) -> None:
        """CA-SEC.5."""
        MedicalExam.objects.all().delete()
        for index in range(25):
            self.exam(
                name=f"e{index:02}",
                results=[result(f"M{index}", "1"), result("Comum", "2")],
            )

        # Seções ativas, total, exames e os resultados com os marcadores.
        with self.assertNumQueries(4):
            first = self.api.get(EXAMS).json()
        second = self.api.get(f"{EXAMS}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)


class OptionsTests(HealthApiTestCase):
    def test_specialties_used_by_the_person_and_their_exams(self) -> None:
        other = make_person("bruno@example.com")
        self.exam("2025-01-01", "A", specialty="Ortopedia")
        first = self.exam("2026-01-01", "B", specialty="Endocrinologia")
        self.exam("2024-01-01", "C", specialty="Ortopedia")
        self.exam("2023-01-01", "D")
        self.exam(owner=other, specialty="Urologia")

        body = self.api.get(OPTIONS).json()

        self.assertEqual(
            body["specialties"],
            [
                {"value": "Endocrinologia", "label": "Endocrinologia"},
                {"value": "Ortopedia", "label": "Ortopedia"},
            ],
        )
        self.assertEqual(
            [(item["name"], item["collected_on"]) for item in body["exams"]],
            [("B", "2026-01-01"), ("A", "2025-01-01"), ("C", "2024-01-01"), ("D", "2023-01-01")],
        )
        self.assertEqual(body["exams"][0]["id"], first.pk)

    def test_the_years_of_the_persons_collections_newest_first(self) -> None:
        """RF10.7: o filtro por ano só oferece anos que têm exame."""
        self.assertEqual(self.api.get(OPTIONS).json()["years"], [])
        other = make_person("bruno@example.com")
        self.exam(owner=other, collected_on="2019-05-05")
        for collected in ("2024-01-01", "2026-12-31", "2024-12-31", "2026-01-01"):
            self.exam(collected)

        self.assertEqual(self.api.get(OPTIONS).json()["years"], [2026, 2024])


class CsrfTests(HealthApiTestCase):
    def test_every_write_requires_csrf(self) -> None:
        exam = self.exam(results=[result("A", "1"), result("B", "1")])
        a, b = self.marker("A"), self.marker("B")
        client: APIClient
        client, _ = csrf_client()
        client.force_login(self.user)

        for method, url, data in (
            ("post", EXAMS, {"name": "x"}),
            ("put", detail(exam), {"name": "x"}),
            ("patch", detail(exam), {"name": "x"}),
            ("delete", detail(exam), {}),
            ("patch", f"/api/v1/health/markers/{a.pk}/", {"name": "C"}),
            ("post", f"/api/v1/health/markers/{a.pk}/merge/", {"target": b.pk}),
        ):
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, data, format="json")

                self.assertEqual(response.json()["code"], "csrf_failed")

        self.assertEqual(MedicalExam.objects.count(), 1)
        self.assertEqual(HealthMarker.objects.count(), 2)
