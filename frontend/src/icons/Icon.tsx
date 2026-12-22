import { ICONS, type IconName } from "./registry";

/** Propriedades do {@link Icon}. */
export interface IconProps {
  name: IconName;
  /** Lado do ícone em px (PRD §12.4). */
  size?: 16 | 20 | 24;
  /** Nome acessível. Sem ele o ícone é decorativo e some do leitor de tela. */
  label?: string | undefined;
  className?: string | undefined;
}

/**
 * Único ponto de desenho de ícones: fixa tamanho e traço, herda a cor do texto
 * (`currentColor`) e cuida da acessibilidade.
 */
export function Icon({ name, size = 20, label, className }: IconProps) {
  const Glyph = ICONS[name];
  const accessibility = label
    ? { role: "img", "aria-label": label }
    : { "aria-hidden": true as const };

  return (
    <Glyph
      {...accessibility}
      className={`shrink-0 ${className ?? ""}`}
      focusable="false"
      size={size}
      strokeWidth={2}
    />
  );
}
