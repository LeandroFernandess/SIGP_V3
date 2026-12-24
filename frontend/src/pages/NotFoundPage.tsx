import { Link } from "react-router";

import { EmptyState } from "../components/EmptyState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { PublicLayout } from "./PublicLayout";

/** O aviso de 404, para dentro de qualquer moldura. */
export function NotFoundContent() {
  useDocumentTitle("Página não encontrada");
  return (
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
  );
}

/** Erro 404. */
export function NotFoundPage() {
  return (
    <PublicLayout>
      <NotFoundContent />
    </PublicLayout>
  );
}
