import { IconButton } from "../components/IconButton";
import { useThemeChoice } from "../features/settings/theme";
import { useTheme } from "../lib/theme";

/** Botão da topbar que troca o tema na hora (e, com sessão, o grava na conta). */
export function ThemeToggle() {
  const dark = useTheme() === "dark";
  const choose = useThemeChoice();

  return (
    <IconButton
      icon={dark ? "sun" : "moon"}
      label={dark ? "Usar tema claro" : "Usar tema escuro"}
      onClick={() => {
        choose(dark ? "light" : "dark");
      }}
    />
  );
}
