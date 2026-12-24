import { useEffect, useId, useRef, type ReactNode } from "react";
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
  focusTitle = false,
}: {
  title: string;
  documentTitle?: string;
  /** Para a tela que substitui um formulário: o foco, e o leitor de tela, vão ao título. */
  focusTitle?: boolean;
  children: ReactNode;
  footer?: ReactNode;
}) {
  useDocumentTitle(documentTitle);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (focusTitle) heading.current?.focus();
  }, [focusTitle]);
  return (
    <PublicLayout>
      <div className="flex w-full max-w-sm flex-col gap-3 text-left">
        <h1 ref={heading} tabIndex={-1} className="text-center text-3xl font-semibold">
          {title}
        </h1>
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
  // Cada guia mantém a própria cópia da tela montada: o id não pode ser fixo.
  const id = useId();
  return (
    <div role="alert" className="empty:-mb-4">
      {message && <FieldError id={id} message={message} />}
    </div>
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
