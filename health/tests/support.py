"""Base dos testes de Exames: pessoa com a seção ativa, cliente e mídia descartável."""

import json
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests import samples
from base.tests.utils import make_user, stored_files, use_temporary_media
from health import services
from health.models import ExamResult, HealthMarker, MedicalExam
from sections import services as sections

URL = "/api/v1/health/"
EXAMS = f"{URL}exams/"
MARKERS = f"{URL}markers/"
COMPARE_EXAMS = f"{URL}compare/exams/"
COMPARE_PERIODS = f"{URL}compare/periods/"
OPTIONS = f"{URL}options/"
PDF = samples.valid_samples()["pdf"]


def detail(exam: MedicalExam) -> str:
    """``/api/v1/health/exams/<id>/``."""
    return f"{EXAMS}{exam.pk}/"


def report(exam: MedicalExam) -> str:
    """``/api/v1/health/exams/<id>/report/``."""
    return f"{detail(exam)}report/"


def marker_url(marker: HealthMarker, suffix: str = "") -> str:
    """``/api/v1/health/markers/<id>/`` mais a ação."""
    return f"{MARKERS}{marker.pk}/{suffix}"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["health"])
    return user


def result(
    marker: str = "Glicose em jejum",
    value: str = "92",
    unit: str = "mg/dL",
    reference_min: str | None = None,
    reference_max: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Um resultado como o formulário o envia."""
    return {
        "marker": marker,
        "value": value,
        "unit": unit,
        "reference_min": reference_min,
        "reference_max": reference_max,
        "notes": notes,
    }


def decimals(item: dict[str, Any]) -> dict[str, Any]:
    """O mesmo resultado como chega ao service, já convertido."""
    converted = dict(item)
    for key in ("value", "reference_min", "reference_max"):
        if converted.get(key) is not None:
            converted[key] = Decimal(converted[key])
    return converted


class HealthApiTestCase(TestCase):
    def setUp(self) -> None:
        self.media = use_temporary_media(self)
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def exam(
        self,
        collected_on: str = "2026-03-10",
        name: str = "Exame de sangue",
        results: Sequence[dict[str, Any]] = (),
        *,
        owner: User | None = None,
        filename: str = "laudo.pdf",
        content: bytes = PDF,
        **fields: Any,
    ) -> MedicalExam:
        """Um exame de verdade, pelo mesmo service da API."""
        data = {
            "collected_on": date.fromisoformat(collected_on),
            "name": name,
            "report_file": samples.upload(filename, content),
            "results": [decimals(item) for item in results],
            **fields,
        }
        return services.create_exam(owner or self.user, data)

    def send(
        self,
        filename: str = "laudo.pdf",
        content: bytes = PDF,
        results: Any = None,
        **fields: Any,
    ) -> Any:
        """``POST`` multipart, como o formulário."""
        fields.setdefault("name", "Exame de sangue")
        fields.setdefault("collected_on", "2026-03-10")
        data = {**fields, "report_file": samples.upload(filename, content, "text/html")}
        if results is not None:
            data["results"] = results if isinstance(results, str) else json.dumps(results)
        return self.api.post(EXAMS, data, format="multipart")

    def marker(self, name: str, owner: User | None = None) -> HealthMarker:
        return HealthMarker.objects.for_user(owner or self.user).get(
            normalized_name=services.normalize_marker_name(name)
        )

    def results_of(self, exam: MedicalExam) -> list[tuple[str, Decimal, str]]:
        rows = ExamResult.objects.filter(exam=exam).select_related("marker").order_by("id")
        return [(row.marker.name, row.value, row.unit) for row in rows]

    def files(self) -> list[str]:
        """O que há no disco, em caminhos relativos à mídia."""
        return stored_files(self.media)

    def bytes_of(self, exam: MedicalExam) -> bytes:
        with exam.report_file.storage.open(exam.report_file.name, "rb") as handle:
            return handle.read()


def text_pdf(*pages: str) -> bytes:
    """PDF mínimo e válido, uma página por texto (vazio: página sem texto, como um escaneado)."""
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for index, text in enumerate(pages):
        lines = " ".join(
            "({}) Tj T*".format(line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)"))
            for line in text.split("\n")
            if line
        )
        stream = f"BT /F1 10 Tf 12 TL 40 800 Td {lines} ET".encode("cp1252")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {5 + 2 * index} 0 R "
            "/Resources << /Font << /F1 3 0 R >> >> >>".encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    content = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(content)
    content += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    content += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    content += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    content += b"startxref\n%d\n%%%%EOF\n" % xref
    return bytes(content)


#: Um laudo com texto de sobra para não ser tratado como escaneado.
REPORT_TEXT = (
    "Laboratorio Ficticio - coleta em 10/03/2026\n"
    "Glicose em jejum: 92 mg/dL (referencia 70 a 99)\n"
    "Colesterol total: 210,5 mg/dL (referencia ate 190)"
)
