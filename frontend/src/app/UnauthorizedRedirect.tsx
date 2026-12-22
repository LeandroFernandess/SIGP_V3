import { useEffect } from "react";
import { useLocation, useNavigate } from "react-router";

import { loginPath } from "../features/auth/redirects";
import { useSession } from "../features/auth/sessionContext";
import { setUnauthorizedHandler } from "../lib/api";

/** Leva ao login quando a sessão acaba e guarda a rota para voltar (RF01.9). */
export function UnauthorizedRedirect() {
  const navigate = useNavigate();
  const { expire } = useSession();
  const { pathname, search } = useLocation();

  useEffect(
    () =>
      setUnauthorizedHandler(() => {
        expire();
        if (pathname !== "/entrar") {
          void navigate(loginPath(`${pathname}${search}`), { replace: true });
        }
      }),
    [expire, navigate, pathname, search],
  );

  return null;
}
