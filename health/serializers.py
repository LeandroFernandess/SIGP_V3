"""Entrada e saída de ``/api/v1/health/`` (PRD §11.2 e §15.4)."""

import json
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from typing import Any

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.fields import empty
from rest_framework.settings import api_settings

from base.files import FileValidator
from base.serializers import ChoiceSerializer
from health import services
from health.models import (
    MARKER_NAME_MAX_LENGTH,
    RESULT_NOTES_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    UNIT_MAX_LENGTH,
    VALUE_DECIMALS,
    VALUE_DIGITS,
    ExamResult,
    HealthMarker,
    MedicalExam,
)

#: Maior chave primária do banco (``bigint``).
MAX_ID = 2**63 - 1
#: Dígitos de ``MAX_ID``: um texto mais longo nem chega ao ``int()``, que levanta
#: ``ValueError`` acima de ``sys.int_max_str_digits``.
_MAX_ID_DIGITS = len(str(MAX_ID))
#: Uma diferença entre dois valores pode ter mais dígitos que o próprio valor.
_DIFFERENCE_DIGITS = 20
_PERCENT_DIGITS = 30

_REPORT_HELP = "PDF ou imagem (JPEG, PNG, WebP, GIF, AVIF ou HEIC) de até 10 MB."


def _value_field(**kwargs: Any) -> serializers.DecimalField:
    """Um valor ou limite: o ``Decimal(14,4)`` do banco, como texto na API."""
    return serializers.DecimalField(
        max_digits=VALUE_DIGITS, decimal_places=VALUE_DECIMALS, **kwargs
    )


def _status_field() -> serializers.ChoiceField:
    return serializers.ChoiceField(choices=services.ResultStatus.choices, read_only=True)


# --- Entrada dos resultados ---


class ResultInputSerializer(serializers.Serializer[Any]):
    """Um resultado digitado. O marcador vai pelo nome, nunca por id (CA-10.9)."""

    marker = serializers.CharField(max_length=MARKER_NAME_MAX_LENGTH)
    value = _value_field()
    unit = serializers.CharField(max_length=UNIT_MAX_LENGTH)
    reference_min = _value_field(required=False, allow_null=True)
    reference_max = _value_field(required=False, allow_null=True)
    notes = serializers.CharField(
        max_length=RESULT_NOTES_MAX_LENGTH, required=False, allow_blank=True
    )

    def validate_marker(self, name: str) -> str:
        """Recusa o nome que some (ou estoura) ao ser normalizado."""
        if problem := services.marker_name_problem(name):
            raise serializers.ValidationError(problem)
        return name

    def validate_unit(self, unit: str) -> str:
        """Só com caracteres invisíveis é o mesmo que sem unidade (CA-10.3)."""
        if not (cleaned := services.clean_unit(unit)):
            raise serializers.ValidationError("Informe a unidade.")
        return cleaned

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Recusa a faixa invertida (CA-10.3)."""
        low, high = attrs.get("reference_min"), attrs.get("reference_max")
        if low is not None and high is not None and low > high:
            raise serializers.ValidationError(
                {"reference_max": ["A referência máxima não pode ser menor que a mínima."]}
            )
        return attrs


@extend_schema_field(ResultInputSerializer(many=True))
class ResultsField(serializers.Field[Any, Any, Any, Any]):
    """A lista de resultados: de verdade (JSON) ou como texto JSON (multipart).

    Cada item é conferido por um serializer próprio: assim os campos obrigatórios
    continuam obrigatórios num ``PATCH``, e o erro sai em ``results.<índice>.<campo>``.
    """

    def get_value(self, dictionary: Any) -> Any:
        """Sem o campo, ou com ele em branco, os resultados não são mexidos."""
        value = dictionary.get(self.field_name, empty)
        return empty if isinstance(value, str) and not value.strip() else value

    def to_internal_value(self, data: Any) -> list[dict[str, Any]]:
        """Lê o texto JSON, se for o caso, e valida item a item."""
        if isinstance(data, str):
            try:
                # Os decimais ficam como texto: ``float`` perderia dígitos.
                data = json.loads(data, parse_float=str)
            except ValueError, RecursionError:
                raise serializers.ValidationError(
                    "Envie os resultados como uma lista JSON."
                ) from None
        if not isinstance(data, list):
            raise serializers.ValidationError("Envie os resultados como uma lista JSON.")
        if len(data) > services.MAX_RESULTS_PER_EXAM:
            raise serializers.ValidationError(
                f"Um exame aceita até {services.MAX_RESULTS_PER_EXAM} resultados."
            )
        items: list[ResultInputSerializer] = []
        errors: dict[int, Any] = {}
        for index, row in enumerate(data):
            # Sem esta conferência, um ``null`` responderia em inglês ("No data provided").
            if not isinstance(row, Mapping):
                errors[index] = {
                    api_settings.NON_FIELD_ERRORS_KEY: [
                        "Cada resultado precisa ser um objeto JSON."
                    ]
                }
                continue
            item = ResultInputSerializer(data=row)
            items.append(item)
            if not item.is_valid():
                errors[index] = item.errors
        if errors:
            raise serializers.ValidationError(errors)
        return [dict(item.validated_data) for item in items]


# --- Exames ---


class ExamResultSerializer(serializers.ModelSerializer[ExamResult]):
    """Um resultado, com a situação calculada no backend (RF10.5)."""

    marker_id = serializers.IntegerField(read_only=True)
    marker = serializers.CharField(source="marker.name", read_only=True)
    status = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField(
        help_text="Abaixo, Dentro, Acima ou Sem referência."
    )

    class Meta:
        model = ExamResult
        fields = (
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
        )
        read_only_fields = ("value", "unit", "reference_min", "reference_max", "notes")

    @extend_schema_field(
        serializers.ChoiceField(choices=services.ResultStatus.choices, read_only=True)
    )
    def get_status(self, result: ExamResult) -> str:
        """``low``, ``in_range``, ``high`` ou ``no_reference``."""
        return services.result_status(result.value, result.reference_min, result.reference_max)

    def get_status_label(self, result: ExamResult) -> str:
        """Rótulo em português da situação."""
        return services.result_status(
            result.value, result.reference_min, result.reference_max
        ).label


class ExamSerializer(serializers.ModelSerializer[MedicalExam]):
    """Um exame com os resultados. O laudo nunca sai aqui: é por ``report/``."""

    results = ExamResultSerializer(many=True, read_only=True)
    results_count = serializers.SerializerMethodField()
    out_of_range_count = serializers.SerializerMethodField(
        help_text="Resultados abaixo ou acima da faixa."
    )

    class Meta:
        model = MedicalExam
        fields = (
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
        )
        read_only_fields = fields

    def get_results_count(self, exam: MedicalExam) -> int:
        """Quantos resultados (já carregados)."""
        return len(exam.results.all())

    def get_out_of_range_count(self, exam: MedicalExam) -> int:
        """Quantos estão fora da faixa (sem consulta nova)."""
        return sum(
            services.result_status(row.value, row.reference_min, row.reference_max)
            in services.OUT_OF_RANGE
            for row in exam.results.all()
        )


class ExamWriteSerializer(serializers.ModelSerializer[MedicalExam]):
    """A edição: sem arquivo, o laudo fica; sem ``results``, os resultados ficam."""

    # Declarado à mão: o ``ModelSerializer`` herdaria o limite de 150 do caminho.
    report_file = serializers.FileField(
        write_only=True,
        required=False,
        validators=[FileValidator("exam")],
        help_text=f"{_REPORT_HELP} Enviar um arquivo substitui o laudo atual.",
    )
    results = ResultsField(
        write_only=True,
        required=False,
        help_text="Lista (ou texto JSON, no multipart) que substitui os resultados do exame.",
    )

    class Meta:
        model = MedicalExam
        fields = (
            "collected_on",
            "name",
            "specialty",
            "lab",
            "doctor",
            "notes",
            "report_file",
            "results",
        )


class ExamCreateSerializer(ExamWriteSerializer):
    """O cadastro: o laudo é obrigatório (RF10.1)."""

    report_file = serializers.FileField(
        write_only=True, validators=[FileValidator("exam")], help_text=_REPORT_HELP
    )


class PeriodFilterSerializer(serializers.Serializer[Any]):
    """``?from=&to=``, com as pontas incluídas."""

    to = serializers.DateField(required=False, help_text="Último dia da coleta.")

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        """``from`` é palavra reservada do Python e não pode ser atributo."""
        fields = super().get_fields()
        fields["from"] = serializers.DateField(required=False, help_text="Primeiro dia da coleta.")
        return fields

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """O fim não vem antes do começo."""
        start, end = attrs.get("from"), attrs.get("to")
        if start and end and end < start:
            raise serializers.ValidationError(
                {"to": ["A data final precisa ser igual ou posterior à inicial."]}
            )
        return attrs


class ExamFilterSerializer(PeriodFilterSerializer):
    """Parâmetros da listagem de exames."""

    specialty = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=TEXT_MAX_LENGTH,
        help_text="Especialidade exata, como em options/.",
    )


class ExamChoiceSerializer(serializers.Serializer[Any]):
    """Um exame para os seletores da comparação."""

    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(read_only=True)
    collected_on = serializers.DateField(read_only=True)


class HealthOptionsSerializer(serializers.Serializer[Any]):
    """O que os filtros e seletores da tela oferecem, tirado dos dados da pessoa."""

    specialties = ChoiceSerializer(many=True, read_only=True)
    exams = ExamChoiceSerializer(many=True, read_only=True)
    years = serializers.ListField(
        child=serializers.IntegerField(),
        read_only=True,
        help_text="Anos com coleta, do mais recente ao mais antigo.",
    )


# --- Marcadores e histórico ---


class MarkerSerializer(serializers.ModelSerializer[HealthMarker]):
    """Um marcador e quantos resultados ele tem."""

    results_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = HealthMarker
        fields = ("id", "name", "results_count")
        read_only_fields = ("name",)


class MarkerFilterSerializer(serializers.Serializer[Any]):
    """Parâmetros do autocompletar."""

    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=MARKER_NAME_MAX_LENGTH,
        help_text="Parte do nome, sem diferenciar maiúsculas nem acentos.",
    )


class MarkerRenameSerializer(serializers.Serializer[Any]):
    """O nome novo do marcador."""

    name = serializers.CharField(max_length=MARKER_NAME_MAX_LENGTH)


class MarkerMergeSerializer(serializers.Serializer[Any]):
    """O marcador que recebe os resultados."""

    target = serializers.IntegerField(min_value=1, max_value=MAX_ID)


class HistoryPointSerializer(serializers.Serializer[Any]):
    """Um resultado e o exame de onde veio."""

    result_id = serializers.IntegerField(read_only=True)
    exam_id = serializers.IntegerField(read_only=True)
    exam_name = serializers.CharField(read_only=True)
    collected_on = serializers.DateField(read_only=True)
    value = _value_field(read_only=True)
    reference_min = _value_field(read_only=True, allow_null=True)
    reference_max = _value_field(read_only=True, allow_null=True)
    status = _status_field()
    status_label = serializers.CharField(read_only=True)


class HistorySeriesSerializer(serializers.Serializer[Any]):
    """Os pontos de uma unidade, em ordem de data."""

    unit = serializers.CharField(read_only=True)
    reference_min = _value_field(
        read_only=True, allow_null=True, help_text="Faixa do resultado mais recente com faixa."
    )
    reference_max = _value_field(read_only=True, allow_null=True)
    points = HistoryPointSerializer(many=True, read_only=True)


class MarkerHistorySerializer(serializers.Serializer[Any]):
    """O histórico de um marcador, uma série por unidade (CA-10.8)."""

    marker = MarkerSerializer(read_only=True)
    series = HistorySeriesSerializer(many=True, read_only=True)
    has_multiple_units = serializers.BooleanField(read_only=True)
    warning = serializers.CharField(read_only=True)


# --- Comparações ---


class CompareExamsParamsSerializer(serializers.Serializer[Any]):
    """``?a=&b=``: os dois exames."""

    a = serializers.IntegerField(min_value=1, max_value=MAX_ID, help_text="Exame de referência.")
    b = serializers.IntegerField(min_value=1, max_value=MAX_ID, help_text="Exame comparado.")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Um exame não se compara com ele mesmo."""
        if attrs["a"] == attrs["b"]:
            raise serializers.ValidationError({"b": ["Escolha dois exames diferentes."]})
        return attrs


class ComparisonSideSerializer(serializers.Serializer[Any]):
    """O resultado de um dos exames."""

    value = _value_field(read_only=True)
    unit = serializers.CharField(read_only=True)
    reference_min = _value_field(read_only=True, allow_null=True)
    reference_max = _value_field(read_only=True, allow_null=True)
    status = _status_field()
    status_label = serializers.CharField(read_only=True)


class ComparisonRowSerializer(serializers.Serializer[Any]):
    """Um marcador nos dois exames; o lado que falta é nulo."""

    marker_id = serializers.IntegerField(read_only=True)
    marker = serializers.CharField(read_only=True)
    a = ComparisonSideSerializer(read_only=True, allow_null=True)
    b = ComparisonSideSerializer(read_only=True, allow_null=True)
    difference = serializers.DecimalField(
        max_digits=_DIFFERENCE_DIGITS,
        decimal_places=VALUE_DECIMALS,
        read_only=True,
        allow_null=True,
        help_text="b - a; nulo sem um dos lados ou com unidades diferentes.",
    )
    difference_percent = serializers.DecimalField(
        max_digits=_PERCENT_DIGITS,
        decimal_places=1,
        read_only=True,
        allow_null=True,
        help_text="(b - a) / a x 100; nulo também quando a é zero.",
    )
    units_differ = serializers.BooleanField(read_only=True)


class ExamComparisonSerializer(serializers.Serializer[Any]):
    """Dois exames, marcador a marcador (CA-10.6)."""

    a = ExamChoiceSerializer(read_only=True)
    b = ExamChoiceSerializer(read_only=True)
    rows = ComparisonRowSerializer(many=True, read_only=True)


@extend_schema_field(OpenApiTypes.STR)
class MarkerIdsField(serializers.Field[Any, Any, Any, Any]):
    """``markers=1,2`` ou ``markers=1&markers=2``."""

    def get_value(self, dictionary: Any) -> Any:
        """Todos os valores repetidos do parâmetro."""
        if self.field_name not in dictionary:
            return empty
        return dictionary.getlist(self.field_name)

    def to_internal_value(self, data: list[str]) -> list[int]:
        """Os ids, sem repetição."""
        parts = [part.strip() for item in data for part in item.split(",") if part.strip()]
        valid = len(parts) <= services.MAX_RESULTS_PER_EXAM and all(
            len(part) <= _MAX_ID_DIGITS
            and part.isascii()
            and part.isdigit()
            and 0 < int(part) <= MAX_ID
            for part in parts
        )
        if not valid:
            raise serializers.ValidationError("Informe os marcadores pelos números deles.")
        return sorted({int(part) for part in parts})


class ComparePeriodsParamsSerializer(serializers.Serializer[Any]):
    """Os dois períodos e, se quiser, os marcadores."""

    from1 = serializers.DateField(help_text="Primeiro dia do período 1.")
    to1 = serializers.DateField(help_text="Último dia do período 1.")
    from2 = serializers.DateField(help_text="Primeiro dia do período 2.")
    to2 = serializers.DateField(help_text="Último dia do período 2.")
    markers = MarkerIdsField(
        required=False, help_text="Ids separados por vírgula ou repetidos; sem eles, todos."
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Em cada período, o fim não vem antes do começo."""
        errors = {
            f"to{index}": ["A data final precisa ser igual ou posterior à inicial."]
            for index in (1, 2)
            if attrs[f"to{index}"] < attrs[f"from{index}"]
        }
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class PeriodRangeSerializer(serializers.Serializer[Any]):
    """As datas de um período."""

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        """``from`` é palavra reservada do Python."""
        return {
            "from": serializers.DateField(source="start", read_only=True),
            "to": serializers.DateField(source="end", read_only=True),
        }


class PeriodFiguresSerializer(serializers.Serializer[Any]):
    """As medições de um período."""

    count = serializers.IntegerField(read_only=True)
    mean = _value_field(read_only=True, allow_null=True)
    min = _value_field(source="minimum", read_only=True, allow_null=True)
    max = _value_field(source="maximum", read_only=True, allow_null=True)


class PeriodRowSerializer(serializers.Serializer[Any]):
    """Um marcador, numa unidade, nos dois períodos."""

    marker_id = serializers.IntegerField(read_only=True)
    marker = serializers.CharField(read_only=True)
    unit = serializers.CharField(read_only=True)
    period1 = PeriodFiguresSerializer(source="first", read_only=True)
    period2 = PeriodFiguresSerializer(source="second", read_only=True)


class PeriodComparisonSerializer(serializers.Serializer[Any]):
    """Os dois períodos, por marcador e unidade (CA-10.7)."""

    period1 = PeriodRangeSerializer(read_only=True)
    period2 = PeriodRangeSerializer(read_only=True)
    rows = PeriodRowSerializer(many=True, read_only=True)


# --- Sugestões da leitura por IA ---

#: Teto de qualquer texto vindo do modelo; acima do limite do campo, a linha pede conferência.
_RAW_MAX_LENGTH = 200
#: Fora desta ordem de grandeza, o número nem é expandido (``1e999999``).
_MAX_EXPONENT = 20
_MAX_PAGE = 10_000


class _ReadValue(serializers.Field[Any, Any, Any, Any]):
    """O que o modelo mandou, como veio: quem confere é o serializer da linha."""

    def to_internal_value(self, data: Any) -> Any:
        """Sem conversão."""
        return data


def _text(raw: object, limit: int = _RAW_MAX_LENGTH) -> str:
    """Texto de uma linha, sem espaços sobrando; o que não for texto vira vazio."""
    return " ".join(raw.split())[:limit] if isinstance(raw, str) else ""


def _number(raw: object, name: str) -> tuple[str | None, str | None]:
    """O decimal como a API o escreve e o motivo de conferência, se houver.

    O que não é número volta como foi lido, para a pessoa corrigir. Um número JSON tem o
    ponto como decimal; um texto segue o pt-BR (:func:`services.parse_number`).
    """
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None, None
    if isinstance(raw, str):
        number = services.parse_number(raw)
        unread = _text(raw)
    elif isinstance(raw, (int, Decimal)) and not isinstance(raw, bool):
        number = Decimal(raw)
        unread = str(raw)[:_RAW_MAX_LENGTH]
    else:
        number, unread = None, ""
    if number is None:
        return unread, f"{name} não numéric{'a' if name.startswith('Referência') else 'o'}"
    if not number.is_finite() or abs(number.adjusted()) > _MAX_EXPONENT:
        return unread, f"{name} com dígitos demais"
    whole, _, fraction = format(number, "f").partition(".")
    fraction = fraction.rstrip("0")
    canonical = f"{whole}.{fraction}" if fraction else whole
    too_long = (
        len(whole.lstrip("-").lstrip("0")) > VALUE_DIGITS - VALUE_DECIMALS
        or len(fraction) > VALUE_DECIMALS
    )
    return canonical, f"{name} com dígitos demais" if too_long else None


class SuggestionInputSerializer(serializers.Serializer[Any]):
    """Uma linha lida pelo modelo, normalizada e com o que pede conferência (CA-10.12).

    Nada é recusado: o que não serve fica à vista, com o motivo, para a pessoa corrigir.
    """

    marker = _ReadValue(required=False, allow_null=True)
    value = _ReadValue(required=False, allow_null=True)
    unit = _ReadValue(required=False, allow_null=True)
    reference_min = _ReadValue(required=False, allow_null=True)
    reference_max = _ReadValue(required=False, allow_null=True)
    page = _ReadValue(required=False, allow_null=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Normaliza os campos e junta os motivos, na ordem das colunas."""
        reasons: list[str] = []
        marker = _text(attrs.get("marker"))
        if not services.normalize_marker_name(marker):
            reasons.append("Marcador vazio")
        elif services.marker_name_problem(marker) or len(marker) > MARKER_NAME_MAX_LENGTH:
            reasons.append("Marcador longo demais")
        value, problem = _number(attrs.get("value"), "Valor")
        if value is None:
            value, problem = "", "Valor vazio"
        if problem:
            reasons.append(problem)
        unit = services.clean_unit(_text(attrs.get("unit")))
        if not unit:
            reasons.append("Unidade vazia")
        elif len(unit) > UNIT_MAX_LENGTH:
            reasons.append("Unidade longa demais")
        limits: dict[str, str | None] = {}
        sound = True
        for field, name in (
            ("reference_min", "Referência mínima"),
            ("reference_max", "Referência máxima"),
        ):
            limits[field], problem = _number(attrs.get(field), name)
            if problem:
                reasons.append(problem)
                sound = False
        low, high = limits["reference_min"], limits["reference_max"]
        if sound and low is not None and high is not None and Decimal(low) > Decimal(high):
            reasons.append("Faixa de referência invertida")
        page = attrs.get("page")
        if isinstance(page, str) and page.isascii() and page.isdigit() and len(page) < 6:
            page = int(page)
        return {
            "marker": marker,
            "value": value,
            "unit": unit,
            **limits,
            "page": page if type(page) is int and 0 < page <= _MAX_PAGE else None,
            "needs_review": bool(reasons),
            "review_reasons": reasons,
        }


def read_date(raw: object) -> str | None:
    """Aceita ``AAAA-MM-DD`` ou ``dd/mm/aaaa`` e devolve em ISO; outra coisa é ``None``."""
    if not isinstance(raw, str):
        return None
    for pattern in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw.strip(), pattern).date().isoformat()
        except ValueError:
            continue
    return None


def read_name(raw: object) -> str:
    """Corta o nome do exame ou do laboratório no tamanho do campo."""
    return _text(raw, TEXT_MAX_LENGTH)


class SuggestionSerializer(serializers.Serializer[Any]):
    """Um resultado sugerido. ``value`` e os limites podem vir como texto não numérico."""

    marker = serializers.CharField(read_only=True, allow_blank=True)
    value = serializers.CharField(read_only=True, allow_blank=True)
    unit = serializers.CharField(read_only=True, allow_blank=True)
    reference_min = serializers.CharField(read_only=True, allow_null=True)
    reference_max = serializers.CharField(read_only=True, allow_null=True)
    page = serializers.IntegerField(read_only=True, allow_null=True)
    needs_review = serializers.BooleanField(read_only=True)
    review_reasons = serializers.ListField(child=serializers.CharField(), read_only=True)


class AiReadSerializer(serializers.Serializer[Any]):
    """As sugestões de uma leitura. Nada disto foi gravado (CA-10.11)."""

    collected_on = serializers.DateField(read_only=True, allow_null=True)
    name = serializers.CharField(read_only=True, allow_blank=True)
    lab = serializers.CharField(read_only=True, allow_blank=True)
    results = SuggestionSerializer(many=True, read_only=True)
    model = serializers.CharField(read_only=True, help_text="Modelo do catálogo usado.")
    pages = serializers.IntegerField(read_only=True, help_text="Páginas enviadas.")
