import { useEffect, useId, useRef, type ReactNode } from "react";

import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { FormError } from "../../pages/auth/AuthLayout";
import { formError, useFocusOnError } from "../auth/forms";

/** Propriedades do {@link SectionForm}. */
export interface SectionFormProps {
  title: string;
  /** Erro da última gravação. */
  error: Error | null;
  saving: boolean;
  onSubmit: () => void;
  /** Sem ele, o formulário não mostra "Cancelar" (ex.: cadastro inicial obrigatório). */
  onCancel?: (() => void) | undefined;
  children: ReactNode;
}

/**
 * Formulário de criar e editar registro, embutido na tela da seção (não num
 * modal): assim dá para trocar de guia ou fechá-la com o texto a salvo (RF18).
 * Ao abrir, o foco vai para o primeiro campo.
 */
export function SectionForm({
  title,
  error,
  saving,
  onSubmit,
  onCancel,
  children,
}: SectionFormProps) {
  const titleId = useId();
  const form = useFocusOnError(error);
  const fields = useRef<HTMLDivElement>(null);
  useEffect(() => {
    fields.current?.querySelector<HTMLElement>("input, textarea, select")?.focus();
  }, []);

  return (
    <Card className="mb-4">
      <h2 id={titleId} className="mb-3 text-lg font-semibold">
        {title}
      </h2>
      <form
        ref={form}
        aria-labelledby={titleId}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (!saving) onSubmit();
        }}
      >
        <FormError message={formError(error)} />
        <div ref={fields} className="flex flex-col gap-4">
          {children}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button type="submit" loading={saving}>
            Salvar
          </Button>
          {onCancel && (
            <Button variant="secondary" onClick={onCancel} disabled={saving}>
              Cancelar
            </Button>
          )}
        </div>
      </form>
    </Card>
  );
}

/** Só os campos que a pessoa mudou em relação ao que o formulário abriu com. */
export function changedFields<Values extends object>(
  initial: Values,
  values: Values,
): Partial<Values> {
  return Object.fromEntries(
    Object.entries(values).filter(([name, value]) => initial[name as keyof Values] !== value),
  ) as Partial<Values>;
}
