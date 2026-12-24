import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "../lib/api";

/** Cache do TanStack Query. Fica só em memória (PRD §15.5). */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // Erros 4xx não mudam ao repetir; só falhas de rede e 5xx. A falta de
        // configuração do servidor (503) também não.
        retry: (failureCount, error) => {
          const refused =
            error instanceof ApiError &&
            ((error.status >= 400 && error.status < 500) ||
              error.code === "finances_not_configured");
          return !refused && failureCount < 2;
        },
      },
    },
  });
}
