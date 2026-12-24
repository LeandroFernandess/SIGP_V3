/* Contextos das guias: o estado central e a guia em que cada tela está. */
import { createContext, useContext } from "react";
import type { createMemoryRouter, Navigator } from "react-router";

import type { OpenMode, Tab } from "./reducer";

/** As guias abertas e o que se pode fazer com elas. */
export interface TabsApi {
  tabs: readonly Tab[];
  activeId: string;
  /** Abre um destino conforme o modo (RF18.2). */
  open: (path: string, mode: OpenMode) => void;
  select: (id: string) => void;
  /** Fecha a guia; com formulário alterado, pede confirmação antes. */
  requestClose: (id: string) => void;
  canClose: (id: string) => boolean;
  /** Guia esperando a confirmação de fechamento. */
  closing: Tab | undefined;
  confirmClose: () => void;
  cancelClose: () => void;
  /** O roteador da guia. */
  routerFor: (tab: Tab) => ReturnType<typeof createMemoryRouter>;
  /** Navegação da sidebar: abre na guia ativa. */
  navigator: Navigator;
  setDirty: (id: string, form: string, dirty: boolean) => void;
}

export const TabsContext = createContext<TabsApi | null>(null);

/** As guias. Exige o `TabsProvider` acima na árvore. */
export function useTabs(): TabsApi {
  const value = useContext(TabsContext);
  if (!value) throw new Error("useTabs precisa do TabsProvider.");
  return value;
}

/** A guia em que uma tela está montada. */
export interface TabScope {
  id: string;
  active: boolean;
  setDirty: (form: string, dirty: boolean) => void;
}

export const TabContext = createContext<TabScope | null>(null);

/** A guia da tela, ou `null` fora das guias. */
export const useTabScope = (): TabScope | null => useContext(TabContext);

/** Se a tela está à vista. Fora das guias, sempre está. */
export const useTabActive = (): boolean => useContext(TabContext)?.active ?? true;

/** `id` do botão da guia na barra. */
export const tabButtonId = (id: string): string => `guia-${id}`;
/** `id` do painel da guia. */
export const tabPanelId = (id: string): string => `painel-${id}`;
