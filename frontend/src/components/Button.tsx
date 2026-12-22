import type { ComponentPropsWithRef } from "react";

import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";
import { BUTTON_BASE, BUTTON_VARIANTS, type ButtonVariant } from "./buttonStyles";
import { Spinner } from "./Spinner";

/** Propriedades do {@link Button}. */
export interface ButtonProps extends ComponentPropsWithRef<"button"> {
  variant?: ButtonVariant;
  size?: "sm" | "md";
  /** Ação em andamento: mostra o indicador e bloqueia novo clique. */
  loading?: boolean;
  /** Ícone antes do texto. */
  icon?: IconName;
}

/** Botão do design system. O padrão é `type="button"`, para não enviar formulários. */
export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  disabled,
  className,
  children,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      {...props}
      type={type}
      aria-busy={loading || undefined}
      disabled={disabled === true || loading}
      className={cx(
        BUTTON_BASE,
        BUTTON_VARIANTS[variant],
        size === "sm" ? "px-3 text-sm" : "px-5",
        className,
      )}
    >
      {loading ? <Spinner decorative size={16} /> : icon && <Icon name={icon} size={16} />}
      {children}
    </button>
  );
}
