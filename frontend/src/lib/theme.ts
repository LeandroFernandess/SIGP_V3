import { useSyncExternalStore } from "react";

/** Tema da interface (RF04.3). Os valores são os de `User.theme`. */
export type Theme = "light" | "dark";

/** Cookie lido pela `spa_shell` para quem não tem sessão. */
export const THEME_COOKIE = "sigp_theme";

const ONE_YEAR = 60 * 60 * 24 * 365;
const listeners = new Set<() => void>();

const isTheme = (value: unknown): value is Theme => value === "light" || value === "dark";

/** Tema gravado em `<html data-theme>`; o padrão é o claro. */
export function currentTheme(): Theme {
  const value = document.documentElement.dataset.theme;
  return isTheme(value) ? value : "light";
}

/**
 * Garante `data-theme` antes da primeira pintura. Em produção o Django já o
 * entrega; no Vite (desenvolvimento) vem do cookie.
 */
export function initTheme(cookies: string = document.cookie): void {
  if (isTheme(document.documentElement.dataset.theme)) return;
  const saved = new RegExp(`(?:^|;\\s*)${THEME_COOKIE}=([^;]*)`).exec(cookies)?.[1];
  document.documentElement.dataset.theme = isTheme(saved) ? saved : "light";
}

/** Aplica o tema na hora, em toda a interface, e o lembra neste navegador. */
export function setTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  const secure = window.location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${THEME_COOKIE}=${theme}; Path=/; Max-Age=${ONE_YEAR}; SameSite=Lax${secure}`;
  for (const notify of listeners) notify();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Tema atual, para componentes que o mostram ou trocam. */
export function useTheme(): Theme {
  return useSyncExternalStore(subscribe, currentTheme);
}
