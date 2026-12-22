import { useToast } from "../components/toastContext";
import { useSession } from "../features/auth/sessionContext";
import { ApiError } from "../lib/api";
import { AppShell } from "./AppShell";
import { HOME_ITEM, SETTINGS_ITEM } from "./sections";

/** `AppShell` com a sessão atual. As seções ativas entram na Sprint 4. */
export function PrivateLayout() {
  const { session, signOut } = useSession();
  const toast = useToast();
  if (session.status !== "authenticated") return null;

  return (
    <AppShell
      // Outra conta: as telas recomeçam do zero.
      key={session.user.code}
      items={[HOME_ITEM]}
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
