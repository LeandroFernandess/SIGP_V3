import { Navigate } from "react-router";

import { DISABLED_PARAM, SECTION_SETTINGS_PATH, type SectionKey } from "../../app/sections";
import { LoadError } from "../../components/LoadError";
import { Spinner } from "../../components/Spinner";
import { NotFoundContent } from "../../pages/NotFoundPage";
import { SectionPlaceholderPage } from "../../pages/SectionPlaceholderPage";
import { useSections } from "./catalog";

/** Tela de uma seção, só para quem a tem ativa (RF03.7, CA-03.4). */
export function SectionRoute({ sectionKey }: { sectionKey: SectionKey }) {
  const sections = useSections();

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
    return <Navigate to={`${SECTION_SETTINGS_PATH}?${DISABLED_PARAM}=${sectionKey}`} replace />;
  }
  return <SectionPlaceholderPage sectionKey={sectionKey} label={section.label} />;
}
