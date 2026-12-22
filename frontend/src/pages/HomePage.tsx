import { EmptyState } from "../components/EmptyState";
import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

/** Início: saudação e código. Os cartões das seções chegam a partir da Sprint 4. */
export function HomePage() {
  const user = useCurrentUser();
  useDocumentTitle("Início");
  return (
    <>
      <h1 className="text-2xl font-semibold">Olá, {user.name}!</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
      <EmptyState
        illustration="welcome"
        title="Nenhuma seção ativa"
        description="A escolha das seções chega em uma próxima etapa."
      />
    </>
  );
}
