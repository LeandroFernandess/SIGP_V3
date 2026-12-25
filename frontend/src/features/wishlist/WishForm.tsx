import { useRef, useState } from "react";

import { Input } from "../../components/Input";
import { Select } from "../../components/Select";
import { Textarea } from "../../components/Textarea";
import { moneyInput, parseMoney } from "../../lib/format";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { changedFields, SectionForm } from "../sections/SectionForm";
import { useSaveWish, type Wish, type WishlistOptions, type WishValues } from "./api";

/** Preço e prioridade ficam como o texto do campo. */
interface FormValues {
  title: string;
  description: string;
  link: string;
  price: string;
  priority: string;
}

const EMPTY: FormValues = { title: "", description: "", link: "", price: "", priority: "2" };

const INVALID_PRICE = "Informe um valor como 1.234,56.";

const valuesOf = (wish: Wish | undefined): FormValues =>
  wish
    ? {
        title: wish.title,
        description: wish.description ?? "",
        link: wish.link ?? "",
        price: moneyInput(wish.estimated_price),
        priority: String(wish.priority ?? EMPTY.priority),
      }
    : EMPTY;

/** Só o que veio; o preço já foi conferido por quem chama. */
const toApi = ({ price, priority, ...values }: Partial<FormValues>): Partial<WishValues> => ({
  ...values,
  ...(price !== undefined && { estimated_price: parseMoney(price) ?? null }),
  ...(priority !== undefined && { priority: Number(priority) as WishValues["priority"] }),
});

/** Propriedades do {@link WishForm}. */
export interface WishFormProps {
  /** O desejo em edição; sem ele, cria um. */
  wish?: Wish | undefined;
  options: WishlistOptions | undefined;
  /** Gravou. */
  onSaved: (created: boolean) => void;
  onCancel: () => void;
}

/** Criar e editar um desejo. A edição envia só o que mudou. */
export function WishForm({ wish, options, onSaved, onCancel }: WishFormProps) {
  const [initial] = useState(() => valuesOf(wish));
  const [values, setValues] = useState(initial);
  const [priceError, setPriceError] = useState<string>();
  const priceField = useRef<HTMLInputElement>(null);
  const save = useSaveWish();
  const changed = changedFields(initial, values);
  useDirtyForm(Object.keys(changed).length > 0);

  const set = <Name extends keyof FormValues>(name: Name, value: FormValues[Name]) => {
    setValues((current) => ({ ...current, [name]: value }));
  };
  /** Mostra como o valor foi entendido: "1500" vira "1.500,00". */
  const formatPrice = () => {
    const parsed = parseMoney(values.price);
    if (typeof parsed === "string") set("price", moneyInput(parsed));
  };
  const submit = () => {
    if (wish && Object.keys(changed).length === 0) {
      onCancel();
      return;
    }
    // Texto que não é um valor não vai à API: ela poderia ler "1.000" como um.
    if (parseMoney(values.price) === undefined) {
      setPriceError(INVALID_PRICE);
      priceField.current?.focus();
      return;
    }
    save.mutate(
      { id: wish?.id, values: toApi(wish ? changed : values) },
      {
        onSuccess: () => {
          onSaved(!wish);
        },
      },
    );
  };

  return (
    <SectionForm
      title={wish ? "Editar desejo" : "Novo desejo"}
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
        <Input
          ref={priceField}
          label="Preço estimado (R$)"
          hint="Opcional. Ex.: 1.234,56"
          inputMode="decimal"
          autoComplete="off"
          value={values.price}
          onChange={(event) => {
            setPriceError(undefined);
            set("price", event.target.value);
          }}
          onBlur={formatPrice}
          error={priceError ?? fieldError(save.error, "estimated_price")}
        />
        <Select
          label="Prioridade"
          options={(options?.priorities ?? []).map(({ value, label }) => ({
            value: String(value),
            label,
          }))}
          value={values.priority}
          onChange={(event) => {
            set("priority", event.target.value);
          }}
          error={fieldError(save.error, "priority")}
        />
      </div>
      <Input
        label="Link"
        hint="Opcional. Começa com http:// ou https://."
        type="url"
        maxLength={2000}
        autoComplete="off"
        value={values.link}
        onChange={(event) => {
          set("link", event.target.value);
        }}
        error={fieldError(save.error, "link")}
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
