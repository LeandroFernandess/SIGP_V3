import { Link } from "react-router";

import { BUTTON_BASE, BUTTON_VARIANTS } from "../components/buttonStyles";
import { EmptyState } from "../components/EmptyState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { cx } from "../lib/cx";

/** `/boas-vindas/secoes`: provisória até a escolha de seções da Sprint 4 (RF03). */
export function OnboardingPage() {
  useDocumentTitle("Escolha suas seções");
  return (
    <EmptyState
      illustration="welcome"
      headingLevel={1}
      title="Escolha suas seções"
      description="A escolha das seções chega em uma próxima etapa. A sua conta já está pronta."
      action={
        <Link
          to="/"
          className={cx(BUTTON_BASE, BUTTON_VARIANTS.primary, "px-5 hover:bg-primary-hover")}
        >
          Ir para o Início
        </Link>
      }
    />
  );
}
