import { Navigate, Route, Routes, useLocation } from "react-router";

import { RequireSession } from "../features/auth/RequireSession";
import { RequireOnboarding } from "../features/sections/RequireOnboarding";
import { ConsentPage } from "../pages/auth/ConsentPage";
import { GoogleReturnPage } from "../pages/auth/GoogleReturnPage";
import { LoginPage } from "../pages/auth/LoginPage";
import { NewCodePage } from "../pages/auth/NewCodePage";
import { PasswordRecoveryPage } from "../pages/auth/PasswordRecoveryPage";
import { PasswordResetPage } from "../pages/auth/PasswordResetPage";
import { SignupPage } from "../pages/auth/SignupPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { OnboardingPage } from "../pages/OnboardingPage";
import { PrivacyPage } from "../pages/PrivacyPage";
import { ErrorBoundary } from "./ErrorBoundary";
import { ONBOARDING_PATH, SECTION_PATHS, SETTINGS_ITEM, HOME_ITEM } from "./sections";

/** Endereços que viram guias; aqui só passam pelas guardas. */
const APP_PATHS = [
  HOME_ITEM.to,
  ...SECTION_PATHS.map((section) => `${section.path}/*`),
  `${SETTINGS_ITEM.to}/*`,
];

/**
 * Rotas de fora das guias (PRD §9.5): públicas, passos antes do app e 404.
 *
 * Com sessão e seções escolhidas, o `AppRoot` mostra as guias no lugar dos
 * endereços do app; as telas deles ficam em `tabs/routes.tsx`.
 */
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
            {APP_PATHS.map((path) => (
              // O `AppRoot` mostra as guias antes; se algo escapar, nada de tela vazia.
              <Route key={path} path={path} element={<Navigate to={HOME_ITEM.to} replace />} />
            ))}
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  );
}
