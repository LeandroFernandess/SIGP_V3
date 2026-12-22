import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";

import { LoginPage } from "../pages/LoginPage";
import { createQueryClient } from "./queryClient";
import { UnauthorizedRedirect } from "./UnauthorizedRedirect";

/** Rotas da SPA (PRD §9.5). Sem sessão ainda, tudo leva a `/entrar`. */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/entrar" element={<LoginPage />} />
      <Route path="*" element={<Navigate to="/entrar" replace />} />
    </Routes>
  );
}

/** Raiz do app: provedores e roteador. */
export function App() {
  const [queryClient] = useState(createQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <UnauthorizedRedirect />
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
