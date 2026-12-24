import { useCallback, useRef, useState, type ReactNode } from "react";
import { Router, type Navigator } from "react-router";

import type { NavItem, NavUser } from "../components/navigation";
import { Sidebar } from "../components/Sidebar";
import { Topbar } from "../components/Topbar";
import { useDialog } from "../hooks/useDialog";
import { useMediaQuery } from "../hooks/useMediaQuery";
import { ThemeToggle } from "./ThemeToggle";

/** A partir daqui a sidebar é fixa (PRD §12.5). */
export const DESKTOP_QUERY = "(min-width: 1024px)";
const MENU_ID = "menu-lateral";

/** Propriedades do {@link AppShell}. */
export interface AppShellProps {
  items: readonly NavItem[];
  footerItems: readonly NavItem[];
  user: NavUser;
  onSignOut: () => void;
  /** Barra de guias (`TabBar`). */
  tabBar?: ReactNode;
  /** Rota da guia ativa, que a sidebar marca. */
  location: string;
  /** Muda quando a pessoa vai a outro lugar: fecha a gaveta. */
  locationKey: string;
  /** Para onde vão os cliques da sidebar. */
  navigator: Navigator;
  /** Ctrl/Cmd+clique e clique do meio num item da sidebar. */
  onOpenInNewTab?: (to: string) => void;
  /** Os painéis das guias. */
  children: ReactNode;
}

/** Layout interno: sidebar, topbar e a área de conteúdo (PRD §12.6). */
export function AppShell({
  items,
  footerItems,
  user,
  onSignOut,
  tabBar,
  location,
  locationKey: key,
  navigator,
  onOpenInNewTab,
  children,
}: AppShellProps) {
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const [collapsed, setCollapsed] = useState(false);
  // A gaveta vale só para a localização em que foi aberta: navegar a fecha.
  const [openedAt, setOpenedAt] = useState<string | null>(null);
  // Esquece a abertura ao sair da localização: voltar no histórico não a reabre.
  if (openedAt !== null && openedAt !== key) setOpenedAt(null);
  const drawerOpen = !desktop && openedAt === key;
  const drawer = useRef<HTMLElement>(null);
  const close = useCallback(() => {
    setOpenedAt(null);
  }, []);
  useDialog(drawer, drawerOpen, close);

  const sidebar = {
    ref: drawer,
    id: MENU_ID,
    items,
    footerItems,
    user,
    onSignOut,
    ...(onOpenInNewTab && { onOpenInNewTab }),
  };

  return (
    <div className="flex min-h-dvh" data-scroll-lock={drawerOpen ? "" : undefined}>
      <a
        href="#conteudo"
        onClick={(event) => {
          // Sem mudar o endereço: ele é o da guia ativa.
          event.preventDefault();
          document.getElementById("conteudo")?.focus();
        }}
        className="sr-only z-50 rounded-sm bg-primary px-4 py-3 text-on-primary focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Pular para o conteúdo
      </a>
      {/* A sidebar tem um roteador próprio: a rota é a da guia ativa. */}
      <Router location={location} navigator={navigator}>
        {desktop ? (
          <Sidebar
            {...sidebar}
            collapsed={collapsed}
            onToggleCollapsed={() => {
              setCollapsed((value) => !value);
            }}
          />
        ) : (
          <>
            {drawerOpen && (
              <div
                aria-hidden="true"
                data-testid="drawer-backdrop"
                className="drawer-backdrop fixed inset-0 z-30 bg-scrim"
                onClick={close}
              />
            )}
            <Sidebar {...sidebar} drawer open={drawerOpen} onClose={close} onNavigate={close} />
          </>
        )}
      </Router>
      {/* Com a gaveta aberta, o resto da página não recebe foco nem clique. */}
      <div className="flex min-w-0 flex-1 flex-col" inert={drawerOpen}>
        <Topbar
          menuId={MENU_ID}
          menuOpen={drawerOpen}
          onMenuClick={() => {
            setOpenedAt(key);
          }}
          actions={<ThemeToggle />}
        >
          {tabBar}
        </Topbar>
        <main id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-5xl flex-1 p-4 md:p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
