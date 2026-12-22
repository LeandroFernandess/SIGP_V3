import { Card } from "../components/Card";
import type { NavUser } from "../components/navigation";
import { Switch } from "../components/Switch";
import { setTheme, useTheme } from "../lib/theme";

/** Configurações. Por ora só o tema; as subpáginas do RF05 vêm depois. */
export function SettingsPage({ user }: { user: NavUser }) {
  const theme = useTheme();

  return (
    <>
      <h1 className="text-2xl font-semibold">Configurações</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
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
