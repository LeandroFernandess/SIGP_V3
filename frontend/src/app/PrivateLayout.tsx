import { DEMO_NAV, SETTINGS_ITEM } from "../features/demo/data";
import { useSession } from "../features/auth/sessionContext";
import { AppShell } from "./AppShell";

/** `AppShell` com a sessão atual (seções fictícias até a Sprint 4). */
export function PrivateLayout() {
  const { session, signOut } = useSession();
  if (session.status !== "authenticated") return null;

  return (
    <AppShell
      items={DEMO_NAV}
      footerItems={[SETTINGS_ITEM]}
      user={session.user}
      onSignOut={signOut}
    />
  );
}
