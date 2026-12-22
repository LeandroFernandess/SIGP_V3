// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { parseThemeTokens } from "../lib/design/tokens";

const read = (path: string) => readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8");
const tokensCss = read("../styles/tokens.css");
const html = read("../../../design_system/design-system.html");
const tokens = parseThemeTokens(tokensCss);

const hexes = (source: string) =>
  new Set([...source.matchAll(/#[0-9a-fA-F]{6}\b/g)].map(([hex]) => hex.toUpperCase()));

describe("design_system/design-system.html (PRD §12.1)", () => {
  it("usa exatamente os hex do tokens.css", () => {
    expect([...hexes(html)].sort()).toEqual([...hexes(tokensCss)].sort());
  });

  it("declara os mesmos valores em cada tema", () => {
    expect(parseThemeTokens(html)).toEqual(tokens);
  });

  it.each(["light", "dark"] as const)("mostra o nome e o hex de cada token do tema %s", (theme) => {
    const start = html.indexOf(`<section data-theme="${theme}"`);
    const section = html.slice(start, html.indexOf("</section>", html.indexOf(">Sidebar<", start)));

    for (const [name, hex] of Object.entries(tokens[theme])) {
      expect(section).toContain(
        `<code class="block break-all">${name}</code><code class="text-muted">${hex}</code>`,
      );
    }
  });
});
