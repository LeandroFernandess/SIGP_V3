import { useRef, useState } from "react";

import { FileUpload } from "../../components/FileUpload";
import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { Textarea } from "../../components/Textarea";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import {
  DOCUMENT_ACCEPT,
  DOCUMENT_RULES,
  useSaveDocument,
  type DocumentOptions,
  type DocumentValues,
  type StoredDocument,
} from "./api";

const EMPTY: DocumentValues = { name: "", category: "other", description: "" };

const valuesOf = (stored: StoredDocument | undefined): DocumentValues =>
  stored
    ? {
        name: stored.name,
        category: stored.category ?? EMPTY.category,
        description: stored.description ?? "",
      }
    : EMPTY;

/** Propriedades do {@link DocumentForm}. */
export interface DocumentFormProps {
  /** O documento em edição; sem ele, envia um novo. */
  stored?: StoredDocument | undefined;
  options: DocumentOptions;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/**
 * Enviar, editar e substituir o arquivo de um documento. A edição manda só o que
 * mudou. Um arquivo recusado aqui não deixa salvar: seria dar a entender que ele
 * foi trocado.
 */
export function DocumentForm({ stored, options, onSaved, onCancel }: DocumentFormProps) {
  const [initial] = useState(() => valuesOf(stored));
  const [values, setValues] = useState(initial);
  const [file, setFile] = useState<File | null>(null);
  const [refused, setRefused] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const save = useSaveDocument();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0 || file !== null);

  const set = <Name extends keyof DocumentValues>(name: Name, value: DocumentValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  const submit = () => {
    if (refused) {
      fileInput.current?.focus();
      return;
    }
    if (stored && !file && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    save.mutate(
      { id: stored?.id, values: stored ? changed : values, file },
      {
        onSuccess: () => {
          onSaved(!stored);
        },
      },
    );
  };

  return (
    <SectionForm
      title={stored ? "Editar documento" : "Novo documento"}
      error={save.error}
      saving={save.isPending}
      onSubmit={submit}
      onCancel={onCancel}
    >
      <Input
        label="Nome"
        required
        maxLength={200}
        autoComplete="off"
        value={values.name}
        onChange={(event) => {
          set("name", event.target.value);
        }}
        error={fieldError(save.error, "name")}
      />
      <Select
        label="Categoria"
        options={options.categories}
        value={values.category}
        onChange={(event) => {
          set("category", event.target.value as DocumentValues["category"]);
        }}
        error={fieldError(save.error, "category")}
      />
      <Textarea
        label="Descrição"
        maxLength={2000}
        rows={3}
        value={values.description}
        onChange={(event) => {
          set("description", event.target.value);
        }}
        error={fieldError(save.error, "description")}
      />
      <FileUpload
        {...DOCUMENT_RULES}
        title="Arquivo"
        label="Escolher arquivo"
        accept={DOCUMENT_ACCEPT}
        hint={`${DOCUMENT_RULES.typesLabel}, até 10 MB.`}
        required={!stored}
        current={stored ? { name: stored.original_filename, size: stored.size_bytes } : undefined}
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
        error={fieldError(save.error, "file")}
      />
    </SectionForm>
  );
}
