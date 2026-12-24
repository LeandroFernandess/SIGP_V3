import { useState } from "react";

import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { useSaveItem, type ItemValues, type ShoppingItem, type ShoppingOptions } from "./api";

/** O campo de quantidade guarda o texto digitado: vazio não vira zero sozinho. */
interface FormValues {
  name: string;
  quantity: string;
  category: ItemValues["category"];
}

const EMPTY: FormValues = { name: "", quantity: "1", category: "other" };

const valuesOf = (item: ShoppingItem | undefined): FormValues =>
  item
    ? {
        name: item.name,
        quantity: String(item.quantity ?? 1),
        category: item.category ?? EMPTY.category,
      }
    : EMPTY;

/** Quem recusa quantidade vazia, quebrada ou menor que 1 é a API, no campo. */
const toApi = ({ quantity, ...values }: Partial<FormValues>): Partial<ItemValues> => ({
  ...values,
  ...(quantity !== undefined && { quantity: Number(quantity) }),
});

/** Propriedades do {@link ItemForm}. */
export interface ItemFormProps {
  /** O item em edição; sem ele, cria um. */
  item?: ShoppingItem | undefined;
  options: ShoppingOptions | undefined;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/** Criar e editar um item. A edição envia só o que mudou. */
export function ItemForm({ item, options, onSaved, onCancel }: ItemFormProps) {
  const [initial] = useState(() => valuesOf(item));
  const [values, setValues] = useState(initial);
  const save = useSaveItem();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0);

  const set = <Name extends keyof FormValues>(name: Name, value: FormValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  const submit = () => {
    if (item && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    save.mutate(
      { id: item?.id, values: toApi(item ? changed : values) },
      {
        onSuccess: () => {
          onSaved(!item);
        },
      },
    );
  };

  return (
    <SectionForm
      title={item ? "Editar item" : "Novo item"}
      error={save.error}
      saving={save.isPending}
      onSubmit={submit}
      onCancel={onCancel}
    >
      <Input
        label="Item"
        required
        maxLength={100}
        autoComplete="off"
        value={values.name}
        onChange={(event) => {
          set("name", event.target.value);
        }}
        error={fieldError(save.error, "name")}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Quantidade"
          type="number"
          inputMode="numeric"
          min={1}
          step={1}
          required
          value={values.quantity}
          onChange={(event) => {
            set("quantity", event.target.value);
          }}
          error={fieldError(save.error, "quantity")}
        />
        <Select
          label="Categoria"
          options={options?.categories ?? []}
          value={values.category}
          onChange={(event) => {
            set("category", event.target.value as ItemValues["category"]);
          }}
          error={fieldError(save.error, "category")}
        />
      </div>
    </SectionForm>
  );
}
