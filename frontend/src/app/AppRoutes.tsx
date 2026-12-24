import { Route, Routes, useLocation } from "react-router";

import { RequireSession } from "../features/auth/RequireSession";
import { RequireOnboarding } from "../features/sections/RequireOnboarding";
import { SectionRoute } from "../features/sections/SectionRoute";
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
import { ProfilePage } from "../pages/ProfilePage";
import { SectionsPage } from "../pages/SectionsPage";
import { SecurityPage } from "../pages/SecurityPage";
import { SettingsPage } from "../pages/SettingsPage";
import { ErrorBoundary } from "./ErrorBoundary";
import { PrivateLayout } from "./PrivateLayout";
import { ONBOARDING_PATH, SECTION_PATHS } from "./sections";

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
          <Route path={ONBOARDING_PATH} element={<OnboardingPage />} />
          <Route element={<RequireOnboarding />}>
            <Route element={<PrivateLayout />}>
              <Route path="/" element={<HomePage />} />
              {SECTION_PATHS.map((section) => (
                <Route
                  key={section.key}
                  // `/*` cobre as subrotas (ex.: /estudos/:id/ler e /ia/:conversa).
                  path={`${section.path}/*`}
                  element={<SectionRoute sectionKey={section.key} />}
                />
              ))}
              <Route path="/configuracoes/perfil" element={<ProfilePage />} />
              <Route path="/configuracoes/secoes" element={<SectionsPage />} />
              <Route path="/configuracoes/seguranca" element={<SecurityPage />} />
              <Route path="/configuracoes/*" element={<SettingsPage />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  );
}
