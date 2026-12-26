"""O que a desativação de Exames apaga (D-09): resultados, exames, marcadores e laudos."""

from django.db.models import Count, Sum

from accounts.models import User
from health.models import ExamResult, HealthMarker, MedicalExam
from sections.purge import Impact, PurgeResult, StoredFile
from sections.services import human_size


def _line(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


class HealthData:
    """Contrato de ``sections.purge``: registros e arquivos."""

    def impact(self, user: User) -> Impact:
        """Só contagens e tamanho: nenhum nome nem valor de saúde."""
        totals = MedicalExam.objects.for_user(user).aggregate(
            count=Count("id"), size=Sum("size_bytes")
        )
        exams, size = totals["count"], totals["size"] or 0
        results = ExamResult.objects.for_user(user).count()
        markers = HealthMarker.objects.for_user(user).count()
        details = []
        if exams:
            details.append(_line(exams, "exame", "exames"))
        if results:
            details.append(_line(results, "resultado", "resultados"))
        if markers:
            details.append(_line(markers, "marcador", "marcadores"))
        if exams:
            details.append(f"{_line(exams, 'arquivo', 'arquivos')}, {human_size(size)}")
        return Impact(
            records=exams + results + markers,
            files=exams,
            size_bytes=size,
            details=tuple(details),
        )

    def purge(self, user: User) -> PurgeResult:
        """Apaga na ordem que as chaves estrangeiras permitem; os laudos saem depois."""
        exams = MedicalExam.objects.for_user(user)
        files = tuple(
            StoredFile(exam.report_file.storage, exam.report_file.name)
            for exam in exams.only("report_file")
        )
        rows = sum(
            queryset.delete()[0]
            for queryset in (
                ExamResult.objects.for_user(user),
                exams,
                HealthMarker.objects.for_user(user),
            )
        )
        return PurgeResult(rows=rows, files=files)
