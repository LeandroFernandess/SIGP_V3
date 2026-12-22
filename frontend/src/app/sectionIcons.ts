import type { IconName } from "../icons/registry";

/** Um ícone por seção (PRD §12.4). As chaves são os nomes das apps do backend. */
export const SECTION_ICONS = {
  home: "home",
  todos: "list-checks",
  shopping: "cart",
  income: "wallet",
  health: "stethoscope",
  documents: "folder",
  bookmarks: "link",
  vault: "lock",
  wishlist: "heart",
  reminders: "bell",
  studies: "book-open",
  ai: "sparkles",
  settings: "settings",
} as const satisfies Record<string, IconName>;

/** Seção do catálogo (RF03), sem Início e Configurações. */
export type SectionKey = Exclude<keyof typeof SECTION_ICONS, "home" | "settings">;
