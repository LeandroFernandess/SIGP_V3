import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { oneYearBefore, today } from "../../lib/format";
import { NO_PERIOD, periodInverted, type Period } from "./api";

/** Os campos "De" e "Até" de um período. */
export function PeriodFields({
  value,
  onChange,
}: {
  value: Period;
  onChange: (period: Period) => void;
}) {
  return (
    <>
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

/** Filtro por período (RF10.4, RF10.6), com os atalhos. */
export function PeriodFilter({
  value,
  onChange,
}: {
  value: Period;
  onChange: (period: Period) => void;
}) {
  return (
    <fieldset className="flex min-w-0 flex-wrap items-start gap-2">
      <legend className="sr-only">Período</legend>
      <PeriodFields value={value} onChange={onChange} />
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
