import { useState } from "react";

import { List, type ListColumn } from "../../components/List";
import { LoadError } from "../../components/LoadError";
import { Select } from "../../components/Select";
import { Spinner } from "../../components/Spinner";
import { day, decimal, signedDecimal, signedPercent } from "../../lib/format";
import {
  NO_PERIOD,
  periodInverted,
  useExamComparison,
  useHealthOptions,
  type ComparisonRow,
  type ComparisonSide,
  type Period,
} from "./api";
import { PeriodFilter } from "./PeriodFilter";
import { StatusBadge } from "./StatusBadge";

const NONE = "—";

function Side({ side }: { side: ComparisonSide | null }) {
  if (!side) return NONE;
  return (
    <div className="flex flex-col items-end gap-1 md:items-start">
      <span>
        <span className="whitespace-nowrap">{decimal(side.value)}</span> {side.unit}
      </span>
      <StatusBadge status={side.status} label={side.status_label} />
    </div>
  );
}

const columns: ListColumn<ComparisonRow>[] = [
  {
    key: "marker",
    header: "Marcador",
    stacked: true,
    render: (row) => <span className="font-semibold wrap-anywhere">{row.marker}</span>,
  },
  { key: "a", header: "Exame A", render: (row) => <Side side={row.a} /> },
  { key: "b", header: "Exame B", render: (row) => <Side side={row.b} /> },
  {
    key: "difference",
    header: "Diferença (B - A)",
    render: (row) => {
      if (row.units_differ) return "Unidades diferentes: sem diferença";
      return row.difference === null ? NONE : `${signedDecimal(row.difference)} ${row.b?.unit}`;
    },
  },
  {
    key: "percent",
    header: "Variação",
    render: (row) => signedPercent(row.difference_percent),
  },
];

/** A visão "Comparar exames": marcador a marcador (RF10.7). */
export function CompareExams() {
  const options = useHealthOptions();
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [period, setPeriod] = useState<Period>(NO_PERIOD);
  const exams = options.data?.exams;
  // Datas ISO se comparam como texto; as pontas entram.
  const inPeriod = exams?.filter(
    ({ collected_on }) =>
      (!period.from || collected_on >= period.from) && (!period.to || collected_on <= period.to),
  );
  // Um exame excluído ou fora do período deixa de estar escolhido (e de ser consultado).
  const chosen = (id: string) => (inPeriod?.some((exam) => String(exam.id) === id) ? id : "");
  const comparison = useExamComparison(chosen(a), chosen(b));

  if (!exams || !inPeriod) {
    return options.isError ? (
      <LoadError
        message="Não foi possível carregar os seus exames."
        onRetry={() => {
          void options.refetch();
        }}
      />
    ) : (
      <Spinner size={24} />
    );
  }
  if (exams.length < 2) {
    return <p className="text-muted">Registre pelo menos dois exames para compará-los.</p>;
  }

  const choices = inPeriod.map((exam) => ({
    value: String(exam.id),
    label: `${day(exam.collected_on)} · ${exam.name}`,
  }));
  const same = chosen(a) !== "" && a === b;

  const pickers = (
    <>
      <div className="grid gap-3 sm:grid-cols-2">
        <Select
          label="Exame A"
          placeholder="Escolha um exame"
          options={choices}
          value={chosen(a)}
          onChange={(event) => {
            setA(event.target.value);
          }}
        />
        <Select
          label="Exame B"
          placeholder="Escolha um exame"
          options={choices}
          value={chosen(b)}
          onChange={(event) => {
            setB(event.target.value);
          }}
          error={same ? "Escolha dois exames diferentes." : undefined}
        />
      </div>
      {comparison.isError ? (
        <LoadError
          message="Não foi possível comparar os exames."
          onRetry={() => {
            void comparison.refetch();
          }}
        />
      ) : comparison.data ? (
        <List
          caption="Comparação entre os exames"
          columns={columns}
          rows={comparison.data.rows}
          // O mesmo marcador pode vir repetido, até na mesma unidade: a posição desempata.
          rowKey={(row, index) => `${row.marker_id}-${index}`}
          empty={<p className="text-muted">Nenhum dos dois exames tem resultados.</p>}
        />
      ) : (
        comparison.isLoading && <Spinner size={24} />
      )}
    </>
  );

  return (
    <div className="flex flex-col gap-4">
      <PeriodFilter value={period} onChange={setPeriod} years={options.data?.years} />
      {periodInverted(period) ? null : inPeriod.length === 0 ? (
        <p className="text-muted">Nenhum exame neste período.</p>
      ) : inPeriod.length === 1 ? (
        <p className="text-muted">
          Registre pelo menos dois exames neste período para compará-los.
        </p>
      ) : (
        pickers
      )}
    </div>
  );
}
