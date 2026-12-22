import type { ReactNode } from "react";

import { Illustration, type IllustrationName } from "../illustrations/Illustration";

/** Propriedades do {@link EmptyState}. */
export interface EmptyStateProps {
  illustration: IllustrationName;
  title: string;
  description?: string;
  /** Ação principal (um botão ou link). */
  action?: ReactNode;
  /** Nível do título; 1 quando o estado vazio é a tela inteira. */
  headingLevel?: 1 | 2 | 3;
}

/** Estado vazio: ilustração em SVG, título, uma linha de explicação e a ação. */
export function EmptyState({
  illustration,
  title,
  description,
  action,
  headingLevel = 2,
}: EmptyStateProps) {
  const Heading = `h${headingLevel}` as const;

  return (
    <div className="flex flex-col items-center gap-3 px-4 py-10 text-center">
      <Illustration name={illustration} />
      <Heading className="text-xl font-semibold">{title}</Heading>
      {description && <p className="max-w-prose text-fg-soft">{description}</p>}
      {action}
    </div>
  );
}
