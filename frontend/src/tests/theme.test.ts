import { beforeEach, describe, expect, it } from "vitest";

import { currentTheme, initTheme, setTheme } from "../lib/theme";

const root = document.documentElement;

describe("tema", () => {
  beforeEach(() => {
    delete root.dataset.theme;
    document.cookie = "sigp_theme=; Max-Age=0; Path=/";
  });

  it("respeita o data-theme que o Django entregou (CA-04.4)", () => {
    root.dataset.theme = "dark";

    initTheme("sigp_theme=light");

    expect(currentTheme()).toBe("dark");
  });

  it.each([
    ["outro=1; sigp_theme=dark", "dark"],
    ["sigp_theme=light", "light"],
    ["sigp_theme=rosa", "light"],
    ["", "light"],
  ])("sem data-theme, lê o cookie %j → %s", (cookies, expected) => {
    initTheme(cookies);

    expect(root.dataset.theme).toBe(expected);
  });

  it("troca na hora e grava o cookie", () => {
    setTheme("dark");

    expect(root.dataset.theme).toBe("dark");
    expect(document.cookie).toContain("sigp_theme=dark");
  });

  it("trata um data-theme desconhecido como claro", () => {
    root.dataset.theme = "rosa";

    expect(currentTheme()).toBe("light");
  });
});
