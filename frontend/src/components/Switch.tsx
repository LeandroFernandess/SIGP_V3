import { useId } from "react";

import { cx } from "../lib/cx";
import { Spinner } from "./Spinner";

/** Propriedades do {@link Switch}. */
export interface SwitchProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  /** Salvando a troca. */
  loading?: boolean;
  className?: string | undefined;
}

/** Chave liga/desliga (WAI-ARIA `switch`). */
export function Switch({
  label,
  checked,
  onChange,
  disabled = false,
  loading = false,
  className,
}: SwitchProps) {
  const labelId = useId();
  const controlId = useId();

  return (
    <div className={cx("flex min-h-11 items-center justify-between gap-3", className)}>
      <label id={labelId} htmlFor={controlId} className="flex min-h-11 flex-1 items-center">
        {label}
      </label>
      <span className="flex items-center gap-2">
        {loading && <Spinner size={16} label="Salvando" />}
        <button
          id={controlId}
          type="button"
          role="switch"
          aria-checked={checked}
          aria-labelledby={labelId}
          aria-busy={loading || undefined}
          disabled={disabled || loading}
          onClick={() => {
            onChange(!checked);
          }}
          className="group inline-flex size-11 items-center justify-center rounded-sm disabled:opacity-60"
        >
          <span
            aria-hidden="true"
            className={
              "relative h-6 w-11 rounded-full border border-border-strong bg-bg transition-colors " +
              "duration-(--duration-state) group-aria-checked:border-primary group-aria-checked:bg-primary"
            }
          >
            <span
              className={
                "absolute top-1/2 left-0.5 size-4.5 -translate-y-1/2 rounded-full bg-border-strong " +
                "transition-transform duration-(--duration-state) ease-out " +
                "group-aria-checked:translate-x-5 group-aria-checked:bg-on-primary"
              }
            />
          </span>
        </button>
      </span>
    </div>
  );
}
