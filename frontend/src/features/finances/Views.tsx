import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

import { cx } from "../../lib/cx";

/** Uma das visões da tela. */
export interface View {
  id: string;
  label: string;
  content: ReactNode;
}

/**
 * As guias de dentro da tela (WAI-ARIA tabs): setas, Home e End trocam de guia.
 * O conteúdo é montado na primeira visita e fica montado, para guardar filtros e
 * páginas.
 */
export function Views({ label, views }: { label: string; views: readonly View[] }) {
  const prefix = useId();
  const [active, setActive] = useState(views[0]?.id);
  const [visited, setVisited] = useState<ReadonlySet<string>>(() => new Set([views[0]?.id ?? ""]));
  const buttons = useRef(new Map<string, HTMLButtonElement>());

  const select = (id: string) => {
    setActive(id);
    setVisited((current) => new Set(current).add(id));
  };
  const move = (event: KeyboardEvent, index: number) => {
    const targets: Partial<Record<string, number>> = {
      ArrowRight: (index + 1) % views.length,
      ArrowLeft: (index - 1 + views.length) % views.length,
      Home: 0,
      End: views.length - 1,
    };
    const next = views[targets[event.key] ?? -1];
    if (!next) return;
    event.preventDefault();
    buttons.current.get(next.id)?.focus();
    select(next.id);
  };

  return (
    <>
      <div
        role="tablist"
        aria-label={label}
        className="mb-4 flex flex-wrap gap-1 border-b border-border"
      >
        {views.map((view, index) => (
          <button
            key={view.id}
            ref={(node) => {
              if (node) buttons.current.set(view.id, node);
              else buttons.current.delete(view.id);
            }}
            type="button"
            role="tab"
            id={`${prefix}-${view.id}-guia`}
            aria-selected={view.id === active}
            aria-controls={`${prefix}-${view.id}`}
            tabIndex={view.id === active ? 0 : -1}
            onClick={() => {
              select(view.id);
            }}
            onKeyDown={(event) => {
              move(event, index);
            }}
            className={cx(
              "min-h-11 min-w-11 rounded-t-sm border-b-2 px-3",
              view.id === active
                ? "border-primary font-semibold text-primary"
                : "border-transparent hover:bg-surface-soft",
            )}
          >
            {view.label}
          </button>
        ))}
      </div>
      {views.map((view) => (
        <div
          key={view.id}
          role="tabpanel"
          id={`${prefix}-${view.id}`}
          aria-labelledby={`${prefix}-${view.id}-guia`}
          hidden={view.id !== active}
        >
          {visited.has(view.id) && view.content}
        </div>
      ))}
    </>
  );
}
