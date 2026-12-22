import type { ComponentPropsWithRef } from "react";

import { cx } from "../lib/cx";
import { CONTROL_CLASS, Field, type FieldProps } from "./Field";

/** Propriedades do {@link Textarea}. */
export type TextareaProps = FieldProps & ComponentPropsWithRef<"textarea">;

/** Campo de texto longo, com rótulo, dica e erro. */
export function Textarea({ label, hint, error, className, id, rows = 4, ...props }: TextareaProps) {
  return (
    <Field label={label} hint={hint} error={error} required={props.required} id={id}>
      {(control) => (
        <textarea
          {...props}
          {...control}
          rows={rows}
          className={cx(CONTROL_CLASS, "py-2", className)}
        />
      )}
    </Field>
  );
}
