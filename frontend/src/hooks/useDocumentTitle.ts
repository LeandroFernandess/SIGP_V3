import { useEffect } from "react";

import { useTabActive } from "../tabs/context";

/**
 * Dá a cada tela o seu título no navegador (WCAG 2.4.2). Uma tela numa guia
 * oculta não troca o título da guia ativa.
 */
export function useDocumentTitle(title: string): void {
  const active = useTabActive();
  useEffect(() => {
    if (active) document.title = `${title} — SIGP`;
  }, [title, active]);
}
