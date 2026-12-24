import { useCallback, useMemo } from "react";
import { RouterProvider, type createMemoryRouter } from "react-router";

import { TabContext, tabButtonId, tabPanelId } from "./context";

/** Propriedades do {@link TabPanel}. */
export interface TabPanelProps {
  id: string;
  active: boolean;
  router: ReturnType<typeof createMemoryRouter>;
  setDirty: (id: string, form: string, dirty: boolean) => void;
}

/**
 * O conteúdo de uma guia, com o próprio roteador. Fica montado quando oculto
 * (`hidden`), para guardar a tela, os formulários e o histórico (RF18.3).
 */
export function TabPanel({ id, active, router, setDirty }: TabPanelProps) {
  const report = useCallback(
    (form: string, dirty: boolean) => {
      setDirty(id, form, dirty);
    },
    [id, setDirty],
  );
  const scope = useMemo(() => ({ id, active, setDirty: report }), [id, active, report]);

  return (
    <div role="tabpanel" id={tabPanelId(id)} aria-labelledby={tabButtonId(id)} hidden={!active}>
      <TabContext value={scope}>
        <RouterProvider router={router} useTransitions={false} />
      </TabContext>
    </div>
  );
}
