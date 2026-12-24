import { Link } from "react-router";

import { useCurrentUser } from "../features/auth/useCurrentUser";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Icon } from "../icons/Icon";
import { LINK_CLASS } from "./auth/AuthLayout";

/** Cabeçalho das subpáginas de Configurações: volta, título e o código (RF05). */
export function SettingsHeader({ title }: { title: string }) {
  const user = useCurrentUser();
  useDocumentTitle(title);
  return (
    <>
      <Link to="/configuracoes" className={`${LINK_CLASS} gap-1`}>
        <Icon name="chevron-left" size={16} />
        Configurações
      </Link>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="mb-4 text-muted">Código {user.code}</p>
    </>
  );
}
