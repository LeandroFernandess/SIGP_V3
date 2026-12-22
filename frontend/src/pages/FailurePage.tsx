import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Button } from "../components/Button";
import { EmptyState } from "../components/EmptyState";

/** Falha geral. Não mostra detalhes técnicos (RNF10). */
export function FailurePage() {
  useDocumentTitle("Algo deu errado");
  return (
    <div role="alert">
      <EmptyState
        illustration="failure"
        headingLevel={1}
        title="Algo deu errado"
        description="Não foi possível mostrar esta tela. Tente recarregar."
        action={
          <Button
            onClick={() => {
              window.location.reload();
            }}
          >
            Recarregar
          </Button>
        }
      />
    </div>
  );
}
