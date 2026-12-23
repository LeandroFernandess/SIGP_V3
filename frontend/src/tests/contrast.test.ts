// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { contrastRatio } from "../lib/design/contrast";
import { parseThemeTokens, type ThemeTokens } from "../lib/design/tokens";

const read = (path: string) => readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8");
const tokens = parseThemeTokens(read("../styles/tokens.css"));

const TEXT = 4.5;
const UI = 3;

type Pair = [foreground: string, background: string, minimum: number];

// Pares da PRD §12.2 (e o uso descrito nela). Nomes sem o prefixo `--color-`.
const COMMON: Pair[] = [
  ["fg", "bg", TEXT],
  ["fg", "surface", TEXT],
  ["fg", "surface-soft", TEXT],
  ["fg-soft", "bg", TEXT],
  ["fg-soft", "surface", TEXT],
  ["fg-soft", "surface-soft", TEXT],
  ["muted", "bg", TEXT],
  ["muted", "surface", TEXT],
  ["muted", "surface-soft", TEXT],
  ["on-primary", "primary", TEXT],
  ["on-primary", "primary-hover", TEXT],
  ["primary", "bg", TEXT],
  ["primary", "surface", TEXT],
  ["primary", "surface-soft", TEXT],
  ["primary-hover", "bg", TEXT],
  ["danger", "bg", TEXT],
  ["danger", "surface", TEXT],
  ["success", "bg", TEXT],
  ["success", "surface", TEXT],
  ["warning", "bg", TEXT],
  ["warning", "surface", TEXT],
  // Borda de campo e anel de foco.
  ["border-strong", "bg", UI],
  ["primary", "bg", UI],
];

const PAIRS: Record<keyof ThemeTokens, Pair[]> = {
  light: [...COMMON, ["border-strong", "surface-soft", UI]],
  // No escuro, campos também aparecem dentro de cartões e modais (surface e surface-soft).
  dark: [...COMMON, ["border-strong", "surface", UI], ["border-strong", "surface-soft", UI]],
};

describe.each(["light", "dark"] as const)("contraste do tema %s", (theme) => {
  it.each(PAIRS[theme])("--color-%s sobre --color-%s ≥ %s:1", (foreground, background, minimum) => {
    const color = (name: string) => {
      const hex = tokens[theme][`--color-${name}`];
      if (!hex) throw new Error(`Token ausente: --color-${name}`);
      return hex;
    };

    expect(contrastRatio(color(foreground), color(background))).toBeGreaterThanOrEqual(minimum);
  });
});

describe("contrastRatio", () => {
  it("vai de 1 a 21", () => {
    expect(contrastRatio("#000000", "#FFFFFF")).toBeCloseTo(21, 5);
    expect(contrastRatio("#77573D", "#77573D")).toBe(1);
  });

  it("recusa cor fora do formato #RRGGBB", () => {
    expect(() => contrastRatio("red", "#FFFFFF")).toThrow("red");
  });
});

describe("tokens.css segue a PRD §12.2", () => {
  const prd = read("../../../PRD.md");
  const section = prd.slice(prd.indexOf("### 12.2 Tokens de cor"), prd.indexOf("### 12.3 "));
  const [lightTable = "", darkAndState = ""] = section.split("**Tema escuro");
  const [darkTable = "", stateTable = ""] = darkAndState.split("**Cores de estado");

  const paletteRows = (table: string) =>
    [...table.matchAll(/^\| `(--color-[\w-]+)` \| [^|]+\| `(#[0-9A-F]{6})`/gm)].map(
      (match) => [match[1] ?? "", match[2] ?? ""] as const,
    );
  const stateRows = [
    ...stateTable.matchAll(/^\| `(--color-\w+)` \| `(#[0-9A-F]{6})` \|[^|]+\| `(#[0-9A-F]{6})`/gm),
  ].map(([, name = "", light = "", dark = ""]) => ({ name, light, dark }));

  const light = Object.fromEntries([
    ...paletteRows(lightTable),
    ...stateRows.map((row) => [row.name, row.light] as const),
  ]);
  const expected = {
    // "No tema claro, --color-surface = --color-bg".
    light: { ...light, "--color-surface": light["--color-bg"] },
    dark: Object.fromEntries([
      ...paletteRows(darkTable),
      ...stateRows.map((row) => [row.name, row.dark] as const),
    ]),
  };

  it.each(["light", "dark"] as const)("tema %s com os mesmos tokens e hex", (theme) => {
    expect(Object.keys(expected[theme])).toHaveLength(14);
    expect(tokens[theme]).toEqual(expected[theme]);
  });
});
