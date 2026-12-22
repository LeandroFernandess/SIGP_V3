import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { EmptyState } from "../components/EmptyState";
import type { Section } from "../app/sections";

/** Seção ainda sem tela própria: o estado vazio dela. */
export function SectionPlaceholderPage({ section }: { section: Section }) {
  useDocumentTitle(section.label);
  return (
    <EmptyState
      illustration={section.key}
      headingLevel={1}
      title={section.label}
      description="Esta seção chega em uma próxima etapa."
    />
  );
}
