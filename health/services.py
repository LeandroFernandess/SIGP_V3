"""Regras dos exames (RF10): marcadores, situação, histórico, comparações e arquivos.

Toda escrita passa pela trava da seção e filtra pelo dono. O arquivo gravado numa
escrita que falha é descartado; o substituído ou excluído só sai do disco depois
do commit. Nada daqui vai para logs: são dados de saúde (LGPD, PRD §15.5).
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.files.base import File
from django.core.files.storage import Storage
from django.db import models
from django.db.models import Count, F, Prefetch, Q, QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import User
from base.files import content_type_for, delete_on_commit, discarding_new_file, original_name
from health.models import (
    MARKER_NAME_MAX_LENGTH,
    ExamResult,
    HealthMarker,
    MedicalExam,
)
from sections.services import section_write

SECTION_KEY = "health"

#: Quantos resultados um exame aceita (um hemograma completo tem poucas dezenas).
MAX_RESULTS_PER_EXAM = 200

_PERCENT_STEP = Decimal("0.1")
_VALUE_STEP = Decimal("0.0001")
#: Número de um laudo em pt-BR. Só ``[0-9]``: ``\d`` aceitaria dígitos de outras escritas.
_COMMA_NUMBER = re.compile(r"-?([0-9]{1,3}(\.[0-9]{3})+|[0-9]+),[0-9]+")
_THOUSANDS_NUMBER = re.compile(r"-?[1-9][0-9]{0,2}(\.[0-9]{3})+")
_DOT_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")
#: Categorias Unicode que não aparecem na tela: formatação e controle.
_INVISIBLE_CATEGORIES = ("Cf", "Cc")


class ResultStatus(models.TextChoices):
    """Onde o valor está em relação à faixa de referência do laudo (RF10.5)."""

    LOW = "low", "Abaixo"
    IN_RANGE = "in_range", "Dentro"
    HIGH = "high", "Acima"
    NO_REFERENCE = "no_reference", "Sem referência"


#: As situações que contam como "fora da faixa".
OUT_OF_RANGE = (ResultStatus.LOW, ResultStatus.HIGH)


def normalize_marker_name(name: str) -> str:
    """Chave do marcador: sem acento, em minúsculas, com os espaços colapsados.

    "Glicose em Jejum" e "glicose  em jejum" são o mesmo marcador (CA-10.10). As formas
    de compatibilidade do Unicode (NFKD) e os caracteres invisíveis também não
    separam séries.
    """
    decomposed = unicodedata.normalize("NFKD", name)
    kept = "".join(
        char
        for char in decomposed
        if not unicodedata.combining(char) and unicodedata.category(char) != "Cf"
    )
    return " ".join(kept.casefold().split())


def marker_name_problem(name: str) -> str | None:
    """Por que o nome não serve de marcador, ou ``None`` quando serve."""
    normalized = normalize_marker_name(name)
    if not normalized:
        return "Informe o nome do marcador."
    # A normalização pode alongar o texto (ex.: "ß" vira "ss").
    if len(normalized) > MARKER_NAME_MAX_LENGTH:
        return "O nome do marcador é longo demais."
    return None


def _clean_text(text: str) -> str:
    """Sem espaços nas pontas e com um só entre as palavras."""
    return " ".join(text.split())


def clean_unit(unit: str) -> str:
    """Limpa a unidade: tira os caracteres invisíveis e arruma os espaços.

    Vazia quando não sobra nada visível.
    """
    # Os espaços primeiro: a quebra de linha e a tabulação também são "Cc".
    visible = "".join(
        char
        for char in _clean_text(unit)
        if unicodedata.category(char) not in _INVISIBLE_CATEGORIES
    )
    return _clean_text(visible)


def unit_key(unit: str) -> str:
    """Chave de comparação da unidade; só o que é a mesma unidade coincide.

    Não diferencia espaços, caracteres invisíveis, as formas do ``µ`` nem ``l`` de
    ``L`` (os dois símbolos do litro). Maiúsculas continuam contando no resto (``mg``
    não é ``Mg``). Não há conversão entre unidades (RF10.10).
    """
    compact = "".join(clean_unit(unicodedata.normalize("NFKC", unit)).split())
    return compact.replace("l", "L")


def result_status(
    value: Decimal, reference_min: Decimal | None, reference_max: Decimal | None
) -> ResultStatus:
    """Abaixo, dentro ou acima da faixa; os limites fazem parte dela.

    Com um só limite, compara com o que existe. Sem nenhum, "sem referência".
    """
    if reference_min is None and reference_max is None:
        return ResultStatus.NO_REFERENCE
    if reference_min is not None and value < reference_min:
        return ResultStatus.LOW
    if reference_max is not None and value > reference_max:
        return ResultStatus.HIGH
    return ResultStatus.IN_RANGE


def parse_number(text: str) -> Decimal | None:
    """O número como um laudo o escreve, ou ``None`` se não for um.

    ``"92"``, ``"15,2"`` e ``"15.2"`` são o que parecem; um ponto seguido de três dígitos é
    milhar (``"6.500"`` é seis mil e quinhentos), menos depois de um zero (``"0.500"``).
    """
    text = text.strip()
    if _COMMA_NUMBER.fullmatch(text):
        return Decimal(text.replace(".", "").replace(",", "."))
    if _THOUSANDS_NUMBER.fullmatch(text):
        return Decimal(text.replace(".", ""))
    return Decimal(text) if _DOT_NUMBER.fullmatch(text) else None


# --- Consultas ---


@dataclass(frozen=True)
class Period:
    """Intervalo de datas de coleta, com as pontas incluídas; ``None`` não limita."""

    start: date | None = None
    end: date | None = None

    def lookups(self, field: str) -> dict[str, date]:
        """Os filtros do ORM para o campo de data ``field``."""
        bounds = {f"{field}__gte": self.start, f"{field}__lte": self.end}
        return {lookup: value for lookup, value in bounds.items() if value is not None}


def filter_exams(
    queryset: QuerySet[MedicalExam], *, specialty: str | None = None, period: Period = Period()
) -> QuerySet[MedicalExam]:
    """Aplica os filtros da listagem; sem valor, o filtro não entra."""
    if specialty:
        queryset = queryset.filter(specialty=specialty)
    return queryset.filter(**period.lookups("collected_on"))


def with_results(user: User, queryset: QuerySet[MedicalExam]) -> QuerySet[MedicalExam]:
    """Traz os resultados e os marcadores numa consulta só, na ordem digitada."""
    results = ExamResult.objects.for_user(user).select_related("marker").order_by("id")
    return queryset.prefetch_related(Prefetch("results", queryset=results))


def specialties(user: User) -> list[str]:
    """As especialidades que a pessoa já usou, em ordem alfabética."""
    used = (
        MedicalExam.objects.for_user(user)
        .exclude(specialty="")
        .values_list("specialty", flat=True)
        .order_by("specialty")
        .distinct()
    )
    return sorted(used, key=lambda name: (normalize_marker_name(name), name))


def years(user: User) -> list[int]:
    """Os anos em que a pessoa tem coleta, do mais recente ao mais antigo (RF10.7)."""
    collected = MedicalExam.objects.for_user(user).dates("collected_on", "year", order="DESC")
    return [day.year for day in collected]


def markers(user: User, search: str = "") -> QuerySet[HealthMarker]:
    """Os marcadores da pessoa, por nome, com quantos resultados cada um tem."""
    queryset = HealthMarker.objects.for_user(user)
    if wanted := normalize_marker_name(search):
        queryset = queryset.filter(normalized_name__contains=wanted)
    return queryset.annotate(results_count=Count("results")).order_by("normalized_name", "id")


def latest_exam_out_of_range(user: User) -> int | None:
    """Quantos resultados do último exame estão fora da faixa; ``None`` sem exames.

    O último é o de coleta mais recente; no empate, o criado por último.
    """
    outside = Q(results__value__lt=F("results__reference_min")) | Q(
        results__value__gt=F("results__reference_max")
    )
    latest = (
        MedicalExam.objects.for_user(user)
        .annotate(outside=Count("results", filter=outside))
        .order_by("-collected_on", "-id")
        .values_list("outside", flat=True)
        .first()
    )
    return latest


# --- Histórico de um marcador ---


@dataclass(frozen=True)
class HistoryPoint:
    """Um resultado do marcador e o exame de onde veio."""

    result_id: int
    exam_id: int
    exam_name: str
    collected_on: date
    value: Decimal
    reference_min: Decimal | None
    reference_max: Decimal | None
    status: ResultStatus

    @property
    def status_label(self) -> str:
        """Abaixo, Dentro, Acima ou Sem referência."""
        return self.status.label


@dataclass(frozen=True)
class HistorySeries:
    """Os pontos de uma unidade, em ordem de data, e a faixa mais recente deles."""

    unit: str
    reference_min: Decimal | None
    reference_max: Decimal | None
    points: Sequence[HistoryPoint]


@dataclass(frozen=True)
class MarkerHistory:
    """O histórico de um marcador: uma série por unidade (RF10.10)."""

    marker: HealthMarker
    series: Sequence[HistorySeries]

    @property
    def has_multiple_units(self) -> bool:
        """Há mais de uma unidade, e nenhuma é convertida na outra."""
        return len(self.series) > 1

    @property
    def warning(self) -> str:
        """O aviso das unidades diferentes; vazio quando há uma só."""
        if not self.has_multiple_units:
            return ""
        return (
            "Este marcador tem valores em unidades diferentes. Cada unidade é uma série "
            "separada, sem conversão."
        )


def marker_history(user: User, marker: HealthMarker, period: Period) -> MarkerHistory:
    """Os resultados do marcador no período, em ordem de data, agrupados por unidade.

    A série usada por último vem primeiro, escrita como no resultado mais recente.
    """
    rows = (
        ExamResult.objects.for_user(user)
        .filter(marker=marker, **period.lookups("exam__collected_on"))
        .select_related("exam")
        .order_by("exam__collected_on", "exam_id", "id")
    )
    grouped: dict[str, list[ExamResult]] = {}
    for row in rows:
        # Tira e põe de novo: a ordem das chaves fica a do uso mais recente.
        key = unit_key(row.unit)
        grouped[key] = [*grouped.pop(key, []), row]
    return MarkerHistory(marker, [_series(group) for group in reversed(grouped.values())])


def _series(rows: Sequence[ExamResult]) -> HistorySeries:
    reference = next(
        (
            row
            for row in reversed(rows)
            if row.reference_min is not None or row.reference_max is not None
        ),
        None,
    )
    return HistorySeries(
        unit=rows[-1].unit,
        reference_min=reference.reference_min if reference else None,
        reference_max=reference.reference_max if reference else None,
        points=[
            HistoryPoint(
                result_id=row.pk,
                exam_id=row.exam_id,
                exam_name=row.exam.name,
                collected_on=row.exam.collected_on,
                value=row.value,
                reference_min=row.reference_min,
                reference_max=row.reference_max,
                status=result_status(row.value, row.reference_min, row.reference_max),
            )
            for row in rows
        ],
    )


# --- Comparação entre dois exames ---


@dataclass(frozen=True)
class ComparisonSide:
    """O resultado de um dos dois exames."""

    value: Decimal
    unit: str
    reference_min: Decimal | None
    reference_max: Decimal | None
    status: ResultStatus

    @property
    def status_label(self) -> str:
        """Abaixo, Dentro, Acima ou Sem referência."""
        return self.status.label


@dataclass(frozen=True)
class ComparisonRow:
    """Um marcador nos dois exames; o lado que falta é ``None``."""

    marker_id: int
    marker: str
    a: ComparisonSide | None
    b: ComparisonSide | None

    @property
    def units_differ(self) -> bool:
        """Os dois lados têm valor, mas em unidades que não se comparam."""
        return bool(self.a and self.b) and unit_key(self.a.unit) != unit_key(self.b.unit)  # type: ignore[union-attr]

    @property
    def difference(self) -> Decimal | None:
        """``b - a``, só com a mesma unidade dos dois lados."""
        if self.a is None or self.b is None or self.units_differ:
            return None
        return self.b.value - self.a.value

    @property
    def difference_percent(self) -> Decimal | None:
        """``(b - a) / a x 100``, com uma casa; sem percentual quando ``a`` é zero."""
        difference = self.difference
        if difference is None or self.a is None or not self.a.value:
            return None
        return (difference / self.a.value * 100).quantize(_PERCENT_STEP, ROUND_HALF_UP)


@dataclass(frozen=True)
class ExamComparison:
    """Os dois exames e uma linha por marcador."""

    a: MedicalExam
    b: MedicalExam
    rows: Sequence[ComparisonRow]


def compare_exams(a: MedicalExam, b: MedicalExam) -> ExamComparison:
    """Compara dois exames da mesma pessoa, marcador a marcador (RF10.8).

    Raises:
        ValidationError: os exames são de pessoas diferentes.

    """
    if a.owner_id != b.owner_id:
        raise ValidationError("Só é possível comparar exames da mesma pessoa.")
    rows = (
        ExamResult.objects.filter(owner_id=a.owner_id, exam_id__in=(a.pk, b.pk))
        .select_related("marker")
        .order_by("id")
    )
    by_marker: dict[HealthMarker, tuple[list[ExamResult], list[ExamResult]]] = {}
    for row in rows:
        sides = by_marker.setdefault(row.marker, ([], []))
        sides[0 if row.exam_id == a.pk else 1].append(row)
    ordered = sorted(by_marker.items(), key=lambda item: (item[0].normalized_name, item[0].pk))
    return ExamComparison(
        a, b, [line for marker, sides in ordered for line in _lines(marker, *sides)]
    )


def _lines(
    marker: HealthMarker, first: list[ExamResult], second: list[ExamResult]
) -> Iterable[ComparisonRow]:
    """Pareia primeiro pela mesma unidade; o que sobrar vai lado a lado ou sozinho."""
    pairs: list[tuple[ExamResult | None, ExamResult | None]] = []
    left = list(second)
    alone: list[ExamResult] = []
    for row in first:
        match = next((other for other in left if unit_key(other.unit) == unit_key(row.unit)), None)
        if match is None:
            alone.append(row)
        else:
            left.remove(match)
            pairs.append((row, match))
    for index in range(max(len(alone), len(left))):
        pairs.append(
            (
                alone[index] if index < len(alone) else None,
                left[index] if index < len(left) else None,
            )
        )
    for a, b in pairs:
        yield ComparisonRow(marker.pk, marker.name, _side(a), _side(b))


def _side(row: ExamResult | None) -> ComparisonSide | None:
    if row is None:
        return None
    return ComparisonSide(
        value=row.value,
        unit=row.unit,
        reference_min=row.reference_min,
        reference_max=row.reference_max,
        status=result_status(row.value, row.reference_min, row.reference_max),
    )


# --- Comparação entre dois períodos ---


@dataclass(frozen=True)
class PeriodFigures:
    """As medições de um período; sem nenhuma, os números ficam ``None``."""

    count: int
    mean: Decimal | None
    minimum: Decimal | None
    maximum: Decimal | None


@dataclass(frozen=True)
class PeriodRow:
    """Um marcador, numa unidade, nos dois períodos."""

    marker_id: int
    marker: str
    unit: str
    first: PeriodFigures
    second: PeriodFigures


def compare_periods(
    marker_ids: Sequence[int], p1: Period, p2: Period, *, user: User
) -> Sequence[PeriodRow]:
    """Quantidade, média, mínimo e máximo por marcador e unidade (RF10.9).

    Sem ``marker_ids``, entram todos os marcadores com resultado nos períodos.
    Unidades diferentes nunca se misturam numa média.
    """
    queryset = ExamResult.objects.for_user(user).filter(
        Q(**p1.lookups("exam__collected_on")) | Q(**p2.lookups("exam__collected_on"))
    )
    if marker_ids:
        queryset = queryset.filter(marker_id__in=marker_ids)
    rows = queryset.select_related("marker", "exam").order_by("exam__collected_on", "id")

    grouped: dict[tuple[str, int, str], list[ExamResult]] = {}
    for row in rows:
        key = (row.marker.normalized_name, row.marker_id, unit_key(row.unit))
        grouped.setdefault(key, []).append(row)

    return [
        PeriodRow(
            marker_id=group[-1].marker_id,
            marker=group[-1].marker.name,
            unit=group[-1].unit,
            first=_figures(group, p1),
            second=_figures(group, p2),
        )
        for _, group in sorted(grouped.items())
    ]


def _figures(rows: Sequence[ExamResult], period: Period) -> PeriodFigures:
    values = [row.value for row in rows if _within(row.exam.collected_on, period)]
    if not values:
        return PeriodFigures(0, None, None, None)
    mean = (sum(values, Decimal(0)) / len(values)).quantize(_VALUE_STEP, ROUND_HALF_UP)
    return PeriodFigures(len(values), mean, min(values), max(values))


def _within(day: date, period: Period) -> bool:
    return (period.start is None or day >= period.start) and (
        period.end is None or day <= period.end
    )


# --- Escrita ---


def create_exam(user: User, data: Mapping[str, Any]) -> MedicalExam:
    """Grava o laudo, o exame e os resultados. ``data`` traz ``report_file``."""
    fields = dict(data)
    upload = fields.pop("report_file")
    items = fields.pop("results", ())
    with discarding_new_file() as stored, section_write(user, SECTION_KEY):
        exam = MedicalExam(**fields, owner=user)
        _attach(exam, upload, stored)
        exam.save()
        _write_results(user, exam, items)
        return exam


def update_exam(user: User, pk: int, data: Mapping[str, Any]) -> MedicalExam:
    """Grava os campos informados.

    Com ``report_file``, troca o laudo (o antigo sai depois do commit). Com
    ``results``, a lista **substitui** a atual; sem ela, os resultados ficam.
    """
    fields = dict(data)
    upload = fields.pop("report_file", None)
    items = fields.pop("results", None)
    with discarding_new_file() as stored, section_write(user, SECTION_KEY):
        # A trava da seção serializa as escritas da pessoa: o nome antigo é o atual.
        exam = _own_exam(user, pk)
        exam.owner = user
        for field, value in fields.items():
            setattr(exam, field, value)
        if upload is not None:
            previous = exam.report_file.name
            _attach(exam, upload, stored)
            delete_on_commit(exam.report_file.storage, previous)
        exam.save()
        if items is not None:
            ExamResult.objects.for_user(user).filter(exam=exam).delete()
            _write_results(user, exam, items)
        return exam


def delete_exam(user: User, pk: int) -> None:
    """Exclui o exame e os resultados; o laudo sai do disco depois do commit.

    Os marcadores ficam, para o autocompletar.
    """
    with section_write(user, SECTION_KEY):
        exam = _own_exam(user, pk)
        delete_on_commit(exam.report_file.storage, exam.report_file.name)
        exam.delete()


def build_result(
    user: User, exam: MedicalExam, marker: HealthMarker, data: Mapping[str, Any]
) -> ExamResult:
    """Monta (sem gravar) um resultado de ``user``.

    Raises:
        ValidationError: o exame ou o marcador é de outra pessoa (CA-10.9).

    """
    if exam.owner_id != user.pk or marker.owner_id != user.pk:
        raise ValidationError("O exame e o marcador precisam ser da mesma pessoa.")
    return ExamResult(
        owner=user,
        exam=exam,
        marker=marker,
        value=data["value"],
        unit=clean_unit(data["unit"]),
        reference_min=data.get("reference_min"),
        reference_max=data.get("reference_max"),
        notes=data.get("notes", ""),
    )


def rename_marker(user: User, marker: HealthMarker, name: str) -> HealthMarker:
    """Muda o nome do marcador em todo o histórico (RF10.4).

    Raises:
        ValidationError: no campo ``name``, se o nome não serve ou é de outro marcador.

    """
    cleaned = _clean_text(name)
    if problem := marker_name_problem(cleaned):
        raise ValidationError({"name": [problem]})
    normalized = normalize_marker_name(cleaned)
    with section_write(user, SECTION_KEY):
        current = _own_marker(user, marker.pk)
        others = HealthMarker.objects.for_user(user).exclude(pk=current.pk)
        if others.filter(normalized_name=normalized).exists():
            raise ValidationError(
                {"name": ["Já existe um marcador com este nome. Use “Juntar” para unir os dois."]}
            )
        current.name = cleaned
        current.normalized_name = normalized
        current.save(update_fields=["name", "normalized_name", "updated_at"])
        return current


def merge_markers(user: User, source: HealthMarker, target: HealthMarker) -> HealthMarker:
    """Passa os resultados de ``source`` para ``target`` e apaga ``source`` (RF10.4).

    Raises:
        ValidationError: no campo ``target``, se for o próprio marcador ou de outra pessoa.
        Http404: ``source`` não é da pessoa.

    """
    with section_write(user, SECTION_KEY):
        origin = _own_marker(user, source.pk)
        destination: HealthMarker | None = (
            HealthMarker.objects.for_user(user).filter(pk=target.pk).first()
        )
        if destination is None or destination.pk == origin.pk:
            raise ValidationError({"target": ["Escolha outro marcador seu."]})
        ExamResult.objects.for_user(user).filter(marker=origin).update(
            marker=destination, updated_at=timezone.now()
        )
        origin.delete()
        return destination


def _write_results(user: User, exam: MedicalExam, items: Sequence[Mapping[str, Any]]) -> None:
    """Cria os resultados, reaproveitando o marcador de mesmo nome normalizado."""
    if not items:
        return
    names = [_clean_text(item["marker"]) for item in items]
    wanted = {normalize_marker_name(name) for name in names}
    known = {
        marker.normalized_name: marker
        for marker in HealthMarker.objects.for_user(user).filter(normalized_name__in=wanted)
    }
    results = []
    for name, item in zip(names, items, strict=True):
        key = normalize_marker_name(name)
        if key not in known:
            # A trava da seção impede duas criações do mesmo nome ao mesmo tempo.
            known[key] = HealthMarker.objects.create(owner=user, name=name, normalized_name=key)
        results.append(build_result(user, exam, known[key], item))
    ExamResult.objects.bulk_create(results)


def _attach(exam: MedicalExam, upload: File[Any], stored: list[tuple[Storage, str]]) -> None:
    """Grava o laudo no disco e preenche os dados dele no exame."""
    name = original_name(upload.name or "")
    size = upload.size
    exam.report_file.save(upload.name or name, upload, save=False)
    stored.append((exam.report_file.storage, exam.report_file.name))
    exam.original_filename = name
    # Pela extensão com que o servidor gravou, nunca pelo que o navegador disse.
    exam.content_type = content_type_for(exam.report_file.name)
    exam.size_bytes = size


def _own_exam(user: User, pk: int) -> MedicalExam:
    """Busca o exame do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(MedicalExam.objects.for_user(user), pk=pk)


def _own_marker(user: User, pk: int) -> HealthMarker:
    """Busca o marcador do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(HealthMarker.objects.for_user(user), pk=pk)
