import { useId, type ReactNode } from "react";
import { Link } from "react-router";

import { cx } from "../lib/cx";

/** Propriedades do {@link Card}. */
export interface CardProps {
  title?: string;
  /** Nível do título; 3 para cartões dentro de um grupo que já tem um `h2`. */
  headingLevel?: 2 | 3;
  /** Torna o cartão inteiro um link. */
  to?: string;
  className?: string | undefined;
  children: ReactNode;
}

const CARD = "block rounded-md border border-border bg-surface p-4 shadow-sm";

/** Cartão: borda e sombra o separam do fundo. */
export function Card({ title, headingLevel = 2, to, className, children }: CardProps) {
  const titleId = useId();
  const Heading = headingLevel === 3 ? "h3" : "h2";
  const content = (
    <>
      {title && (
        <Heading id={titleId} className="mb-2 text-lg font-semibold wrap-anywhere">
          {title}
        </Heading>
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
