import type { ComponentPropsWithRef } from "react";

import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";
import { BUTTON_BASE, BUTTON_VARIANTS, type ButtonVariant } from "./buttonStyles";
import { Spinner } from "./Spinner";

/** Propriedades do {@link IconButton}. */
export interface IconButtonProps extends Omit<ComponentPropsWithRef<"button">, "children"> {
  icon: IconName;
  /** Nome acessível, obrigatório porque o botão não tem texto. */
  label: string;
  variant?: ButtonVariant;
  loading?: boolean;
}

/** Botão só com ícone, com área de toque de 44 × 44 px. */
export function IconButton({
  icon,
  label,
  variant = "ghost",
  loading = false,
  disabled,
  className,
  type = "button",
  ...props
}: IconButtonProps) {
  return (
    <button
      {...props}
      type={type}
      aria-label={label}
      title={label}
      aria-busy={loading || undefined}
      disabled={disabled === true || loading}
      className={cx(BUTTON_BASE, BUTTON_VARIANTS[variant], "size-11 shrink-0", className)}
    >
      {loading ? <Spinner decorative /> : <Icon name={icon} />}
    </button>
  );
}
