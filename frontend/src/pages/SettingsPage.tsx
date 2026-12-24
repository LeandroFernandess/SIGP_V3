import { Card } from "../components/Card";
import { Switch } from "../components/Switch";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { setTheme, useTheme } from "../lib/theme";

const PAGES = [
  { to: "/configuracoes/perfil", title: "Perfil", summary: "Nome e e-mail." },
  { to: "/configuracoes/secoes", title: "Seções", summary: "O que aparece no seu SIGP." },
  { to: "/configuracoes/seguranca", title: "Segurança", summary: "Senha e conta Google." },
] as const;

/** Configurações. A foto e a Privacidade (RF05) chegam em sprints próprias. */
export function SettingsPage() {
  const user = useCurrentUser();
  useDocumentTitle("Configurações");
  const theme = useTheme();

  return (
    <>
      <h1 className="text-2xl font-semibold">Configurações</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
      <div className="flex max-w-md flex-col gap-4">
        {PAGES.map((page) => (
          <Card key={page.to} title={page.title} to={page.to}>
            <p className="text-fg-soft">{page.summary}</p>
          </Card>
        ))}
        <Card title="Aparência">
          <Switch
            label="Tema escuro"
            checked={theme === "dark"}
            onChange={(dark) => {
              setTheme(dark ? "dark" : "light");
            }}
          />
        </Card>
      </div>
    </>
  );
}
