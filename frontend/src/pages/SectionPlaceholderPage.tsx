import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { EmptyState } from "../components/EmptyState";
import type { DemoSection } from "../features/demo/data";

/** Seção ainda sem tela própria: o estado vazio dela. */
export function SectionPlaceholderPage({ section }: { section: DemoSection }) {
  useDocumentTitle(section.label);
  return (
    <EmptyState
      illustration={section.illustration}
      headingLevel={1}
      title={section.label}
      description="Esta seção chega em uma próxima etapa."
    />
  );
}
