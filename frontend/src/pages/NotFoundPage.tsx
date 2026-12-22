import { Link } from "react-router";

import { EmptyState } from "../components/EmptyState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { PublicLayout } from "./PublicLayout";

/** Erro 404. */
export function NotFoundPage() {
  useDocumentTitle("Página não encontrada");
  return (
    <PublicLayout>
      <EmptyState
        illustration="not-found"
        headingLevel={1}
        title="Página não encontrada"
        description="O endereço pode ter mudado ou nunca ter existido."
        action={
          <Link to="/" className="inline-flex min-h-11 items-center text-primary underline">
            Voltar ao Início
          </Link>
        }
      />
    </PublicLayout>
  );
}
