import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { describe, expect, it, vi } from "vitest";

import { App, AppRoutes } from "../app/App";
import { createQueryClient } from "../app/queryClient";
import { UnauthorizedRedirect } from "../app/UnauthorizedRedirect";
import { api } from "../lib/api";
import { ApiError } from "../lib/api/client";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

describe("app (fumaça)", () => {
  it("abre em /entrar", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "Entrar" })).toBeDefined();
    expect(window.location.pathname).toBe("/entrar");
  });

  it.each(["/", "/rota-desconhecida"])("redireciona %s para /entrar", (path) => {
    renderAt(path);
    expect(screen.getByRole("heading", { level: 1, name: "Entrar" })).toBeDefined();
  });
});

function LoginProbe() {
  const state = useLocation().state as { from?: string } | null;
  return <p>veio de {state?.from}</p>;
}

describe("sessão encerrada", () => {
  it("leva ao login e guarda a rota atual", async () => {
    vi.stubGlobal("fetch", () => Promise.resolve(new Response("{}", { status: 401 })));
    render(
      <MemoryRouter initialEntries={["/tarefas?pagina=2"]}>
        <UnauthorizedRedirect />
        <Routes>
          <Route path="/entrar" element={<LoginProbe />} />
          <Route path="/tarefas" element={<p>tarefas</p>} />
        </Routes>
      </MemoryRouter>,
    );

    await expect(api.get("/api/v1/qualquer/" as never)).rejects.toBeInstanceOf(ApiError);

    expect(await screen.findByText("veio de /tarefas?pagina=2")).toBeDefined();
  });
});

describe("cache da API", () => {
  it("não repete pedidos recusados pelo servidor, só falhas passageiras", () => {
    const retry = createQueryClient().getDefaultOptions().queries?.retry as (
      count: number,
      error: unknown,
    ) => boolean;

    expect(retry(0, new ApiError(404, "not_found", "x"))).toBe(false);
    expect(retry(0, new ApiError(500, "server_error", "x"))).toBe(true);
    expect(retry(0, new ApiError(0, "network_error", "x"))).toBe(true);
    expect(retry(2, new ApiError(500, "server_error", "x"))).toBe(false);
  });
});
