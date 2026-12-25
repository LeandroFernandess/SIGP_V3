import type { ReactNode } from "react";

import { Icon } from "../../icons/Icon";
import { cx } from "../../lib/cx";
import { LINK_CLASS } from "../../pages/auth/AuthLayout";

/** Propriedades do {@link ExternalLink}. */
export interface ExternalLinkProps {
  /** Endereço `http` ou `https`, já validado pela API. */
  href: string;
  className?: string | undefined;
  children: ReactNode;
}

/**
 * Link para fora do SIGP, sempre em nova aba (RF12): `noopener` não entrega a
 * janela ao destino e `noreferrer` não conta de onde a pessoa veio. É um `<a>` de
 * verdade, para valerem o clique do meio e o menu do navegador.
 */
export function ExternalLink({ href, className, children }: ExternalLinkProps) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={cx(LINK_CLASS, "gap-1.5", className)}
    >
      {children}
      <Icon name="external-link" size={16} className="shrink-0" />
      <span className="sr-only"> (abre em nova aba)</span>
    </a>
  );
}
