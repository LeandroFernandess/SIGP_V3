import { useEffect, useId } from "react";

import { useTabScope } from "./context";

/**
 * Registra na guia que há um formulário alterado e não salvo, para que fechar a
 * guia peça confirmação (RF18.6). Fora das guias, não faz nada.
 *
 * @param dirty - compare o que está nos campos com o valor carregado; volta a
 *   `false` ao salvar ou descartar
 */
export function useDirtyForm(dirty: boolean): void {
  const setDirty = useTabScope()?.setDirty;
  const form = useId();

  useEffect(() => {
    if (!setDirty || !dirty) return;
    setDirty(form, true);
    return () => {
      setDirty(form, false);
    };
  }, [setDirty, form, dirty]);
}
