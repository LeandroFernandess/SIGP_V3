import type { IconName } from "../icons/registry";

/** Um destino da navegação lateral. */
export interface NavItem {
  to: string;
  label: string;
  icon: IconName;
}

/** Quem está logado, como a sidebar mostra. */
export interface NavUser {
  name: string;
  code: string;
  /** Endereço protegido da foto, quando há uma. */
  avatarUrl?: string | undefined;
}
