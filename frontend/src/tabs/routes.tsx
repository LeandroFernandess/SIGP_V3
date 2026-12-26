/* As telas do app dentro de cada guia (PRD §9.5), sem o layout: ele é um só, por fora. */
import type { RouteObject } from "react-router";

import { SECTION_PATHS, SETTINGS_ITEM, HOME_ITEM } from "../app/sections";
import { SectionRoute } from "../features/sections/SectionRoute";
import { FailurePage } from "../pages/FailurePage";
import { HomePage } from "../pages/HomePage";
import { NotFoundContent } from "../pages/NotFoundPage";
import { PhotoAndThemePage } from "../pages/PhotoAndThemePage";
import { PrivacySettingsPage } from "../pages/PrivacySettingsPage";
import { ProfilePage } from "../pages/ProfilePage";
import { SectionsPage } from "../pages/SectionsPage";
import { SecurityPage } from "../pages/SecurityPage";
import { SettingsPage } from "../pages/SettingsPage";

/** A tabela de rotas de uma guia. Tela privada nova entra aqui. */
export const TAB_ROUTES: RouteObject[] = [
  {
    // Sem isto, uma falha mostraria o erro padrão do React Router, com detalhes.
    errorElement: <FailurePage />,
    children: [
      { path: HOME_ITEM.to, element: <HomePage /> },
      ...SECTION_PATHS.map((section) => ({
        // `/*` cobre as subrotas (ex.: /estudos/:id/ler e /ia/:conversa).
        path: `${section.path}/*`,
        // A key impede que o React reaproveite o estado de uma seção em outra.
        element: <SectionRoute key={section.key} sectionKey={section.key} />,
      })),
      { path: `${SETTINGS_ITEM.to}/perfil`, element: <ProfilePage /> },
      { path: `${SETTINGS_ITEM.to}/foto-e-tema`, element: <PhotoAndThemePage /> },
      { path: `${SETTINGS_ITEM.to}/secoes`, element: <SectionsPage /> },
      { path: `${SETTINGS_ITEM.to}/seguranca`, element: <SecurityPage /> },
      { path: `${SETTINGS_ITEM.to}/privacidade`, element: <PrivacySettingsPage /> },
      { path: `${SETTINGS_ITEM.to}/*`, element: <SettingsPage /> },
      { path: "*", element: <NotFoundContent /> },
    ],
  },
];
