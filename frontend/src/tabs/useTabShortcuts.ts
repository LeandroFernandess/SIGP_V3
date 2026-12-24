import { useEffect, type Dispatch } from "react";

import type { OpenMode, Tab, TabsAction } from "./reducer";

interface Options {
  tabs: readonly Tab[];
  activeId: string;
  open: (path: string, mode: OpenMode) => void;
  requestClose: (id: string) => void;
  dispatch: Dispatch<TabsAction>;
}

/**
 * Alt+T abre, Alt+W fecha e Alt+1…8 selecionam guias (RF18.10). Ctrl/Cmd+T e
 * Ctrl/Cmd+W são do navegador e ficam com ele.
 *
 * A tecla é lida pela posição (`event.code`), também com o foco num campo: no
 * Windows e no Linux, Alt com letra não digita nada. Com um diálogo ou a gaveta
 * abertos, os atalhos não agem.
 */
export function useTabShortcuts({ tabs, activeId, open, requestClose, dispatch }: Options): void {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (!event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.repeat) return;
      // AltGr digita símbolos em vários teclados.
      if (event.getModifierState("AltGraph")) return;
      if (document.querySelector("[data-scroll-lock]")) return;
      const digit = /^Digit([1-8])$/.exec(event.code)?.[1];
      if (event.code === "KeyT") {
        open("/", "blank");
      } else if (event.code === "KeyW") {
        requestClose(activeId);
      } else if (digit) {
        const tab = tabs[Number(digit) - 1];
        if (tab) dispatch({ type: "select", id: tab.id });
      } else {
        return;
      }
      event.preventDefault();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [tabs, activeId, open, requestClose, dispatch]);
}
