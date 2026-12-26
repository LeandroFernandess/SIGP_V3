import { useState } from "react";

import { Checkbox } from "../../components/Checkbox";
import { List, type ListColumn } from "../../components/List";
import { LoadError } from "../../components/LoadError";
import { Spinner } from "../../components/Spinner";
import { decimal, decimalPlaces, today } from "../../lib/format";
import {
  calendarYear,
  periodInverted,
  useHealthOptions,
  usePeriodComparison,
  type PeriodFigures,
  type PeriodRow,
} from "./api";
import { PeriodFields } from "./PeriodFilter";

function Figures({ figures }: { figures: PeriodFigures }) {
  if (figures.count === 0) return <span className="text-muted">Sem medições</span>;
  // A média com as casas do que foi medido, e no mínimo duas.
  const places = Math.max(2, decimalPlaces(figures.min), decimalPlaces(figures.max));
  const items = [
    ["Medições", String(figures.count)],
    ["Média", decimal(figures.mean, places)],
    ["Mínimo", decimal(figures.min)],
    ["Máximo", decimal(figures.max)],
  ];
  return (
    <dl className="inline-grid grid-cols-[auto_auto] gap-x-3 text-left">
      {items.map(([term, value]) => (
        <div key={term} className="contents">
          <dt className="text-sm text-muted">{term}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

const columns: ListColumn<PeriodRow>[] = [
  {
    key: "marker",
    header: "Marcador",
    stacked: true,
    render: (row) => (
      <span className="wrap-anywhere">
        <span className="font-semibold">{row.marker}</span>{" "}
        <span className="text-sm text-muted">({row.unit})</span>
      </span>
    ),
  },
  { key: "first", header: "Período 1", render: (row) => <Figures figures={row.period1} /> },
  { key: "second", header: "Período 2", render: (row) => <Figures figures={row.period2} /> },
];

/** A visão "Comparar períodos": contagem, média, mínimo e máximo (RF10.7). */
export function ComparePeriods() {
  const year = Number(today().slice(0, 4));
  const [first, setFirst] = useState(() => calendarYear(year - 1));
  const [second, setSecond] = useState(() => calendarYear(year));
  // Todos entram; aqui ficam os desmarcados, para um marcador novo já vir marcado.
  const [off, setOff] = useState<ReadonlySet<number>>(() => new Set());
  const comparison = usePeriodComparison(first, second);
  const years = useHealthOptions().data?.years;

  const periods = [
    { label: "Período 1", value: first, set: setFirst },
    { label: "Período 2", value: second, set: setSecond },
  ];
  const incomplete = periods.some(({ value }) => !value.from || !value.to);
  const inverted = periods.some(({ value }) => periodInverted(value));
  const rows = comparison.data?.rows ?? [];
  const markers = [...new Map(rows.map((row) => [row.marker_id, row.marker]))];
  const shown = rows.filter((row) => !off.has(row.marker_id));

  const toggle = (id: number, checked: boolean) => {
    setOff((current) => {
      const next = new Set(current);
      if (checked) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  return (
    <div className="flex flex-col gap-4">
      {/* Lado a lado só onde "Ano", "De" e "Até" cabem numa linha em cada coluna. */}
      <div className="grid gap-4 xl:grid-cols-2">
        {periods.map(({ label, value, set }) => (
          <fieldset key={label} className="flex min-w-0 flex-wrap items-start gap-2">
            <legend className="mb-1 font-semibold">{label}</legend>
            <PeriodFields value={value} onChange={set} years={years} />
          </fieldset>
        ))}
      </div>
      {incomplete ? (
        <p className="text-muted">Preencha as datas dos dois períodos.</p>
      ) : inverted ? null : comparison.isError ? (
        <LoadError
          message="Não foi possível comparar os períodos."
          onRetry={() => {
            void comparison.refetch();
          }}
        />
      ) : !comparison.data ? (
        <Spinner size={24} />
      ) : rows.length === 0 ? (
        <p className="text-muted">Nenhum resultado nesses períodos.</p>
      ) : (
        <>
          <fieldset className="flex min-w-0 flex-wrap gap-x-4">
            <legend className="mb-1 font-semibold">Marcadores</legend>
            {markers.map(([id, name]) => (
              <Checkbox
                key={id}
                label={name}
                className="min-w-0 wrap-anywhere"
                checked={!off.has(id)}
                onChange={(event) => {
                  toggle(id, event.target.checked);
                }}
              />
            ))}
          </fieldset>
          <List
            caption="Comparação entre os períodos"
            columns={columns}
            rows={shown}
            rowKey={(row) => `${row.marker_id}-${row.unit}`}
            empty={<p className="text-muted">Marque ao menos um marcador.</p>}
          />
        </>
      )}
    </div>
  );
}
