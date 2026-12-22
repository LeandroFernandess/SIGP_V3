import { SECTION_ICONS } from "../app/sectionIcons";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import type { DemoSection } from "../features/demo/data";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Icon } from "../icons/Icon";

/** Início: saudação e um cartão por seção ativa (RF06, com dados fictícios). */
export function HomePage({ sections }: { sections: readonly DemoSection[] }) {
  const user = useCurrentUser();
  useDocumentTitle("Início");
  return (
    <>
      <h1 className="text-2xl font-semibold">Olá, {user.name}!</h1>
      <p className="mb-4 text-muted">Código {user.code} · dados fictícios</p>
      {sections.length === 0 ? (
        <EmptyState
          illustration="welcome"
          title="Nenhuma seção ativa"
          description="Ative as seções que quiser usar para vê-las aqui."
        />
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {sections.map((section) => (
            <li key={section.key}>
              <Card to={section.path} className="h-full">
                <span className="flex items-center gap-3">
                  <Icon name={SECTION_ICONS[section.key]} size={24} className="text-primary" />
                  <span>
                    <span className="block font-display text-lg font-semibold">
                      {section.label}
                    </span>
                    <span className="text-fg-soft">{section.summary}</span>
                  </span>
                </span>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
