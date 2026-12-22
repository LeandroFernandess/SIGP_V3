/*
 * Dados fictícios da Sprint 1, para navegar pelo layout sem API. Somem quando as
 * sprints das seções chegarem (catálogo e rótulos passam a vir da API).
 */
import type { NavItem, NavUser } from "../../components/navigation";
import { SECTION_ICONS, type SectionKey } from "../../app/sectionIcons";
import type { IllustrationName } from "../../illustrations/Illustration";

export const DEMO_USER: NavUser = { name: "Ana Beatriz", code: "SIGP07" };

/** Uma seção como o layout precisa dela. */
export interface DemoSection {
  key: SectionKey;
  path: string;
  label: string;
  summary: string;
  illustration: IllustrationName;
}

export const DEMO_SECTIONS: readonly DemoSection[] = [
  {
    key: "todos",
    path: "/tarefas",
    label: "Tarefas",
    summary: "4 tarefas pendentes",
    illustration: "todos",
  },
  {
    key: "shopping",
    path: "/compras",
    label: "Compras",
    summary: "7 itens para comprar",
    illustration: "shopping",
  },
  {
    key: "income",
    path: "/renda",
    label: "Renda",
    summary: "Salário mensal R$ 4.250,00",
    illustration: "income",
  },
  {
    key: "health",
    path: "/exames",
    label: "Exames",
    summary: "3 resultados fora da faixa",
    illustration: "health",
  },
  {
    key: "documents",
    path: "/documentos",
    label: "Documentos",
    summary: "12 documentos",
    illustration: "documents",
  },
  {
    key: "bookmarks",
    path: "/links",
    label: "Links úteis",
    summary: "9 links",
    illustration: "bookmarks",
  },
  { key: "vault", path: "/senhas", label: "Senhas", summary: "15 senhas", illustration: "vault" },
  {
    key: "wishlist",
    path: "/desejos",
    label: "Desejos",
    summary: "5 desejos",
    illustration: "wishlist",
  },
  {
    key: "reminders",
    path: "/lembretes",
    label: "Lembretes",
    summary: "2 lembretes vencidos",
    illustration: "reminders",
  },
  {
    key: "studies",
    path: "/estudos",
    label: "Estudos",
    summary: "2 livros em leitura",
    illustration: "studies",
  },
  { key: "ai", path: "/ia", label: "IA", summary: "1 conversa", illustration: "ai" },
];

export const HOME_ITEM: NavItem = { to: "/", label: "Início", icon: SECTION_ICONS.home };

export const SETTINGS_ITEM: NavItem = {
  to: "/configuracoes",
  label: "Configurações",
  icon: SECTION_ICONS.settings,
};

export const DEMO_NAV: readonly NavItem[] = [
  HOME_ITEM,
  ...DEMO_SECTIONS.map((section) => ({
    to: section.path,
    label: section.label,
    icon: SECTION_ICONS[section.key],
  })),
];
