import type { NavItem } from "../components/navigation";
import { useToast } from "../components/toastContext";
import { useSession } from "../features/auth/sessionContext";
import { availableSections, sectionIcon, useSections } from "../features/sections/catalog";
import { ApiError } from "../lib/api";
import { AppShell } from "./AppShell";
import { HOME_ITEM, SETTINGS_ITEM } from "./sections";

/** `AppShell` com a sessão atual e, na sidebar, as seções ativas (RF03.6). */
export function PrivateLayout() {
  const { session, signOut } = useSession();
  const toast = useToast();
  const sections = useSections();
  if (session.status !== "authenticated") return null;

  // Enquanto o catálogo não chega, só o que é fixo: nada pisca e some depois.
  const active: NavItem[] = availableSections(sections.data)
    .filter((section) => section.enabled)
    .map((section) => ({
      to: section.path,
      label: section.label,
      icon: sectionIcon(section.icon),
    }));

  return (
    <AppShell
      // Outra conta: as telas recomeçam do zero.
      key={session.user.code}
      items={[HOME_ITEM, ...active]}
      footerItems={[SETTINGS_ITEM]}
      user={session.user}
      onSignOut={() => {
        signOut().catch((error: unknown) => {
          const message = error instanceof ApiError ? error.message : "Não foi possível sair.";
          toast({ tone: "error", message });
        });
      }}
    />
  );
}
