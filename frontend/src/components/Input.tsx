import type { ComponentPropsWithRef } from "react";

import { cx } from "../lib/cx";
import { CONTROL_CLASS, Field, type FieldProps } from "./Field";

/** Propriedades do {@link Input}. */
export type InputProps = FieldProps & ComponentPropsWithRef<"input">;

/** Campo de texto de uma linha, com rótulo, dica e erro. */
export function Input({ label, hint, error, className, id, ...props }: InputProps) {
  return (
    <Field label={label} hint={hint} error={error} required={props.required} id={id}>
      {(control) => <input {...props} {...control} className={cx(CONTROL_CLASS, className)} />}
    </Field>
  );
}
