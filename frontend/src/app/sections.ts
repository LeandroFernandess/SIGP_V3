/*
 * Endereços das seções (PRD §9.5) e os itens fixos da navegação. O catálogo e as
 * seções ativas de cada pessoa passam a vir da API na Sprint 4.
 */
import type { NavItem } from "../components/navigation";
import { SECTION_ICONS, type SectionKey } from "./sectionIcons";

/** Uma seção como as rotas precisam dela. A chave também nomeia a ilustração. */
export interface Section {
  key: SectionKey;
  path: string;
  label: string;
}

export const SECTIONS: readonly Section[] = [
  { key: "todos", path: "/tarefas", label: "Tarefas" },
  { key: "shopping", path: "/compras", label: "Compras" },
  { key: "income", path: "/renda", label: "Renda" },
  { key: "health", path: "/exames", label: "Exames" },
  { key: "documents", path: "/documentos", label: "Documentos" },
  { key: "bookmarks", path: "/links", label: "Links úteis" },
  { key: "vault", path: "/senhas", label: "Senhas" },
  { key: "wishlist", path: "/desejos", label: "Desejos" },
  { key: "reminders", path: "/lembretes", label: "Lembretes" },
  { key: "studies", path: "/estudos", label: "Estudos" },
  { key: "ai", path: "/ia", label: "IA" },
];

export const HOME_ITEM: NavItem = { to: "/", label: "Início", icon: SECTION_ICONS.home };

export const SETTINGS_ITEM: NavItem = {
  to: "/configuracoes",
  label: "Configurações",
  icon: SECTION_ICONS.settings,
};
