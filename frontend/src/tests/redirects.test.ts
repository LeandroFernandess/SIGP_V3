import { describe, expect, it } from "vitest";

import { loginPath, safeNextPath } from "../features/auth/redirects";

describe("loginPath", () => {
  it("não guarda o Início e codifica o resto", () => {
    expect(loginPath("/")).toBe("/entrar");
    expect(loginPath("/tarefas?a=1&b=2")).toBe("/entrar?next=%2Ftarefas%3Fa%3D1%26b%3D2");
  });
});

describe("safeNextPath", () => {
  it.each(["/tarefas", "/tarefas?pagina=2#topo", "/ia/melhorias"])("aceita %s", (next) => {
    expect(safeNextPath(next)).toBe(next);
  });

  it.each([
    null,
    "",
    "tarefas",
    "https://exemplo.com",
    "//exemplo.com",
    "/\\exemplo.com",
    "/\t/exemplo.com",
    "/.//exemplo.com",
    "//[",
    "///",
    "javascript:alert(1)",
    "/entrar?next=%2Fentrar",
  ])("recusa %j", (next) => {
    expect(safeNextPath(next)).toBe("/");
  });
});
