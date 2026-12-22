import { useId, type ReactNode } from "react";

import { Icon } from "../icons/Icon";

/** O que todo campo de formulário recebe. */
export interface FieldProps {
  label: string;
  /** Explicação curta abaixo do campo. */
  hint?: string | undefined;
  /** Mensagem de erro (normalmente a devolvida pela API). */
  error?: string | undefined;
}

/** Atributos de acessibilidade que ligam o controle ao rótulo, à dica e ao erro. */
export interface ControlProps {
  id: string;
  "aria-invalid": boolean | undefined;
  "aria-describedby": string | undefined;
}

export const CONTROL_CLASS =
  "w-full min-h-11 rounded-sm border border-border-strong bg-bg px-3 text-base text-fg " +
  "placeholder:text-muted transition-colors duration-(--duration-state) enabled:hover:border-fg " +
  "disabled:opacity-60 aria-invalid:border-2 aria-invalid:border-danger";

/** Mensagem de erro de campo: ícone e texto, nunca só a cor. */
export function FieldError({ id, message }: { id: string; message: string }) {
  return (
    <p id={id} className="status-enter flex items-center gap-1.5 text-sm text-danger">
      <Icon name="alert-circle" size={16} />
      {message}
    </p>
  );
}

/** Rótulo, dica e erro em volta de um controle. */
export function Field({
  label,
  hint,
  error,
  required,
  id: givenId,
  children,
}: FieldProps & {
  required?: boolean | undefined;
  id?: string | undefined;
  children: (control: ControlProps) => ReactNode;
}) {
  const generated = useId();
  const id = givenId ?? generated;
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;

  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        {label}
        {required && (
          <span aria-hidden="true" className="text-danger">
            {" *"}
          </span>
        )}
      </label>
      {children({
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": [hintId, errorId].filter(Boolean).join(" ") || undefined,
      })}
      {hint && (
        <p id={hintId} className="text-sm text-muted">
          {hint}
        </p>
      )}
      {error && <FieldError id={`${id}-error`} message={error} />}
    </div>
  );
}
