import type { ReactNode } from "react";

import { AuthLayout } from "./AuthLayout";

/** O código recém-gerado, para a pessoa anotar (RF01.2). */
export function CodeScreen({ code, children }: { code: string; children: ReactNode }) {
  return (
    <AuthLayout title="Conta criada" documentTitle="Seu código" focusTitle>
      <p>O seu código SIGP é:</p>
      <p data-testid="codigo" className="text-center font-mono text-4xl font-bold break-all">
        {code}
      </p>
      {children}
    </AuthLayout>
  );
}
