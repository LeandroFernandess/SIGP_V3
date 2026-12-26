/* O que cada endereço do app é para as guias: seção, destino, rótulo e ícone. */
import { SECTION_PATHS, SETTINGS_ITEM, HOME_ITEM, type SectionKey } from "../app/sections";
import { sectionIcon, type Section } from "../features/sections/catalog";
import type { IconName } from "../icons/registry";

const SETTINGS_PAGES: Readonly<Record<string, string>> = {
  "/configuracoes/perfil": "Perfil",
  "/configuracoes/foto-e-tema": "Foto e tema",
  "/configuracoes/secoes": "Seções",
  "/configuracoes/seguranca": "Segurança",
  "/configuracoes/privacidade": "Privacidade",
};

/**
 * Só o caminho, sem query nem âncora, como o React Router o casa: sem diferenciar
 * maiúsculas e sem a barra final.
 */
export function pathnameOf(path: string): string {
  const pathname = (path.split(/[?#]/, 1)[0] ?? path).toLowerCase();
  return pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
}

const isUnder = (pathname: string, root: string) =>
  pathname === root || pathname.startsWith(`${root}/`);

const sectionAt = (path: string) => {
  const pathname = pathnameOf(path);
  return SECTION_PATHS.find((item) => isUnder(pathname, item.path));
};

/** A seção dona do endereço, se for de uma. */
export const sectionKeyOf = (path: string): SectionKey | undefined => sectionAt(path)?.key;

/**
 * O item da sidebar a que o endereço pertence: `/`, `/configuracoes` ou a raiz da
 * seção. Um endereço desconhecido é o próprio destino.
 */
export function destinationOf(path: string): string {
  const pathname = pathnameOf(path);
  if (isUnder(pathname, SETTINGS_ITEM.to)) return SETTINGS_ITEM.to;
  return sectionAt(path)?.path ?? pathname;
}

/**
 * Se o navegador deixa o caminho como está. `.`, `..`, barra invertida e os
 * equivalentes em `%` levariam a barra de endereço a outra rota, até fora do app.
 */
export function isStablePath(path: string): boolean {
  const pathname = path.split(/[?#]/, 1)[0] ?? path;
  return (
    !/%(2e|2f|5c)/i.test(pathname) && new URL(pathname, "http://sigp.invalid").pathname === pathname
  );
}

/** Se o endereço é uma tela privada, que vive dentro das guias (PRD §9.5). */
export function isAppPath(path: string): boolean {
  const pathname = pathnameOf(path);
  return (
    pathname === HOME_ITEM.to ||
    isUnder(pathname, SETTINGS_ITEM.to) ||
    sectionAt(path) !== undefined
  );
}

/** O que a barra mostra para uma guia. */
export interface TabLabel {
  label: string;
  icon: IconName;
}

/**
 * Rótulo e ícone conforme a tela atual da guia. O rótulo é o mesmo título da
 * tela; o das seções vem do catálogo da API.
 *
 * @param path - rota da guia
 * @param sections - catálogo, quando já chegou
 */
export function describePath(path: string, sections: readonly Section[] | undefined): TabLabel {
  const pathname = pathnameOf(path);
  if (pathname === HOME_ITEM.to) return { label: HOME_ITEM.label, icon: HOME_ITEM.icon };
  if (isUnder(pathname, SETTINGS_ITEM.to)) {
    return { label: SETTINGS_PAGES[pathname] ?? SETTINGS_ITEM.label, icon: SETTINGS_ITEM.icon };
  }
  const key = sectionKeyOf(path);
  if (!key) return { label: "Página não encontrada", icon: "info" };
  if (!sections) return { label: "Seção", icon: "info" };
  const section = sections.find((item) => item.key === key);
  // Fora do catálogo de quem está logado (seção restrita): a tela é o 404.
  return section
    ? { label: section.label, icon: sectionIcon(section.icon) }
    : { label: "Página não encontrada", icon: "info" };
}
