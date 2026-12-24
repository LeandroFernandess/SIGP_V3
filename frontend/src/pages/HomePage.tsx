import { Link } from "react-router";

import { SECTION_SETTINGS_PATH } from "../app/sections";
import { BUTTON_BASE, BUTTON_VARIANTS } from "../components/buttonStyles";
import { EmptyState } from "../components/EmptyState";
import { LoadError } from "../components/LoadError";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { enabledKeys, useSections } from "../features/sections/catalog";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { cx } from "../lib/cx";

/** Início (RF06): saudação e código. Os cartões de cada seção chegam com as seções. */
export function HomePage() {
  const user = useCurrentUser();
  const sections = useSections();
  useDocumentTitle("Início");
  return (
    <>
      <h1 className="text-2xl font-semibold">Olá, {user.name}!</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
      {/* Sem saber o que está ativo, não se afirma que não há nada (CA-06.2). */}
      {sections.data ? (
        enabledKeys(sections.data).length === 0 && (
          <EmptyState
            illustration="welcome"
            title="Nenhuma seção ativa"
            description="Ative as seções que você quer usar no seu SIGP."
            action={
              <Link
                to={SECTION_SETTINGS_PATH}
                className={cx(BUTTON_BASE, BUTTON_VARIANTS.primary, "px-5 hover:bg-primary-hover")}
              >
                Ativar seções
              </Link>
            }
          />
        )
      ) : sections.isError ? (
        <LoadError
          message="Não foi possível carregar as suas seções."
          onRetry={() => {
            void sections.refetch();
          }}
        />
      ) : null}
    </>
  );
}
