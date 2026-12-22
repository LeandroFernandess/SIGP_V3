import { Route, Routes, useLocation } from "react-router";

import { DEMO_SECTIONS, DEMO_USER } from "../features/demo/data";
import { RequireSession } from "../features/auth/RequireSession";
import { ComingSoonPage } from "../pages/ComingSoonPage";
import { HomePage } from "../pages/HomePage";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { SectionPlaceholderPage } from "../pages/SectionPlaceholderPage";
import { SettingsPage } from "../pages/SettingsPage";
import { TodosDemoPage } from "../pages/TodosDemoPage";
import { ErrorBoundary } from "./ErrorBoundary";
import { PrivateLayout } from "./PrivateLayout";

// Telas públicas do PRD §9.5 que chegam nas Sprints 2 e 3.
const PUBLIC_PAGES = [
  ["/cadastro", "Criar conta"],
  ["/recuperar-senha", "Recuperar senha"],
  ["/redefinir-senha/:uid/:token", "Redefinir senha"],
  ["/retorno-google", "Entrar com Google"],
  ["/privacidade", "Política de privacidade"],
] as const;

/** Rotas da SPA (PRD §9.5): públicas, privadas com guarda e 404. */
export function AppRoutes() {
  const { pathname } = useLocation();

  return (
    <ErrorBoundary resetKey={pathname}>
      <Routes>
        <Route path="/entrar" element={<LoginPage />} />
        {PUBLIC_PAGES.map(([path, title]) => (
          <Route key={path} path={path} element={<ComingSoonPage title={title} />} />
        ))}
        <Route element={<RequireSession />}>
          <Route element={<PrivateLayout />}>
            <Route path="/" element={<HomePage user={DEMO_USER} sections={DEMO_SECTIONS} />} />
            <Route
              path="/boas-vindas/secoes"
              element={<HomePage user={DEMO_USER} sections={[]} />}
            />
            {DEMO_SECTIONS.map((section) => (
              <Route
                key={section.key}
                // `/*` cobre as subrotas (ex.: /estudos/:id/ler e /ia/:conversa).
                path={`${section.path}/*`}
                element={
                  section.key === "todos" ? (
                    <TodosDemoPage />
                  ) : (
                    <SectionPlaceholderPage section={section} />
                  )
                }
              />
            ))}
            <Route path="/configuracoes/*" element={<SettingsPage user={DEMO_USER} />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  );
}
