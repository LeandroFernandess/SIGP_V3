import { useId, type ReactNode } from "react";
import { Link } from "react-router";

import { cx } from "../lib/cx";

/** Propriedades do {@link Card}. */
export interface CardProps {
  title?: string;
  /** Torna o cartão inteiro um link. */
  to?: string;
  className?: string | undefined;
  children: ReactNode;
}

const CARD = "block rounded-md border border-border bg-surface p-4 shadow-sm";

/** Cartão: borda e sombra o separam do fundo. */
export function Card({ title, to, className, children }: CardProps) {
  const titleId = useId();
  const content = (
    <>
      {title && (
        <h2 id={titleId} className="mb-2 text-lg font-semibold">
          {title}
        </h2>
      )}
      {children}
    </>
  );

  if (to !== undefined) {
    return (
      <Link
        to={to}
        className={cx(
          CARD,
          "transition-colors duration-(--duration-hover) hover:border-border-strong focus-visible:border-border-strong",
          className,
        )}
      >
        {content}
      </Link>
    );
  }
  return (
    <section aria-labelledby={title ? titleId : undefined} className={cx(CARD, className)}>
      {content}
    </section>
  );
}
