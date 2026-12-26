import { useState, type ReactNode } from "react";
import { Navigate } from "react-router";

import { DISABLED_PARAM, SECTION_SETTINGS_PATH, type SectionKey } from "../../app/sections";
import { LoadError } from "../../components/LoadError";
import { Spinner } from "../../components/Spinner";
import { BookmarksPage } from "../../pages/BookmarksPage";
import { DocumentsPage } from "../../pages/DocumentsPage";
import { FinancesPage } from "../../pages/FinancesPage";
import { HealthPage } from "../../pages/HealthPage";
import { IncomePage } from "../../pages/IncomePage";
import { NotFoundContent } from "../../pages/NotFoundPage";
import { RemindersPage } from "../../pages/RemindersPage";
import { SectionPlaceholderPage } from "../../pages/SectionPlaceholderPage";
import { ShoppingPage } from "../../pages/ShoppingPage";
import { TodosPage } from "../../pages/TodosPage";
import { WishlistPage } from "../../pages/WishlistPage";
import { useTabActive } from "../../tabs/context";
import { useSections } from "./catalog";

/** As telas já feitas; as outras seções mostram o provisório. */
const PAGES: Partial<Record<SectionKey, (props: { label: string }) => ReactNode>> = {
  bookmarks: BookmarksPage,
  documents: DocumentsPage,
  finances: FinancesPage,
  health: HealthPage,
  income: IncomePage,
  reminders: RemindersPage,
  shopping: ShoppingPage,
  todos: TodosPage,
  wishlist: WishlistPage,
};

/** Tela de uma seção, só para quem a tem ativa (RF03.7, CA-03.4). */
export function SectionRoute({ sectionKey }: { sectionKey: SectionKey }) {
  const sections = useSections();
  const active = useTabActive();
  const [wasEnabled, setWasEnabled] = useState(false);
  const enabled = sections.data?.sections.some((item) => item.key === sectionKey && item.enabled);
  if (enabled && !wasEnabled) setWasEnabled(true);

  // Com o catálogo em memória, uma atualização que falhe não troca a tela por um erro.
  if (!sections.data) {
    return sections.isError ? (
      <LoadError
        message="Não foi possível carregar as suas seções."
        onRetry={() => {
          void sections.refetch();
        }}
      />
    ) : (
      <Spinner size={24} />
    );
  }
  const section = sections.data.sections.find((item) => item.key === sectionKey);
  if (!section?.available) return <NotFoundContent />;
  if (!section.enabled) {
    // Desativada com a tela aberta (ou numa guia oculta): quem fecha a guia e avisa
    // é o gerenciador de guias (RF18.12). Quem chega agora vê a explicação.
    if (wasEnabled || !active) return null;
    return <Navigate to={`${SECTION_SETTINGS_PATH}?${DISABLED_PARAM}=${sectionKey}`} replace />;
  }
  const Page = PAGES[sectionKey];
  return Page ? (
    <Page label={section.label} />
  ) : (
    <SectionPlaceholderPage sectionKey={sectionKey} label={section.label} />
  );
}
