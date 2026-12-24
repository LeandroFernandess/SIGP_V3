/*
 * Endereços das seções (PRD §9.5) e os itens fixos da navegação. Rótulo, ícone,
 * ordem e quais estão ativas vêm do catálogo da API (`features/sections`). As
 * rotas existem mesmo com a seção desativada: quem decide é o `SectionRoute`.
 */
import type { NavItem } from "../components/navigation";

/** Chave de uma seção do catálogo (`sections/registry.py`). Também nomeia a ilustração. */
export type SectionKey =
  | "shopping"
  | "todos"
  | "income"
  | "health"
  | "documents"
  | "bookmarks"
  | "studies"
  | "ai"
  | "vault"
  | "wishlist"
  | "reminders"
  | "finances";

/** Uma rota de seção. O `path` é o mesmo do catálogo (um teste do backend confere). */
export interface SectionPath {
  key: SectionKey;
  path: string;
}

// prettier-ignore
export const SECTION_PATHS: readonly SectionPath[] = [
  { key: "shopping", path: "/compras" },
  { key: "todos", path: "/tarefas" },
  { key: "income", path: "/renda" },
  { key: "health", path: "/exames" },
  { key: "documents", path: "/documentos" },
  { key: "bookmarks", path: "/links" },
  { key: "studies", path: "/estudos" },
  { key: "ai", path: "/ia" },
  { key: "vault", path: "/senhas" },
  { key: "wishlist", path: "/desejos" },
  { key: "reminders", path: "/lembretes" },
  { key: "finances", path: "/financas" },
];

export const ONBOARDING_PATH = "/boas-vindas/secoes";
export const SECTION_SETTINGS_PATH = "/configuracoes/secoes";
/** Parâmetro que leva a chave da seção desativada até Configurações → Seções. */
export const DISABLED_PARAM = "desativada";

export const HOME_ITEM: NavItem = { to: "/", label: "Início", icon: "home" };

export const SETTINGS_ITEM: NavItem = {
  to: "/configuracoes",
  label: "Configurações",
  icon: "settings",
};
