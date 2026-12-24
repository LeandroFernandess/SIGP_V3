import { Link } from "react-router";

import { SECTION_SETTINGS_PATH } from "../app/sections";
import { BUTTON_BASE, BUTTON_VARIANTS } from "../components/buttonStyles";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDashboard } from "../features/dashboard/api";
import { enabledKeys, sectionIcon, useSections } from "../features/sections/catalog";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";

/** Um cartão por seção ativa, com o resumo que a API calcula (RF06). */
function SectionCards() {
  // Só é montado com seção ativa: sem nenhuma, não há o que pedir.
  const dashboard = useDashboard();
  if (!dashboard.data) {
    return dashboard.isError ? (
      <LoadError
        message="Não foi possível carregar o resumo das seções."
        onRetry={() => {
          void dashboard.refetch();
        }}
      />
    ) : (
      <Spinner size={24} />
    );
  }
  if (dashboard.data.cards.length === 0) return null;
  return (
    <ul aria-label="Resumo das seções" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      {dashboard.data.cards.map((card) => (
        <li key={card.key}>
          <Card title={card.label} to={card.path} className="h-full">
            <p className="flex items-center gap-2">
              <Icon name={sectionIcon(card.icon)} size={24} />
              {card.summary}
            </p>
          </Card>
        </li>
      ))}
    </ul>
  );
}

/** Início (RF06): saudação, código e o cartão de cada seção ativa. */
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
        enabledKeys(sections.data).length === 0 ? (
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
        ) : (
          <SectionCards />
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
