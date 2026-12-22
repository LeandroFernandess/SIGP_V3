import { useEffect } from "react";

/** Dá a cada tela o seu título no navegador (WCAG 2.4.2). */
export function useDocumentTitle(title: string): void {
  useEffect(() => {
    document.title = `${title} — SIGP`;
  }, [title]);
}
