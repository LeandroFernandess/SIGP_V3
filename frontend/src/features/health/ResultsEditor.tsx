import { useEffect, useRef } from "react";

import { Button } from "../../components/Button";
import { IconButton } from "../../components/IconButton";
import { Input } from "../../components/Input";
import { MarkerInput } from "./MarkerInput";
import { emptyDraft, type ResultDraft, type ResultErrors } from "./results";

/** Propriedades do {@link ResultsEditor}. */
export interface ResultsEditorProps {
  rows: readonly ResultDraft[];
  onChange: (rows: ResultDraft[]) => void;
  errors: ResultErrors;
}

/**
 * A tabela de resultados editável (RF10.3): um bloco por resultado, com marcador,
 * valor, unidade, faixa e observação. É controlada, para o formulário do exame e
 * a revisão das sugestões da IA (Sprint 9C) usarem a mesma.
 */
export function ResultsEditor({ rows, onChange, errors }: ResultsEditorProps) {
  const addButton = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const added = useRef<string>(undefined);

  // A linha nova recebe o foco no marcador.
  useEffect(() => {
    if (!added.current) return;
    list.current?.querySelector<HTMLInputElement>(`[data-row="${added.current}"] input`)?.focus();
    added.current = undefined;
  }, [rows]);

  const set = (key: string, field: Exclude<keyof ResultDraft, "key">, text: string) => {
    onChange(rows.map((row) => (row.key === key ? { ...row, [field]: text } : row)));
  };
  const add = () => {
    const row = emptyDraft();
    added.current = row.key;
    onChange([...rows, row]);
  };

  return (
    <fieldset className="flex min-w-0 flex-col gap-3">
      <legend className="mb-2 text-base font-semibold">Resultados</legend>
      {rows.length === 0 && <p className="text-sm text-muted">Nenhum resultado digitado.</p>}
      <ol ref={list} className="flex flex-col gap-3">
        {rows.map((row, index) => {
          const error = errors[row.key];
          const number = index + 1;
          return (
            <li key={row.key} data-row={row.key}>
              <div
                role="group"
                aria-label={`Resultado ${number}`}
                className="flex flex-col gap-3 rounded-md border border-border p-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <span aria-hidden="true" className="text-sm font-semibold text-muted">
                    Resultado {number}
                  </span>
                  <IconButton
                    icon="trash"
                    label={`Remover resultado ${number}`}
                    onClick={() => {
                      onChange(rows.filter((item) => item.key !== row.key));
                      addButton.current?.focus();
                    }}
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
                  <div className="lg:col-span-2">
                    <MarkerInput
                      label="Marcador"
                      required
                      value={row.marker}
                      onChange={(event) => {
                        set(row.key, "marker", event.target.value);
                      }}
                      error={error?.marker}
                    />
                  </div>
                  <Input
                    label="Valor"
                    required
                    inputMode="decimal"
                    autoComplete="off"
                    value={row.value}
                    onChange={(event) => {
                      set(row.key, "value", event.target.value);
                    }}
                    error={error?.value}
                  />
                  <Input
                    label="Unidade"
                    required
                    maxLength={40}
                    autoComplete="off"
                    autoCapitalize="none"
                    value={row.unit}
                    onChange={(event) => {
                      set(row.key, "unit", event.target.value);
                    }}
                    error={error?.unit}
                  />
                  <Input
                    label="Referência mínima"
                    inputMode="decimal"
                    autoComplete="off"
                    value={row.referenceMin}
                    onChange={(event) => {
                      set(row.key, "referenceMin", event.target.value);
                    }}
                    error={error?.reference_min}
                  />
                  <Input
                    label="Referência máxima"
                    inputMode="decimal"
                    autoComplete="off"
                    value={row.referenceMax}
                    onChange={(event) => {
                      set(row.key, "referenceMax", event.target.value);
                    }}
                    error={error?.reference_max}
                  />
                  <div className="sm:col-span-2 lg:col-span-6">
                    <Input
                      label="Observação"
                      maxLength={200}
                      autoComplete="off"
                      value={row.notes}
                      onChange={(event) => {
                        set(row.key, "notes", event.target.value);
                      }}
                      error={error?.notes}
                    />
                  </div>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
      <div>
        <Button ref={addButton} variant="secondary" icon="plus" onClick={add}>
          Adicionar resultado
        </Button>
      </div>
    </fieldset>
  );
}
