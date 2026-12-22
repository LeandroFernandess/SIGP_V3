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
  danger: { className: "border-danger text-danger", icon: "alert-circle" },
  success: { className: "border-success text-success", icon: "check-circle" },
  warning: { className: "border-warning text-warning", icon: "alert-triangle" },
};

/** Selo curto de categoria ou estado. */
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
