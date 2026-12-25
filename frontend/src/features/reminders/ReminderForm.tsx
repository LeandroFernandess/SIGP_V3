import { useRef, useState } from "react";

import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { Textarea } from "../../components/Textarea";
import { today } from "../../lib/format";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { useSaveReminder, type Reminder, type ReminderOptions, type ReminderValues } from "./api";

/** Os campos de texto do formulário; o intervalo fica como foi digitado. */
interface FormValues {
  title: string;
  category: string;
  interval: string;
  unit: string;
  lastDone: string;
  notes: string;
}

const EMPTY: FormValues = {
  title: "",
  category: "other",
  interval: "1",
  unit: "months",
  lastDone: "",
  notes: "",
};

const INVALID_INTERVAL = "Informe um número inteiro de 1 a 1.000.";

const valuesOf = (reminder: Reminder | undefined): FormValues =>
  reminder
    ? {
        title: reminder.title,
        category: reminder.category ?? "other",
        interval: String(reminder.interval_value),
        unit: reminder.interval_unit,
        lastDone: reminder.last_done_on,
        notes: reminder.notes ?? "",
      }
    : { ...EMPTY, lastDone: today() };

/** Só o que veio; o intervalo já foi conferido por quem chama. */
const toApi = ({
  interval,
  lastDone,
  category,
  unit,
  ...values
}: Partial<FormValues>): Partial<ReminderValues> => ({
  ...values,
  ...(category !== undefined && { category: category as ReminderValues["category"] }),
  ...(unit !== undefined && { interval_unit: unit as ReminderValues["interval_unit"] }),
  ...(interval !== undefined && { interval_value: Number(interval) }),
  ...(lastDone !== undefined && { last_done_on: lastDone }),
});

/** Propriedades do {@link ReminderForm}. */
export interface ReminderFormProps {
  /** O lembrete em edição; sem ele, cria um. */
  reminder?: Reminder | undefined;
  options: ReminderOptions | undefined;
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/** Criar e editar um lembrete. A edição envia só o que mudou (RF15). */
export function ReminderForm({ reminder, options, onSaved, onCancel }: ReminderFormProps) {
  const [initial] = useState(() => valuesOf(reminder));
  const [values, setValues] = useState(initial);
  const [intervalError, setIntervalError] = useState<string>();
  const intervalField = useRef<HTMLInputElement>(null);
  const save = useSaveReminder();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0);

  const set = <Name extends keyof FormValues>(name: Name, value: FormValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };

  const submit = () => {
    if (reminder && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    const interval = values.interval.trim();
    if (!/^\d+$/.test(interval) || Number(interval) < 1 || Number(interval) > 1000) {
      setIntervalError(INVALID_INTERVAL);
      intervalField.current?.focus();
      return;
    }
    save.mutate(
      { id: reminder?.id, values: toApi(reminder ? changed : { ...values, interval }) },
      {
        onSuccess: () => {
          onSaved(!reminder);
        },
      },
    );
  };

  return (
    <SectionForm
      title={reminder ? "Editar lembrete" : "Novo lembrete"}
      error={save.error}
      saving={save.isPending}
      onSubmit={submit}
      onCancel={onCancel}
    >
      <Input
        label="Título"
        required
        maxLength={200}
        autoComplete="off"
        value={values.title}
        onChange={(event) => {
          set("title", event.target.value);
        }}
        error={fieldError(save.error, "title")}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select
          label="Categoria"
          options={options?.categories ?? []}
          value={values.category}
          onChange={(event) => {
            set("category", event.target.value);
          }}
          error={fieldError(save.error, "category")}
        />
        <div className="grid grid-cols-2 gap-3">
          <Input
            ref={intervalField}
            label="Intervalo"
            hint="A cada"
            required
            inputMode="numeric"
            autoComplete="off"
            value={values.interval}
            onChange={(event) => {
              setIntervalError(undefined);
              set("interval", event.target.value);
            }}
            error={intervalError ?? fieldError(save.error, "interval_value")}
          />
          <Select
            label="Unidade"
            options={options?.units ?? []}
            value={values.unit}
            onChange={(event) => {
              set("unit", event.target.value);
            }}
            error={fieldError(save.error, "interval_unit")}
          />
        </div>
      </div>
      <Input
        label="Última vez"
        required
        type="date"
        value={values.lastDone}
        onChange={(event) => {
          set("lastDone", event.target.value);
        }}
        error={fieldError(save.error, "last_done_on")}
      />
      <Textarea
        label="Observações"
        maxLength={2000}
        rows={3}
        value={values.notes}
        onChange={(event) => {
          set("notes", event.target.value);
        }}
        error={fieldError(save.error, "notes")}
      />
    </SectionForm>
  );
}
