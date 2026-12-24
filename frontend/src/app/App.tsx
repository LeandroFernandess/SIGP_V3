import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { ToastProvider } from "../components/Toast";
import { SessionProvider } from "../features/auth/SessionProvider";
import { AppRoot } from "./AppRoot";
import { createQueryClient } from "./queryClient";

/** Raiz do app: provedores, guias e rotas. */
export function App() {
  const [queryClient] = useState(createQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <SessionProvider>
        <ToastProvider>
          <AppRoot />
        </ToastProvider>
      </SessionProvider>
    </QueryClientProvider>
  );
}
