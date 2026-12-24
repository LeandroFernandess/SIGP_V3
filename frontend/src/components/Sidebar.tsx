import type { Ref } from "react";
import { NavLink } from "react-router";

import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { Avatar } from "./Avatar";
import { IconButton } from "./IconButton";
import { Logo } from "./Logo";
import type { NavItem, NavUser } from "./navigation";

/** Propriedades da {@link Sidebar}. */
export interface SidebarProps {
  id?: string;
  ref?: Ref<HTMLElement>;
  /** Início e as seções ativas. */
  items: readonly NavItem[];
  /** Itens do rodapé, como Configurações. */
  footerItems: readonly NavItem[];
  user: NavUser;
  onSignOut: () => void;
  /** Gaveta (abaixo de 1024 px) em vez de coluna fixa. */
  drawer?: boolean;
  open?: boolean;
  onClose?: () => void;
  /** Só ícones; vale apenas para a coluna fixa. */
  collapsed?: boolean;
  onToggleCollapsed?: () => void;
  /** Chamada ao escolher um destino (fecha a gaveta). */
  onNavigate?: () => void;
  /**
   * Ctrl/Cmd+clique e clique do meio pedem uma guia interna nova (RF18.2). O
   * link continua com `href`: o menu do navegador e o Shift+clique funcionam.
   */
  onOpenInNewTab?: (to: string) => void;
}

const ITEM =
  "flex min-h-11 items-center gap-3 rounded-sm border-l-2 px-3 transition-colors " +
  "duration-(--duration-hover)";
const IDLE = "border-transparent hover:bg-surface";
const ACTIVE = "border-primary bg-surface font-semibold text-primary";

/** Navegação lateral: coluna fixa no desktop, gaveta nas telas menores (PRD §12.5). */
export function Sidebar({
  id,
  ref,
  items,
  footerItems,
  user,
  onSignOut,
  drawer = false,
  open = false,
  onClose,
  collapsed = false,
  onToggleCollapsed,
  onNavigate,
  onOpenInNewTab,
}: SidebarProps) {
  const compact = collapsed && !drawer;
  const label = (text: string) => <span className={cx(compact && "sr-only")}>{text}</span>;
  const link = (item: NavItem) => (
    <li key={item.to}>
      <NavLink
        to={item.to}
        end={item.to === "/"}
        title={compact ? item.label : undefined}
        onClick={(event) => {
          if (onOpenInNewTab && (event.ctrlKey || event.metaKey) && !event.shiftKey) {
            event.preventDefault();
            onOpenInNewTab(item.to);
          }
          onNavigate?.();
        }}
        onAuxClick={(event) => {
          if (!onOpenInNewTab || event.button !== 1) return;
          event.preventDefault();
          onOpenInNewTab(item.to);
          onNavigate?.();
        }}
        className={({ isActive }) =>
          cx(ITEM, isActive ? ACTIVE : IDLE, compact && "justify-center")
        }
      >
        <Icon name={item.icon} />
        {label(item.label)}
      </NavLink>
    </li>
  );

  return (
    <aside
      ref={ref}
      id={id}
      tabIndex={-1}
      data-open={drawer ? open : undefined}
      {...(drawer && { role: "dialog", "aria-modal": true })}
      aria-label="Menu lateral"
      className={cx(
        "flex h-dvh flex-col gap-2 border-r border-border bg-surface-soft p-3",
        drawer ? "drawer fixed inset-y-0 left-0 z-40 w-72 max-w-[85vw]" : "sticky top-0 shrink-0",
        !drawer && (compact ? "w-20" : "w-64"),
      )}
    >
      <div className={cx("flex items-center gap-2", compact ? "flex-col" : "justify-between pl-2")}>
        <Logo compact={compact} />
        {drawer && onClose && <IconButton icon="close" label="Fechar menu" onClick={onClose} />}
        {!drawer && onToggleCollapsed && (
          <IconButton
            icon={compact ? "panel-open" : "panel-close"}
            label={compact ? "Expandir menu" : "Recolher menu"}
            onClick={onToggleCollapsed}
          />
        )}
      </div>
      {/* Só a lista de seções rola; o rodapé fica sempre à vista. */}
      <nav aria-label="Principal" className="flex min-h-0 flex-1 flex-col gap-2">
        <ul className="flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto p-1">
          {items.map(link)}
        </ul>
        <ul className="flex shrink-0 flex-col gap-1 border-t border-border px-1 pt-2">
          {footerItems.map(link)}
        </ul>
      </nav>
      <div className="flex flex-col gap-2 border-t border-border pt-3">
        <div className={cx("flex items-center gap-3 px-1", compact && "justify-center")}>
          <Avatar name={user.name} src={user.avatarUrl} decorative={!compact} />
          <div className={cx("min-w-0", compact && "sr-only")}>
            <p className="truncate font-semibold">{user.name}</p>
            <p className="text-sm text-muted">{user.code}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onSignOut}
          title={compact ? "Sair" : undefined}
          className={cx(ITEM, IDLE, compact && "justify-center")}
        >
          <Icon name="logout" />
          {label("Sair")}
        </button>
      </div>
    </aside>
  );
}
