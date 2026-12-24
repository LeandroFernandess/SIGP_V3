/*
 * A barra de endereço do navegador. O app tem um só dono do histórico real: as
 * telas públicas o usam como roteador; nas guias, ele só reflete a guia ativa
 * (PRD D-24).
 */
import { useSyncExternalStore } from "react";
import { createPath, type Navigator, type To } from "react-router";

type PopHandler = (state: unknown) => void;

const listeners = new Set<() => void>();
let popHandler: PopHandler | undefined;

const notify = () => {
  for (const listener of listeners) listener();
};

function onPopState(event: PopStateEvent) {
  // Antes de avisar a tela: quem trata o voltar (as guias) pode trocar o endereço.
  popHandler?.(event.state);
  notify();
}

function subscribe(listener: () => void) {
  if (listeners.size === 0) window.addEventListener("popstate", onPopState);
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) window.removeEventListener("popstate", onPopState);
  };
}

/** Caminho, query e âncora atuais. */
export const currentPath = (): string =>
  `${window.location.pathname}${window.location.search}${window.location.hash}`;

/** Muda o endereço sem recarregar a página. */
export function setAddress(
  path: string,
  { replace = false, state }: { replace?: boolean; state?: unknown } = {},
): void {
  if (replace) window.history.replaceState(state, "", path);
  else window.history.pushState(state, "", path);
  notify();
}

/**
 * Trata o voltar e o avançar do navegador.
 *
 * @returns função que desfaz o registro
 */
export function setPopHandler(handler: PopHandler): () => void {
  popHandler = handler;
  return () => {
    if (popHandler === handler) popHandler = undefined;
  };
}

/** O endereço atual, acompanhando as mudanças. */
export const useAddress = (): string => useSyncExternalStore(subscribe, currentPath);

const toPath = (to: To) => (typeof to === "string" ? to : createPath(to));

/** Navegador das telas de fora das guias, para o `<Router>` do React Router. */
export const browserNavigator: Navigator = {
  createHref: toPath,
  go: (delta) => {
    window.history.go(delta);
  },
  push: (to) => {
    setAddress(toPath(to));
  },
  replace: (to) => {
    setAddress(toPath(to), { replace: true });
  },
};
