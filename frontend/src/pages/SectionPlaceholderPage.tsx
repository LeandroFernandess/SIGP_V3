import type { SectionKey } from "../app/sections";
import { EmptyState } from "../components/EmptyState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

/** Seção ainda sem tela própria: o estado vazio dela. */
export function SectionPlaceholderPage({
  sectionKey,
  label,
}: {
  sectionKey: SectionKey;
  label: string;
}) {
  useDocumentTitle(label);
  return (
    <EmptyState
      illustration={sectionKey}
      headingLevel={1}
      title={label}
      description="Esta seção chega em uma próxima etapa."
    />
  );
}
