import { useEffect, useRef, useState } from "react";

import { FileUpload } from "../../components/FileUpload";
import { Input } from "../../components/Input";
import { Textarea } from "../../components/Textarea";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { AiReading } from "./AiReading";
import {
  EXAM_ACCEPT,
  EXAM_RULES,
  useSaveExam,
  type AiRead,
  type Exam,
  type ExamValues,
} from "./api";
import { ResultsEditor } from "./ResultsEditor";
import {
  apiResultErrors,
  checkDrafts,
  draftsFrom,
  draftsFromSuggestions,
  fingerprint,
  isBlank,
  type ResultErrors,
} from "./results";

const valuesOf = (exam: Exam | undefined): ExamValues => ({
  collected_on: exam?.collected_on ?? "",
  name: exam?.name ?? "",
  specialty: exam?.specialty ?? "",
  lab: exam?.lab ?? "",
  doctor: exam?.doctor ?? "",
  notes: exam?.notes ?? "",
});

/** Os campos de uma linha de texto, na ordem do RF10.1. */
const TEXT_FIELDS = [
  ["specialty", "Especialidade"],
  ["lab", "Laboratório"],
  ["doctor", "Médico solicitante"],
] as const;

/** Propriedades do {@link ExamForm}. */
export interface ExamFormProps {
  /** O exame em edição; sem ele, registra um novo. */
  exam?: Exam | undefined;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/**
 * Registrar e editar um exame: os dados, o laudo e os resultados (RF10.1-10.3).
 * A edição manda só o que mudou; um arquivo recusado aqui não deixa salvar.
 */
export function ExamForm({ exam, onSaved, onCancel }: ExamFormProps) {
  const [initial] = useState(() => ({
    values: valuesOf(exam),
    rows: draftsFrom(exam?.results ?? []),
  }));
  const [values, setValues] = useState(initial.values);
  const [rows, setRows] = useState(initial.rows);
  const [file, setFile] = useState<File | null>(null);
  const [refused, setRefused] = useState(false);
  const [localErrors, setLocalErrors] = useState<ResultErrors>({});
  // As linhas que foram no último envio, para o erro da API voltar ao lugar.
  const [sentKeys, setSentKeys] = useState<readonly string[]>([]);
  const fileInput = useRef<HTMLInputElement>(null);
  const fields = useRef<HTMLDivElement>(null);
  const save = useSaveExam();
  const changed = changedFields(initial.values, values);
  const rowsChanged = fingerprint(rows) !== fingerprint(initial.rows);
  useDirtyForm(Object.keys(changed).length > 0 || rowsChanged || file !== null);

  const errors = { ...apiResultErrors(save.error, sentKeys), ...localErrors };

  useEffect(() => {
    if (Object.keys(localErrors).length > 0) {
      fields.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
    }
  }, [localErrors]);

  const set = (name: keyof ExamValues, value: string) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  // Chega depois da espera: só atualizações a partir do estado de agora.
  const suggest = (reading: AiRead) => {
    setRows(draftsFromSuggestions(reading.results));
    setLocalErrors({});
    setSentKeys([]);
    save.reset();
    setValues((current) => (current.lab ? current : { ...current, lab: reading.lab }));
  };
  const submit = () => {
    if (refused) {
      fileInput.current?.focus();
      return;
    }
    const checked = checkDrafts(rows);
    setLocalErrors(checked.errors);
    if (Object.keys(checked.errors).length > 0) {
      save.reset();
      return;
    }
    if (exam && !file && !rowsChanged && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    setSentKeys(checked.keys);
    save.mutate(
      {
        id: exam?.id,
        values: exam ? changed : values,
        results: exam && !rowsChanged ? undefined : checked.results,
        file,
      },
      {
        onSuccess: () => {
          onSaved(!exam);
        },
      },
    );
  };

  return (
    <SectionForm
      title={exam ? "Editar exame" : "Novo exame"}
      error={save.error}
      saving={save.isPending}
      onSubmit={submit}
      onCancel={onCancel}
    >
      <div ref={fields} className="flex min-w-0 flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            type="date"
            label="Data da coleta"
            required
            value={values.collected_on}
            onChange={(event) => {
              set("collected_on", event.target.value);
            }}
            error={fieldError(save.error, "collected_on")}
          />
          <Input
            label="Nome do exame"
            required
            maxLength={200}
            autoComplete="off"
            value={values.name}
            onChange={(event) => {
              set("name", event.target.value);
            }}
            error={fieldError(save.error, "name")}
          />
          {TEXT_FIELDS.map(([name, label]) => (
            <Input
              key={name}
              label={label}
              maxLength={200}
              autoComplete="off"
              value={values[name]}
              onChange={(event) => {
                set(name, event.target.value);
              }}
              error={fieldError(save.error, name)}
            />
          ))}
        </div>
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
        <FileUpload
          {...EXAM_RULES}
          title="Laudo"
          label="Escolher arquivo"
          accept={EXAM_ACCEPT}
          hint={`${EXAM_RULES.typesLabel}, até 10 MB.`}
          required={!exam}
          current={exam ? { name: exam.original_filename, size: exam.size_bytes } : undefined}
          file={file}
          inputRef={fileInput}
          disabled={save.isPending}
          onChange={(next) => {
            setFile(next);
            // O erro da API era sobre o arquivo anterior.
            save.reset();
          }}
          onRefusal={(message) => {
            setRefused(message !== undefined);
          }}
          error={fieldError(save.error, "report_file")}
        />
        <AiReading
          exam={exam}
          newFile={file !== null}
          hasRows={rows.some((row) => !isBlank(row))}
          onSuggestions={suggest}
        />
        <ResultsEditor rows={rows} onChange={setRows} errors={errors} />
        {fieldError(save.error, "results") && (
          <p role="alert" className="text-sm text-danger">
            {fieldError(save.error, "results")}
          </p>
        )}
      </div>
    </SectionForm>
  );
}
