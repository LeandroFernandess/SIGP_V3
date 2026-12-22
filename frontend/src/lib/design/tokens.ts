/** Variáveis de um bloco CSS, por nome (ex.: `--color-bg`). */
export type TokenMap = Record<string, string>;

/** Cores de cada tema, lidas de `tokens.css`. */
export interface ThemeTokens {
  light: TokenMap;
  dark: TokenMap;
}

function declarations(css: string, selector: string): TokenMap {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`Bloco não encontrado em tokens.css: ${selector}`);
  const body = css.slice(start, css.indexOf("}", start));
  const entries = [...body.matchAll(/(--color-[\w-]+):\s*(#[0-9a-fA-F]{6});/g)];
  return Object.fromEntries(
    entries.map(([, name = "", hex = ""]): [string, string] => [name, hex.toUpperCase()]),
  );
}

/**
 * Extrai os hex dos blocos de tema claro e escuro.
 *
 * @param css - conteúdo de `tokens.css`
 */
export function parseThemeTokens(css: string): ThemeTokens {
  return {
    light: declarations(css, '[data-theme="light"]'),
    dark: declarations(css, '[data-theme="dark"]'),
  };
}
