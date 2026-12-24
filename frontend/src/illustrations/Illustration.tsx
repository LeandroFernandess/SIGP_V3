import Ai from "./svg/ai.svg?react";
import Bookmarks from "./svg/bookmarks.svg?react";
import Documents from "./svg/documents.svg?react";
import Failure from "./svg/failure.svg?react";
import Finances from "./svg/finances.svg?react";
import Health from "./svg/health.svg?react";
import Income from "./svg/income.svg?react";
import NotFound from "./svg/not-found.svg?react";
import Reminders from "./svg/reminders.svg?react";
import Shopping from "./svg/shopping.svg?react";
import Studies from "./svg/studies.svg?react";
import Todos from "./svg/todos.svg?react";
import Vault from "./svg/vault.svg?react";
import Welcome from "./svg/welcome.svg?react";
import Wishlist from "./svg/wishlist.svg?react";

export const ILLUSTRATIONS = {
  ai: Ai,
  bookmarks: Bookmarks,
  documents: Documents,
  failure: Failure,
  finances: Finances,
  health: Health,
  income: Income,
  "not-found": NotFound,
  reminders: Reminders,
  shopping: Shopping,
  studies: Studies,
  todos: Todos,
  vault: Vault,
  welcome: Welcome,
  wishlist: Wishlist,
} as const;

/** Nome de uma ilustração. */
export type IllustrationName = keyof typeof ILLUSTRATIONS;

/** Propriedades da {@link Illustration}. */
export interface IllustrationProps {
  name: IllustrationName;
  className?: string | undefined;
}

/** Ilustração decorativa em SVG: o texto ao lado dela é que dá o sentido. */
export function Illustration({ name, className }: IllustrationProps) {
  const Art = ILLUSTRATIONS[name];
  return (
    <Art
      aria-hidden="true"
      focusable="false"
      className={`h-auto w-40 max-w-full text-fg ${className ?? ""}`}
    />
  );
}
