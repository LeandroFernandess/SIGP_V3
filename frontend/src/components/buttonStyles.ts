/** Aparência comum de {@link Button} e {@link IconButton}. */
export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

export const BUTTON_BASE =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-sm font-semibold " +
  "transition-[background-color,border-color,color,opacity,scale] duration-(--duration-hover) " +
  "ease-standard active:scale-[0.97] disabled:opacity-60 disabled:active:scale-100";

export const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-primary text-on-primary enabled:hover:bg-primary-hover",
  secondary: "border border-border-strong text-fg enabled:hover:bg-surface-soft",
  ghost: "text-fg enabled:hover:bg-surface-soft",
  danger: "bg-danger text-bg enabled:hover:opacity-90",
};
