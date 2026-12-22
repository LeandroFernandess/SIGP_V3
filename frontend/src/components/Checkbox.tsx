import { useId, type ComponentPropsWithRef } from "react";

import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { FieldError } from "./Field";

/** Propriedades do {@link Checkbox}. */
export interface CheckboxProps extends Omit<ComponentPropsWithRef<"input">, "type"> {
  label: string;
  error?: string | undefined;
}

/** Caixa de marcação nativa, com o rótulo clicável. */
export function Checkbox({ label, error, className, ...props }: CheckboxProps) {
  const errorId = `${useId()}-error`;

  return (
    <div className={cx("flex flex-col gap-1", className)}>
      <label className="flex min-h-11 items-center gap-2 has-disabled:opacity-60">
        <span className="relative inline-flex size-5 shrink-0">
          <input
            {...props}
            type="checkbox"
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId : undefined}
            className={
              "peer size-5 appearance-none rounded-[4px] border border-border-strong bg-bg " +
              "checked:border-primary checked:bg-primary aria-invalid:border-danger"
            }
          />
          <Icon
            name="check"
            size={16}
            className="pointer-events-none absolute inset-0 m-auto text-on-primary opacity-0 peer-checked:opacity-100"
          />
        </span>
        <span>{label}</span>
      </label>
      {error && <FieldError id={errorId} message={error} />}
    </div>
  );
}
