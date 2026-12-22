import { IconButton } from "../components/IconButton";
import { setTheme, useTheme } from "../lib/theme";

/** Botão da topbar que troca o tema na hora. */
export function ThemeToggle() {
  const dark = useTheme() === "dark";

  return (
    <IconButton
      icon={dark ? "sun" : "moon"}
      label={dark ? "Usar tema claro" : "Usar tema escuro"}
      onClick={() => {
        setTheme(dark ? "light" : "dark");
      }}
    />
  );
}
