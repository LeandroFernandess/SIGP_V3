import type { ComponentPropsWithRef } from "react";

import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { CONTROL_CLASS, Field, type FieldProps } from "./Field";

/** Uma opção do {@link Select}. */
export interface SelectOption {
  value: string;
  label: string;
}

/** Propriedades do {@link Select}. */
export type SelectProps = FieldProps &
  Omit<ComponentPropsWithRef<"select">, "children"> & {
    options: readonly SelectOption[];
    /** Texto da opção vazia, quando a escolha pode ficar em branco. */
    placeholder?: string;
  };

/** Lista suspensa nativa, com rótulo, dica e erro. */
export function Select({
  label,
  hint,
  error,
  options,
  placeholder,
  className,
  id,
  ...props
}: SelectProps) {
  return (
    <Field label={label} hint={hint} error={error} required={props.required} id={id}>
      {(control) => (
        <span className="relative block">
          <select
            {...props}
            {...control}
            className={cx(CONTROL_CLASS, "appearance-none pr-10", className)}
          >
            {placeholder !== undefined && <option value="">{placeholder}</option>}
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <Icon
            name="chevron-down"
            size={16}
            className="pointer-events-none absolute inset-y-0 right-3 my-auto text-muted"
          />
        </span>
      )}
    </Field>
  );
}
