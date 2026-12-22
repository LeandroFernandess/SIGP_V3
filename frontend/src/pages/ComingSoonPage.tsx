import { Link } from "react-router";

import { PublicLayout } from "./PublicLayout";

/** Rota pública do PRD §9.5 cuja tela chega numa sprint seguinte. */
export function ComingSoonPage({ title }: { title: string }) {
  return (
    <PublicLayout>
      <h1 className="text-3xl font-semibold">{title}</h1>
      <p className="text-fg-soft">Disponível em breve.</p>
      <Link to="/entrar" className="inline-flex min-h-11 items-center text-primary underline">
        Ir para Entrar
      </Link>
    </PublicLayout>
  );
}
