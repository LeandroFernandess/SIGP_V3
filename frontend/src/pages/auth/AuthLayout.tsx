import type { ReactNode } from "react";
import { Link } from "react-router";

import { Card } from "../../components/Card";
import { FieldError } from "../../components/Field";
import { useDocumentTitle } from "../../hooks/useDocumentTitle";
import { PublicLayout } from "../PublicLayout";

export const LINK_CLASS = "inline-flex min-h-11 items-center text-primary underline";

/** Moldura das telas de conta: título, cartão com o conteúdo e links de rodapé. */
export function AuthLayout({
  title,
  documentTitle = title,
  children,
  footer,
}: {
  title: string;
  documentTitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  useDocumentTitle(documentTitle);
  return (
    <PublicLayout>
      <div className="flex w-full max-w-sm flex-col gap-3 text-left">
        <h1 className="text-center text-3xl font-semibold">{title}</h1>
        <Card>
          <div className="flex flex-col gap-4">{children}</div>
        </Card>
        {footer && <div className="flex flex-col items-center">{footer}</div>}
      </div>
    </PublicLayout>
  );
}

/** Erro que vale para o formulário todo. A região existe antes, para ser anunciada. */
export function FormError({ message }: { message: string | undefined }) {
  return (
    <div role="alert">{message && <FieldError id="erro-do-formulario" message={message} />}</div>
  );
}

/** Link de rodapé. */
export function FooterLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className={LINK_CLASS}>
      {children}
    </Link>
  );
}
