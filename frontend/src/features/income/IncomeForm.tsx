import { useRef, useState } from "react";

import { Input } from "../../components/Input";
import { moneyInput, parseMoney } from "../../lib/format";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError } from "../auth/forms";
import { SectionForm } from "../sections/SectionForm";
import { useSaveSalary, type Salary } from "./api";

const INVALID = "Informe um valor como 4.250,50.";
const MISSING = "Informe o salário mensal.";

/** Propriedades do {@link IncomeForm}. */
export interface IncomeFormProps {
  /** O salário em edição; sem ele, cadastra o primeiro. */
  salary?: Salary | undefined;
  /** Gravou. */
  onSaved: () => void;
  /** Sem ele, o formulário inicial (sem salário) não mostra "Cancelar". */
  onCancel?: (() => void) | undefined;
}

/** Cadastrar o primeiro salário e alterar o valor salvo (RF09). */
export function IncomeForm({ salary, onSaved, onCancel }: IncomeFormProps) {
  const [initial] = useState(() => moneyInput(salary?.amount));
  const [amount, setAmount] = useState(initial);
  const [clientError, setClientError] = useState<string>();
  const field = useRef<HTMLInputElement>(null);
  const save = useSaveSalary();
  useDirtyForm(salary ? amount !== initial : amount.trim() !== "");

  /** Mostra como o valor foi entendido: "4250" vira "4.250,00". */
  const formatAmount = () => {
    const parsed = parseMoney(amount);
    if (typeof parsed === "string") setAmount(moneyInput(parsed));
  };

  const submit = () => {
    if (salary && amount === initial) {
      onCancel?.();
      return;
    }
    // Texto que não é um valor não vai à API: "12.50" é recusado, não lido como 1250.
    const parsed = parseMoney(amount);
    if (parsed === undefined) {
      setClientError(INVALID);
      field.current?.focus();
      return;
    }
    if (parsed === null) {
      setClientError(MISSING);
      field.current?.focus();
      return;
    }
    save.mutate(parsed, {
      onSuccess: () => {
        onSaved();
      },
    });
  };

  return (
    <SectionForm
      title={salary ? "Alterar salário" : "Cadastrar salário"}
      error={save.error}
      saving={save.isPending}
      onSubmit={submit}
      onCancel={onCancel}
    >
      <Input
        ref={field}
        label="Salário mensal (R$)"
        hint="Ex.: 4.250,50"
        required
        inputMode="decimal"
        autoComplete="off"
        value={amount}
        onChange={(event) => {
          setClientError(undefined);
          setAmount(event.target.value);
        }}
        onBlur={formatAmount}
        error={clientError ?? fieldError(save.error, "amount")}
      />
    </SectionForm>
  );
}
