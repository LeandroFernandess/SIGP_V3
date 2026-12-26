import { Card } from "../components/Card";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const PAGES = [
  { to: "/configuracoes/perfil", title: "Perfil", summary: "Nome e e-mail." },
  { to: "/configuracoes/foto-e-tema", title: "Foto e tema", summary: "A sua foto e as cores." },
  { to: "/configuracoes/secoes", title: "Seções", summary: "O que aparece no seu SIGP." },
  { to: "/configuracoes/seguranca", title: "Segurança", summary: "Senha e conta Google." },
  { to: "/configuracoes/privacidade", title: "Privacidade", summary: "Uso de IA nos seus dados." },
] as const;

/** Configurações (RF05). */
export function SettingsPage() {
  const user = useCurrentUser();
  useDocumentTitle("Configurações");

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
      </div>
    </>
  );
}
