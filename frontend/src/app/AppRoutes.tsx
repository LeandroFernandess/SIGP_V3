import { Route, Routes, useLocation } from "react-router";

import { RequireSession } from "../features/auth/RequireSession";
import { LoginPage } from "../pages/auth/LoginPage";
import { PasswordRecoveryPage } from "../pages/auth/PasswordRecoveryPage";
import { PasswordResetPage } from "../pages/auth/PasswordResetPage";
import { SignupPage } from "../pages/auth/SignupPage";
import { ComingSoonPage } from "../pages/ComingSoonPage";
import { HomePage } from "../pages/HomePage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { OnboardingPage } from "../pages/OnboardingPage";
import { PrivacyPage } from "../pages/PrivacyPage";
import { SectionPlaceholderPage } from "../pages/SectionPlaceholderPage";
import { SettingsPage } from "../pages/SettingsPage";
import { ErrorBoundary } from "./ErrorBoundary";
import { PrivateLayout } from "./PrivateLayout";
import { SECTIONS } from "./sections";

/** Rotas da SPA (PRD §9.5): públicas, privadas com guarda e 404. */
export function AppRoutes() {
  const { pathname } = useLocation();

  return (
    <ErrorBoundary resetKey={pathname}>
      <Routes>
        <Route path="/entrar" element={<LoginPage />} />
        <Route path="/cadastro" element={<SignupPage />} />
        <Route path="/recuperar-senha" element={<PasswordRecoveryPage />} />
        <Route path="/redefinir-senha/:uid/:token" element={<PasswordResetPage />} />
        <Route path="/privacidade" element={<PrivacyPage />} />
        <Route path="/retorno-google" element={<ComingSoonPage title="Entrar com Google" />} />
        <Route element={<RequireSession />}>
          <Route element={<PrivateLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/boas-vindas/secoes" element={<OnboardingPage />} />
            {SECTIONS.map((section) => (
              <Route
                key={section.key}
                // `/*` cobre as subrotas (ex.: /estudos/:id/ler e /ia/:conversa).
                path={`${section.path}/*`}
                element={<SectionPlaceholderPage section={section} />}
              />
            ))}
            <Route path="/configuracoes/*" element={<SettingsPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  );
}
