import type { NavItem } from "../components/navigation";
import { ConfirmModal } from "../components/ConfirmModal";
import { TabBar, type TabItem } from "../components/TabBar";
import { useToast } from "../components/toastContext";
import { useSession } from "../features/auth/sessionContext";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { availableSections, sectionIcon, useSections } from "../features/sections/catalog";
import { ApiError } from "../lib/api";
import { tabButtonId, tabPanelId, useTabs } from "../tabs/context";
import { describePath } from "../tabs/paths";
import { TabPanel } from "../tabs/TabPanel";
import { TabsProvider } from "../tabs/TabsProvider";
import { AppShell } from "./AppShell";
import { HOME_ITEM, SETTINGS_ITEM } from "./sections";

/** O layout interno com a barra de guias e um painel por guia. */
function Tabbed() {
  const { signOut } = useSession();
  const user = useCurrentUser();
  const toast = useToast();
  const sections = useSections();
  const guides = useTabs();

  // Enquanto o catálogo não chega, só o que é fixo: nada pisca e some depois.
  const active: NavItem[] = availableSections(sections.data)
    .filter((section) => section.enabled)
    .map((section) => ({
      to: section.path,
      label: section.label,
      icon: sectionIcon(section.icon),
    }));

  const items: TabItem[] = guides.tabs.map((tab) => ({
    id: tab.id,
    ...describePath(tab.path, sections.data?.sections),
    closable: guides.canClose(tab.id),
    buttonId: tabButtonId(tab.id),
    panelId: tabPanelId(tab.id),
  }));
  const path = guides.tabs.find((tab) => tab.id === guides.activeId)?.path ?? HOME_ITEM.to;
  const closingLabel = items.find((item) => item.id === guides.closing?.id)?.label;

  return (
    <AppShell
      items={[HOME_ITEM, ...active]}
      footerItems={[SETTINGS_ITEM]}
      user={user}
      location={path}
      locationKey={`${guides.activeId}:${path}`}
      navigator={guides.navigator}
      onOpenInNewTab={(to) => {
        guides.open(to, "new");
      }}
      onSignOut={() => {
        signOut().catch((error: unknown) => {
          const message = error instanceof ApiError ? error.message : "Não foi possível sair.";
          toast({ tone: "error", message });
        });
      }}
      tabBar={
        <TabBar
          tabs={items}
          activeId={guides.activeId}
          onSelect={guides.select}
          onClose={guides.requestClose}
          onNew={() => {
            guides.open(HOME_ITEM.to, "blank");
          }}
        />
      }
    >
      {guides.tabs.map((tab) => (
        <TabPanel
          key={tab.id}
          id={tab.id}
          active={tab.id === guides.activeId}
          router={guides.routerFor(tab)}
          setDirty={guides.setDirty}
        />
      ))}
      <ConfirmModal
        open={guides.closing !== undefined}
        title="Fechar a guia?"
        description={`Há alterações não salvas na guia ${closingLabel ?? ""}. Se fechar, elas serão perdidas.`}
        confirmLabel="Fechar mesmo assim"
        onConfirm={guides.confirmClose}
        onCancel={guides.cancelClose}
      />
    </AppShell>
  );
}

/** As telas do app para quem tem sessão e já escolheu as seções (RF18). */
export function Workspace() {
  const user = useCurrentUser();

  return (
    <TabsProvider owner={user.code}>
      <Tabbed />
    </TabsProvider>
  );
}
