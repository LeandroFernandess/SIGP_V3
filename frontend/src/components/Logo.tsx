import Mark from "../illustrations/svg/logo.svg?react";

/** Propriedades do {@link Logo}. */
export interface LogoProps {
  /** Mostra só o símbolo (sidebar recolhida). */
  compact?: boolean;
  className?: string | undefined;
}

/** Marca do SIGP: símbolo em SVG e o nome. */
export function Logo({ compact = false, className }: LogoProps) {
  return (
    <span className={`inline-flex items-center gap-2 ${className ?? ""}`}>
      <Mark
        className="size-8 shrink-0"
        focusable="false"
        {...(compact ? { role: "img", "aria-label": "SIGP" } : { "aria-hidden": true })}
      />
      {!compact && <span className="font-display text-xl font-bold">SIGP</span>}
    </span>
  );
}
