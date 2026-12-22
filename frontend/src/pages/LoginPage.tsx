import { useNavigate, useSearchParams } from "react-router";

import { Button } from "../components/Button";
import { safeNextPath } from "../features/auth/redirects";
import { useSession } from "../features/auth/sessionContext";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { PublicLayout } from "./PublicLayout";

/** Tela `/entrar`. O formulário de login chega na Sprint 2. */
export function LoginPage() {
  useDocumentTitle("Entrar");
  const { startDemo } = useSession();
  const navigate = useNavigate();
  const [params] = useSearchParams();

  return (
    <PublicLayout>
      <h1 className="text-3xl font-semibold">Entrar</h1>
      <p>SIGP — Sistema Inteligente de Gestão Pessoal</p>
      <p className="text-fg-soft">O acesso com usuário e senha estará disponível em breve.</p>
      {/* A condição em `DEV` tira o botão do bundle de produção. */}
      {import.meta.env.DEV && startDemo && (
        <Button
          variant="secondary"
          onClick={() => {
            startDemo();
            void navigate(safeNextPath(params.get("next")));
          }}
        >
          Explorar o layout com dados fictícios
        </Button>
      )}
    </PublicLayout>
  );
}
