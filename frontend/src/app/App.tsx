import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { BrowserRouter } from "react-router";

import { ToastProvider } from "../components/Toast";
import { SessionProvider } from "../features/auth/SessionProvider";
import { AppRoutes } from "./AppRoutes";
import { createQueryClient } from "./queryClient";
import { UnauthorizedRedirect } from "./UnauthorizedRedirect";

/** Raiz do app: provedores e roteador. */
export function App() {
  const [queryClient] = useState(createQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <SessionProvider>
        <ToastProvider>
          <BrowserRouter>
            <UnauthorizedRedirect />
            <AppRoutes />
          </BrowserRouter>
        </ToastProvider>
      </SessionProvider>
    </QueryClientProvider>
  );
}
