import type { ReactNode } from "react";

import { Logo } from "../components/Logo";
import { ThemeToggle } from "../app/ThemeToggle";

/** Moldura das telas sem sidebar (públicas e de erro). */
export function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="flex items-center justify-between p-3">
        <Logo />
        <ThemeToggle />
      </header>
      <main className="flex flex-1 flex-col items-center justify-center gap-4 p-6 text-center">
        {children}
      </main>
    </div>
  );
}
