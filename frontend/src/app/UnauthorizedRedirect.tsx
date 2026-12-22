import { useEffect } from "react";
import { useLocation, useNavigate } from "react-router";

import { setUnauthorizedHandler } from "../lib/api";

/** Leva ao login quando a sessão acaba e guarda a rota para voltar (RF01.9). */
export function UnauthorizedRedirect() {
  const navigate = useNavigate();
  const { pathname, search } = useLocation();

  useEffect(
    () =>
      setUnauthorizedHandler(() => {
        if (pathname !== "/entrar") {
          void navigate("/entrar", { replace: true, state: { from: `${pathname}${search}` } });
        }
      }),
    [navigate, pathname, search],
  );

  return null;
}
