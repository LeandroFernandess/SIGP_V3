import type { ReactNode } from "react";

/** Um número ou data com o seu rótulo. */
export interface Figure {
  label: string;
  value: ReactNode;
}

/** Pares de rótulo e valor, em grade. */
export function Figures({ items }: { items: readonly Figure[] }) {
  return (
    <dl className="grid grid-cols-2 gap-3 lg:grid-cols-3">
      {items.map((item) => (
        <div key={item.label} className="min-w-0">
          <dt className="text-sm text-muted">{item.label}</dt>
          <dd className="font-semibold break-words">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
