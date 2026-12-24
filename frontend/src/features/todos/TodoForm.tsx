import { useState } from "react";

import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { Textarea } from "../../components/Textarea";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { useSaveTodo, type Todo, type TodoOptions, type TodoValues } from "./api";

const EMPTY: TodoValues = { title: "", description: "", category: "other", priority: "medium" };

const valuesOf = (todo: Todo | undefined): TodoValues =>
  todo
    ? {
        title: todo.title,
        description: todo.description ?? "",
        category: todo.category ?? EMPTY.category,
        priority: todo.priority ?? EMPTY.priority,
      }
    : EMPTY;

/** Propriedades do {@link TodoForm}. */
export interface TodoFormProps {
  /** A tarefa em edição; sem ela, cria uma. */
  todo?: Todo | undefined;
  options: TodoOptions | undefined;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/** Criar e editar uma tarefa. A edição envia só o que mudou. */
export function TodoForm({ todo, options, onSaved, onCancel }: TodoFormProps) {
  const [initial] = useState(() => valuesOf(todo));
  const [values, setValues] = useState(initial);
  const save = useSaveTodo();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0);

  const set = <Name extends keyof TodoValues>(name: Name, value: TodoValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  const submit = () => {
    if (todo && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    save.mutate(
      { id: todo?.id, values: todo ? changed : values },
      {
        onSuccess: () => {
          onSaved(!todo);
        },
      },
    );
  };

  return (
    <SectionForm
      title={todo ? "Editar tarefa" : "Nova tarefa"}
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
      <div className="grid gap-4 sm:grid-cols-2">
        <Select
          label="Categoria"
          options={options?.categories ?? []}
          value={values.category}
          onChange={(event) => {
            set("category", event.target.value as TodoValues["category"]);
          }}
          error={fieldError(save.error, "category")}
        />
        <Select
          label="Prioridade"
          options={options?.priorities ?? []}
          value={values.priority}
          onChange={(event) => {
            set("priority", event.target.value as TodoValues["priority"]);
          }}
          error={fieldError(save.error, "priority")}
        />
      </div>
    </SectionForm>
  );
}
