// @vitest-environment node
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { findLiteralColors } from "../lib/design/literalColors";

const src = fileURLToPath(new URL("..", import.meta.url));

// tokens.css é a fonte das cores; os testes citam cores para conferi-las.
const ALLOWED = [join("styles", "tokens.css"), "tests", join("lib", "api", "schema.d.ts")];

describe("cores só em tokens.css (PRD §12.3)", () => {
  it("nenhum outro arquivo de src/ tem cor literal", () => {
    const offenders = readdirSync(src, { recursive: true, encoding: "utf8" })
      .filter((file) => /\.(css|tsx?|svg|html)$/.test(file))
      .filter((file) => !ALLOWED.some((allowed) => file.startsWith(allowed)))
      .flatMap((file) =>
        findLiteralColors(readFileSync(join(src, file), "utf8")).map(
          (color) => `${relative(src, join(src, file))}: ${color}`,
        ),
      );

    expect(offenders).toEqual([]);
  });

  it.each([
    ["color: #fff;", "#fff"],
    ['className="bg-[#77573D]"', "#77573D"],
    ["background: rgb(17 14 12 / 0.5)", "rgb("],
    ["color: hsl(0 0% 0%)", "hsl("],
    ["color: oklch(70% 0.1 20)", "oklch("],
    ['<path fill="white"/>', 'fill="white"'],
    ['<path stroke="red"/>', 'stroke="red"'],
    ["color: white;", "color: white"],
    ["border: 1px solid white;", "border: 1px solid white"],
    ["color: WHITE;", "color: WHITE"],
    ["background: RGB(17 14 12 / 0.5)", "RGB("],
  ])("detecta %s", (source, found) => {
    expect(findLiteralColors(source)).toContain(found);
  });

  it.each([
    'href="#conteudo"',
    'fill="currentColor" stroke="none"',
    'fill="var(--color-surface-soft)"',
    "color: var(--color-fg);",
    "background-color: transparent;",
    "color: inherit;",
    "const id = `#${name}`;",
  ])("aceita %s", (source) => {
    expect(findLiteralColors(source)).toEqual([]);
  });
});
