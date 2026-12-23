import { Card } from "../components/Card";
import { Switch } from "../components/Switch";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { setTheme, useTheme } from "../lib/theme";

/** Configurações. Por ora o tema e a Segurança; as outras subpáginas do RF05 vêm depois. */
export function SettingsPage() {
  const user = useCurrentUser();
  useDocumentTitle("Configurações");
  const theme = useTheme();

  return (
    <>
      <h1 className="text-2xl font-semibold">Configurações</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
      <Card title="Segurança" to="/configuracoes/seguranca" className="mb-4 max-w-md">
        <p className="text-fg-soft">Senha e conta Google.</p>
      </Card>
      <Card title="Aparência" className="max-w-md">
        <Switch
          label="Tema escuro"
          checked={theme === "dark"}
          onChange={(dark) => {
            setTheme(dark ? "dark" : "light");
          }}
        />
      </Card>
    </>
  );
}
