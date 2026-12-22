import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Icon } from "../icons/Icon";
import { ICONS, type IconName } from "../icons/registry";

const svgOf = (container: HTMLElement) => {
  const svg = container.querySelector("svg");
  if (!svg) throw new Error("sem svg");
  return svg;
};

describe("Icon", () => {
  it.each([16, 20, 24] as const)("desenha com %s px, traço 2 e currentColor", (size) => {
    const svg = svgOf(render(<Icon name="bell" size={size} />).container);

    expect(svg.getAttribute("width")).toBe(String(size));
    expect(svg.getAttribute("height")).toBe(String(size));
    expect(svg.getAttribute("viewBox")).toBe("0 0 24 24");
    expect(svg.getAttribute("stroke")).toBe("currentColor");
    expect(svg.getAttribute("stroke-width")).toBe("2");
  });

  it("usa 20 px por padrão", () => {
    expect(svgOf(render(<Icon name="home" />).container).getAttribute("width")).toBe("20");
  });

  it("é decorativo sem rótulo", () => {
    const svg = svgOf(render(<Icon name="lock" />).container);

    expect(svg.getAttribute("aria-hidden")).toBe("true");
    expect(svg.getAttribute("focusable")).toBe("false");
    expect(screen.queryByRole("img")).toBeNull();
  });

  it("tem nome acessível quando recebe rótulo", () => {
    render(<Icon name="alert-triangle" label="Atenção" />);

    const svg = screen.getByRole("img", { name: "Atenção" });
    expect(svg.hasAttribute("aria-hidden")).toBe(false);
  });

  it("todo ícone registrado desenha um svg", () => {
    for (const name of Object.keys(ICONS) as IconName[]) {
      const { container, unmount } = render(<Icon name={name} />);
      expect(svgOf(container).childElementCount, name).toBeGreaterThan(0);
      unmount();
    }
  });
});
