import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Logo } from "../components/Logo";
import { Illustration, ILLUSTRATIONS, type IllustrationName } from "../illustrations/Illustration";

const directory = resolve("src/illustrations/svg");

describe("arquivos SVG próprios (PRD §12.4)", () => {
  it.each(readdirSync(directory))("%s tem viewBox e não fixa tamanho", (file) => {
    const root = /<svg\b[^>]*>/.exec(readFileSync(resolve(directory, file), "utf8"))?.[0] ?? "";

    expect(root).toContain("viewBox=");
    expect(root).not.toMatch(/\s(width|height)=/);
  });
});

describe("Illustration", () => {
  it.each(Object.keys(ILLUSTRATIONS) as IllustrationName[])(
    "%s sai do SVGO com viewBox, decorativa",
    (name) => {
      const svg = render(<Illustration name={name} />).container.querySelector("svg");

      expect(svg?.getAttribute("viewBox")).toBe("0 0 160 120");
      expect(svg?.getAttribute("aria-hidden")).toBe("true");
      expect(svg?.getAttribute("focusable")).toBe("false");
      expect(svg?.childElementCount).toBeGreaterThan(0);
    },
  );
});

describe("Logo", () => {
  it("mostra o nome ao lado do símbolo decorativo", () => {
    const { container } = render(<Logo />);

    expect(screen.getByText("SIGP")).toBeDefined();
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
  });

  it("compacto, o símbolo leva o nome", () => {
    render(<Logo compact />);

    expect(screen.getByRole("img", { name: "SIGP" })).toBeDefined();
    expect(screen.queryByText("SIGP", { selector: "span" })).toBeNull();
  });
});
