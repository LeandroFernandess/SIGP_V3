import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { oneYearBefore, today } from "../../lib/format";
import { calendarYear, NO_PERIOD, periodInverted, wholeYear, type Period } from "./api";

interface PeriodProps {
  value: Period;
  onChange: (period: Period) => void;
  /** Anos com exame; sem nenhum, o campo "Ano" não aparece. */
  years?: readonly number[] | undefined;
}

/** O campo "Ano" e os campos "De" e "Até" de um período. */
export function PeriodFields({ value, onChange, years }: PeriodProps) {
  const year = wholeYear(value);
  // O ano inteiro já escolhido aparece mesmo sem exame nele (ou depois de excluído).
  const offered =
    year === undefined || years?.includes(year)
      ? years
      : [...(years ?? []), year].sort((one, other) => other - one);

  return (
    <>
      {years !== undefined && years.length > 0 && (
        <div className="w-full sm:w-40">
          <Select
            label="Ano"
            placeholder="Todos os anos"
            options={(offered ?? []).map((item) => ({ value: String(item), label: String(item) }))}
            value={year === undefined ? "" : String(year)}
            onChange={(event) => {
              const chosen = event.target.value;
              onChange(chosen ? calendarYear(Number(chosen)) : NO_PERIOD);
            }}
          />
        </div>
      )}
      <div className="min-w-36 flex-1 sm:max-w-48">
        <Input
          type="date"
          label="De"
          value={value.from}
          onChange={(event) => {
            onChange({ ...value, from: event.target.value });
          }}
        />
      </div>
      <div className="min-w-36 flex-1 sm:max-w-48">
        <Input
          type="date"
          label="Até"
          value={value.to}
          onChange={(event) => {
            onChange({ ...value, to: event.target.value });
          }}
          error={periodInverted(value) ? "O fim não pode ser antes do começo." : undefined}
        />
      </div>
    </>
  );
}

/** Filtro por período (RF10.7), com os atalhos. */
export function PeriodFilter({ value, onChange, years }: PeriodProps) {
  return (
    <fieldset className="flex min-w-0 flex-wrap items-start gap-2">
      <legend className="sr-only">Período</legend>
      <PeriodFields value={value} onChange={onChange} years={years} />
      <div className="flex gap-2 self-end">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            onChange({ from: oneYearBefore(today()), to: today() });
          }}
        >
          Últimos 12 meses
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            onChange(NO_PERIOD);
          }}
        >
          Tudo
        </Button>
      </div>
    </fieldset>
  );
}
