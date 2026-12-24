import { useState } from "react";

import { cx } from "../lib/cx";
import { initials } from "./initials";

/** Propriedades do {@link Avatar}. */
export interface AvatarProps {
  name: string;
  /** Endereço protegido da foto enviada pelo usuário (RF04.2). */
  src?: string | undefined;
  size?: "sm" | "md" | "lg";
  /** Quando o nome já aparece ao lado. */
  decorative?: boolean;
}

const SIZES = { sm: "size-8", md: "size-10", lg: "size-24" };

/**
 * Foto do usuário ou, sem foto (ou se ela não carregar), as iniciais desenhadas
 * em SVG.
 */
export function Avatar({ name, src, size = "md", decorative = false }: AvatarProps) {
  const className = cx("shrink-0 rounded-full", SIZES[size]);
  // Guarda o endereço que falhou: uma foto nova é tentada de novo.
  const [failed, setFailed] = useState<string>();
  if (src && src !== failed) {
    return (
      <img
        src={src}
        alt={decorative ? "" : name}
        onError={() => {
          setFailed(src);
        }}
        className={cx(className, "object-cover")}
      />
    );
  }

  return (
    <svg
      className={className}
      focusable="false"
      viewBox="0 0 40 40"
      {...(decorative ? { "aria-hidden": true } : { role: "img", "aria-label": name })}
    >
      <circle cx="20" cy="20" r="20" fill="var(--color-primary)" />
      <text
        x="20"
        y="20"
        dominantBaseline="central"
        textAnchor="middle"
        fill="var(--color-on-primary)"
        fontSize="15"
        fontWeight="700"
      >
        {initials(name)}
      </text>
    </svg>
  );
}
