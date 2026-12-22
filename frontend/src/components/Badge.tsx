import type { ReactNode } from "react";

import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";

/** Sentido do {@link Badge}. */
export type BadgeTone = "neutral" | "danger" | "success" | "warning";

/** Propriedades do {@link Badge}. */
export interface BadgeProps {
  tone?: BadgeTone;
  /** Ícone; os tons de estado já têm um (PRD §12.2: cor nunca vem sozinha). */
  icon?: IconName;
  children: ReactNode;
}

const TONES: Record<BadgeTone, { className: string; icon?: IconName }> = {
  neutral: { className: "border-border bg-surface-soft text-fg" },
  danger: { className: "border-danger bg-bg text-danger", icon: "alert-circle" },
  success: { className: "border-success bg-bg text-success", icon: "check-circle" },
  warning: { className: "border-warning bg-bg text-warning", icon: "alert-triangle" },
};

/**
 * Selo curto de categoria ou estado.
 *
 * Os tons de estado levam o próprio fundo `bg`: sobre `surface-soft` (linha em
 * hover) o alerta ficaria em 4,49:1, abaixo do mínimo de texto.
 */
export function Badge({ tone = "neutral", icon, children }: BadgeProps) {
  const glyph = icon ?? TONES[tone].icon;

  return (
    <span
      className={cx(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-sm font-semibold",
        TONES[tone].className,
      )}
    >
      {glyph && <Icon name={glyph} size={16} />}
      {children}
    </span>
  );
}
