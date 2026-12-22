import { cx } from "../lib/cx";

/** Propriedades do {@link Spinner}. */
export interface SpinnerProps {
  size?: 16 | 20 | 24;
  /** Texto lido pelo leitor de tela. */
  label?: string;
  /** Dentro de um controle que já anuncia o carregamento. */
  decorative?: boolean;
  className?: string | undefined;
}

/** Indicador de carregamento em SVG. Fica parado com movimento reduzido. */
export function Spinner({
  size = 20,
  label = "Carregando",
  decorative = false,
  className,
}: SpinnerProps) {
  const svg = (
    <svg
      aria-hidden="true"
      className="animate-spin"
      fill="none"
      focusable="false"
      height={size}
      viewBox="0 0 24 24"
      width={size}
    >
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.3" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeLinecap="round" strokeWidth="3" />
    </svg>
  );
  if (decorative) return <span className={cx("inline-flex", className)}>{svg}</span>;
  return (
    <span role="status" className={cx("inline-flex", className)}>
      {svg}
      <span className="sr-only">{label}</span>
    </span>
  );
}
