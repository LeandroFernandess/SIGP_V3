import { useCallback, useEffect, useLayoutEffect, useRef, type KeyboardEvent } from "react";

import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";
import { IconButton } from "./IconButton";

/** Uma guia interna (RF18). */
export interface TabItem {
  id: string;
  label: string;
  icon: IconName;
  /** A última guia não fecha (RF18.6). */
  closable?: boolean;
  /** `id` do painel controlado pela guia. */
  panelId?: string;
  /** `id` do botão, para o painel se rotular por ele. */
  buttonId?: string;
}

/** Propriedades da {@link TabBar}. */
export interface TabBarProps {
  tabs: readonly TabItem[];
  activeId: string;
  onSelect: (id: string) => void;
  onClose: (id: string) => void;
  onNew: () => void;
}

/**
 * Barra de guias (WAI-ARIA tabs): setas, Home e End trocam de guia e Delete
 * fecha. Abaixo de 768 px vira uma lista suspensa (RF18.11).
 *
 * Só desenha e avisa: o estado é de `tabs/`. O foco acompanha a guia ativada:
 * quando a ativa muda (por atalho, por exemplo) ou a focada some, ele não fica
 * na guia antiga, no painel que se escondeu nem no `body`.
 */
export function TabBar({ tabs, activeId, onSelect, onClose, onNew }: TabBarProps) {
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const select = useRef<HTMLSelectElement>(null);
  const shown = useRef(tabs);
  const active = tabs.find((tab) => tab.id === activeId);
  const focused = useRef(activeId);

  const focusTab = useCallback((id: string) => {
    const button = buttons.current.get(id);
    button?.focus({ preventScroll: true });
    // No celular a barra está oculta: o foco vai para a lista suspensa.
    if (document.activeElement !== button) select.current?.focus({ preventScroll: true });
  }, []);

  // Antes da pintura: o foco não pode ficar no que acabou de se esconder.
  useLayoutEffect(() => {
    if (focused.current === activeId) return;
    focused.current = activeId;
    const element = document.activeElement;
    if (element === document.body || element?.closest('[hidden], [role="tablist"]')) {
      focusTab(activeId);
    }
  }, [activeId, focusTab]);

  useEffect(() => {
    const closed = shown.current.some((old) => !tabs.some((tab) => tab.id === old.id));
    shown.current = tabs;
    // Só quando o foco se perdeu com o que foi fechado.
    if (closed && document.activeElement === document.body) focusTab(activeId);
  }, [tabs, activeId, focusTab]);

  // Com a barra rolando na horizontal, a guia ativa fica à vista.
  useEffect(() => {
    const button = buttons.current.get(activeId) as Partial<HTMLButtonElement> | undefined;
    button?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }, [activeId]);

  const move = (event: KeyboardEvent, index: number) => {
    const current = tabs[index];
    if (event.key === "Delete" && current && current.closable !== false) {
      event.preventDefault();
      onClose(current.id);
      return;
    }
    const targets: Partial<Record<string, number>> = {
      ArrowRight: (index + 1) % tabs.length,
      ArrowLeft: (index - 1 + tabs.length) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    };
    const next = tabs[targets[event.key] ?? -1];
    if (!next) return;
    event.preventDefault();
    buttons.current.get(next.id)?.focus();
    onSelect(next.id);
  };

  return (
    <div className="flex min-w-0 items-center gap-1">
      <div
        role="tablist"
        aria-label="Guias abertas"
        className="hidden min-w-0 gap-1 overflow-x-auto p-1 md:flex"
      >
        {tabs.map((tab, index) => (
          <button
            key={tab.id}
            ref={(node) => {
              if (node) buttons.current.set(tab.id, node);
              else buttons.current.delete(tab.id);
            }}
            type="button"
            role="tab"
            id={tab.buttonId}
            aria-selected={tab.id === activeId}
            aria-controls={tab.panelId}
            aria-keyshortcuts={
              [index < 8 && `Alt+${index + 1}`, tab.closable !== false && "Delete Alt+W"]
                .filter(Boolean)
                .join(" ") || undefined
            }
            tabIndex={tab.id === activeId ? 0 : -1}
            onClick={() => {
              onSelect(tab.id);
            }}
            onKeyDown={(event) => {
              move(event, index);
            }}
            className={cx(
              "flex min-h-11 shrink-0 items-center gap-2 rounded-sm border-b-2 pl-3",
              tab.closable === false && "pr-3",
              tab.id === activeId
                ? "border-primary bg-surface font-semibold text-primary"
                : "border-transparent hover:bg-surface",
            )}
          >
            <Icon name={tab.icon} size={16} />
            {tab.label}
            {tab.closable !== false && (
              // Atalho para o mouse e o toque; pelo teclado, use Delete.
              <span
                aria-hidden="true"
                data-testid={`close-${tab.id}`}
                title="Fechar guia"
                onClick={(event) => {
                  event.stopPropagation();
                  onClose(tab.id);
                }}
                className="flex size-11 items-center justify-center rounded-sm text-muted hover:text-fg"
              >
                <Icon name="close" size={16} />
              </span>
            )}
          </button>
        ))}
      </div>
      <select
        ref={select}
        aria-label="Guia atual"
        value={activeId}
        onChange={(event) => {
          onSelect(event.target.value);
        }}
        className="min-h-11 min-w-0 flex-1 rounded-sm border border-border-strong bg-bg px-2 text-base md:hidden"
      >
        {tabs.map((tab) => (
          <option key={tab.id} value={tab.id}>
            {tab.label}
          </option>
        ))}
      </select>
      {active && active.closable !== false && (
        <IconButton
          icon="close"
          label={`Fechar guia ${active.label}`}
          className="md:hidden"
          onClick={() => {
            onClose(active.id);
          }}
        />
      )}
      <IconButton icon="plus" label="Nova guia" aria-keyshortcuts="Alt+T" onClick={onNew} />
    </div>
  );
}
