import { renderToStaticMarkup } from "react-dom/server";

import { parseThemeTokens } from "../lib/design/tokens";
import { Gallery } from "./Gallery";

/**
 * Monta o HTML estático da referência visual.
 *
 * @param css - CSS do app já compilado pelo Tailwind
 * @param tokensCss - conteúdo de `tokens.css`
 */
export function renderDesignSystem(css: string, tokensCss: string): string {
  const { light, dark } = parseThemeTokens(tokensCss);
  const shared = Object.fromEntries(
    [
      ...tokensCss.matchAll(/^ {2}(--(?:font|radius|shadow|ease|duration)-[\w-]+):\s*([^;]+);/gm),
    ].map(([, name = "", value = ""]): [string, string] => [name, value]),
  );
  const body = renderToStaticMarkup(<Gallery light={light} dark={dark} shared={shared} />);

  return [
    "<!doctype html>",
    '<html lang="pt-BR" data-theme="light">',
    "<head>",
    '<meta charset="UTF-8" />',
    '<meta name="viewport" content="width=device-width, initial-scale=1.0" />',
    "<title>SIGP — Design system</title>",
    `<style>\n${css}</style>`,
    "</head>",
    `<body>${body}</body>`,
    "</html>",
    "",
  ].join("\n");
}
