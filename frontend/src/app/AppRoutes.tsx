import { Route, Routes, useLocation } from "react-router";

import { RequireSession } from "../features/auth/RequireSession";
import { ConsentPage } from "../pages/auth/ConsentPage";
import { GoogleReturnPage } from "../pages/auth/GoogleReturnPage";
import { LoginPage } from "../pages/auth/LoginPage";
import { NewCodePage } from "../pages/auth/NewCodePage";
import { PasswordRecoveryPage } from "../pages/auth/PasswordRecoveryPage";
import { PasswordResetPage } from "../pages/auth/PasswordResetPage";
import { SignupPage } from "../pages/auth/SignupPage";
import { HomePage } from "../pages/HomePage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { OnboardingPage } from "../pages/OnboardingPage";
import { PrivacyPage } from "../pages/PrivacyPage";
import { SectionPlaceholderPage } from "../pages/SectionPlaceholderPage";
import { SecurityPage } from "../pages/SecurityPage";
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
        <Route path="/retorno-google" element={<GoogleReturnPage />} />
        <Route element={<RequireSession />}>
          {/* Sem a navegação do app: são passos antes de usá-lo. */}
          <Route path="/aceite" element={<ConsentPage />} />
          <Route path="/seu-codigo" element={<NewCodePage />} />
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
            <Route path="/configuracoes/seguranca" element={<SecurityPage />} />
            <Route path="/configuracoes/*" element={<SettingsPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  );
}
