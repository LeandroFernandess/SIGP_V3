import type { ReactNode, Ref } from "react";

import { IconButton } from "./IconButton";

/** Propriedades da {@link Topbar}. */
export interface TopbarProps {
  /** Abre a gaveta; o botão só aparece abaixo de 1024 px. */
  onMenuClick: () => void;
  menuOpen: boolean;
  menuId: string;
  menuButtonRef?: Ref<HTMLButtonElement>;
  /** Barra de guias (Sprint 4B) ou título da tela. */
  children?: ReactNode;
  /** Ações à direita, como a troca de tema. */
  actions?: ReactNode;
}

/** Faixa do topo do layout interno. */
export function Topbar({
  onMenuClick,
  menuOpen,
  menuId,
  menuButtonRef,
  children,
  actions,
}: TopbarProps) {
  return (
    <header className="sticky top-0 z-20 flex min-h-15 items-center gap-2 border-b border-border bg-surface-soft px-3 py-2">
      <IconButton
        {...(menuButtonRef && { ref: menuButtonRef })}
        icon="menu"
        label="Abrir menu"
        aria-expanded={menuOpen}
        aria-controls={menuId}
        onClick={onMenuClick}
        className="lg:hidden"
      />
      <div className="min-w-0 flex-1">{children}</div>
      {actions && <div className="flex items-center gap-1">{actions}</div>}
    </header>
  );
}
