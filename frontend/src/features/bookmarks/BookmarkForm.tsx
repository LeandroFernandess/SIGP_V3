import { useState } from "react";

import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { Textarea } from "../../components/Textarea";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { useSaveBookmark, type Bookmark, type BookmarkOptions, type BookmarkValues } from "./api";

const EMPTY: BookmarkValues = { title: "", url: "", category: "other", description: "" };

const valuesOf = (bookmark: Bookmark | undefined): BookmarkValues =>
  bookmark
    ? {
        title: bookmark.title,
        url: bookmark.url,
        category: bookmark.category ?? EMPTY.category,
        description: bookmark.description ?? "",
      }
    : EMPTY;

/** Propriedades do {@link BookmarkForm}. */
export interface BookmarkFormProps {
  /** O link em edição; sem ele, cria um. */
  bookmark?: Bookmark | undefined;
  options: BookmarkOptions | undefined;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/**
 * Criar e editar um link. A edição envia só o que mudou. Quem recusa um endereço
 * que não seja `http` ou `https` é a API, no campo.
 */
export function BookmarkForm({ bookmark, options, onSaved, onCancel }: BookmarkFormProps) {
  const [initial] = useState(() => valuesOf(bookmark));
  const [values, setValues] = useState(initial);
  const save = useSaveBookmark();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0);

  const set = <Name extends keyof BookmarkValues>(name: Name, value: BookmarkValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  const submit = () => {
    if (bookmark && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    save.mutate(
      { id: bookmark?.id, values: bookmark ? changed : values },
      {
        onSuccess: () => {
          onSaved(!bookmark);
        },
      },
    );
  };

  return (
    <SectionForm
      title={bookmark ? "Editar link" : "Novo link"}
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
      <Input
        label="Endereço"
        hint="Começa com http:// ou https://."
        type="url"
        required
        maxLength={2000}
        autoComplete="off"
        value={values.url}
        onChange={(event) => {
          set("url", event.target.value);
        }}
        error={fieldError(save.error, "url")}
      />
      <Select
        label="Categoria"
        options={options?.categories ?? []}
        value={values.category}
        onChange={(event) => {
          set("category", event.target.value as BookmarkValues["category"]);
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
    </SectionForm>
  );
}
