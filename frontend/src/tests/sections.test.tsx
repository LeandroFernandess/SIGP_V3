/*
 * Escolha de seções, guarda do onboarding, sidebar dinâmica, seção desativada e
 * Início (RF03, RF06): CA-03.1, CA-03.2, CA-03.3, CA-03.4 e CA-06.2.
 */
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SessionContext, type SessionApi } from "../features/auth/sessionContext";
import { sectionIcon } from "../features/sections/catalog";
import { RequireOnboarding } from "../features/sections/RequireOnboarding";
import {
  address,
  ALL_KEYS,
  CATALOG,
  fakeApi,
  heading,
  json,
  pending,
  refusal,
  renderAt,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const LIST = "GET /api/v1/sections/";
const SAVE = "PUT /api/v1/sections/";
const ONBOARDING = "/boas-vindas/secoes";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

/** Rótulos dos links da sidebar, na ordem em que aparecem. */
const menu = () =>
  within(screen.getByRole("navigation", { name: "Principal", hidden: true }))
    .getAllByRole("link", { hidden: true })
    .map((link) => link.textContent);

/** O cartão tem por nome o rótulo seguido da descrição. */
const cardName = (label: string) => new RegExp(`^${label} `);
const card = (label: string) => screen.getByRole("button", { name: cardName(label) });

describe("onboarding (J2)", () => {
  const onboarding = () =>
    fakeApi({ [SESSION]: json(200, pending), [LIST]: json(200, sectionList([], false)) });

  it("lista as 11 seções com ícone SVG e descrição, sem Configurações (CA-03.2)", async () => {
    onboarding();
    renderAt(ONBOARDING);

    await heading("Escolha suas seções");
    const list = await screen.findByRole("list", { name: "Seções disponíveis" });
    const cards = within(list).getAllByRole("button");
    expect(cards).toHaveLength(11);
    for (const [index, section] of CATALOG.entries()) {
      const button = cards[index] as HTMLElement;
      expect(button).toBe(card(section.label));
      expect(button.getAttribute("aria-pressed")).toBe("false");
      expect(button.querySelector("svg[aria-hidden=true]")).not.toBeNull();
      // Nome acessível igual ao que se vê (WCAG 2.5.3).
      expect(button.textContent).toBe(`${section.label} ${section.description}`);
      expect(button.hasAttribute("aria-labelledby")).toBe(false);
    }
    expect(screen.queryByRole("button", { name: "Configurações" })).toBeNull();
    // Antes de concluir não há navegação do app.
    expect(screen.queryByRole("navigation", { name: "Principal", hidden: true })).toBeNull();
  });

  it("não oferece seções indisponíveis (RF03.8)", async () => {
    const future = {
      key: "future",
      label: "Futura",
      description: "Ainda não.",
      icon: "plus",
      path: "/futura",
      available: false,
      enabled: false,
    };
    const body = sectionList([], false);
    fakeApi({
      [SESSION]: json(200, pending),
      [LIST]: json(200, { ...body, sections: [...body.sections, future] }),
    });
    renderAt(ONBOARDING);

    await screen.findByRole("button", { name: cardName("Compras") });

    expect(screen.queryByRole("button", { name: cardName("Futura") })).toBeNull();
  });

  it("marca pelo teclado, envia as chaves na ordem do catálogo e entra no app", async () => {
    const api = onboarding();
    api.on(SAVE, json(200, sectionList(["shopping", "reminders"])));
    renderAt(ONBOARDING);
    await screen.findByRole("button", { name: cardName("Lembretes") });

    card("Lembretes").focus();
    await userEvent.keyboard("{Enter}");
    card("Compras").focus();
    await userEvent.keyboard(" ");
    await userEvent.click(card("IA"));
    await userEvent.click(card("IA"));
    expect(card("Compras").getAttribute("aria-pressed")).toBe("true");
    expect(card("IA").getAttribute("aria-pressed")).toBe("false");
    expect(screen.getByText("2 seções selecionadas")).toBeDefined();
    api.on(SESSION, json(200, signedIn));
    api.on(LIST, json(200, sectionList(["shopping", "reminders"])));
    await userEvent.click(screen.getByRole("button", { name: "Concluir" }));

    expect(await heading("Olá, Ana Beatriz!")).toBeDefined();
    expect(address()).toBe("/");
    const call = api.last("PUT", "/api/v1/sections/");
    expect(call?.body).toEqual({ enabled: ["shopping", "reminders"] });
    expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
    expect(menu()).toEqual(["Início", "Compras", "Lembretes", "Configurações"]);
  });

  it("aceita concluir sem escolher nada", async () => {
    const api = onboarding();
    api.on(SAVE, json(200, sectionList()));
    renderAt(ONBOARDING);

    await screen.findByRole("button", { name: cardName("Compras") });
    expect(screen.getByText("Nenhuma seção selecionada")).toBeDefined();
    api.on(SESSION, json(200, signedIn));
    api.on(LIST, json(200, sectionList()));
    await userEvent.click(screen.getByRole("button", { name: "Concluir" }));

    expect(await screen.findByRole("heading", { name: "Nenhuma seção ativa" })).toBeDefined();
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({ enabled: [] });
  });

  it("mostra o erro do envio e mantém a escolha", async () => {
    const api = onboarding();
    api.on(SAVE, refusal(500, "server_error", "Erro interno."));
    renderAt(ONBOARDING);
    await userEvent.click(await screen.findByRole("button", { name: cardName("Senhas") }));

    await userEvent.click(screen.getByRole("button", { name: "Concluir" }));

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    expect(card("Senhas").getAttribute("aria-pressed")).toBe("true");
    expect(address()).toBe(ONBOARDING);
  });

  it("se o catálogo não carregar, permite tentar de novo", async () => {
    const api = fakeApi({
      [SESSION]: json(200, pending),
      [LIST]: refusal(500, "server_error", "Erro interno."),
    });
    renderAt(ONBOARDING);
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    expect(screen.queryByRole("button", { name: "Concluir" })).toBeNull();

    api.on(LIST, json(200, sectionList([], false)));
    await userEvent.click(retry);

    expect(await screen.findByRole("button", { name: cardName("Compras") })).toBeDefined();
  });

  it("permite sair", async () => {
    const api = onboarding();
    api.on("POST /api/v1/auth/logout/", () => new Response(null, { status: 204 }));
    renderAt(ONBOARDING);

    await userEvent.click(await screen.findByRole("button", { name: "Sair" }));

    expect(await heading("Entrar")).toBeDefined();
  });

  it("quem já concluiu é levado ao Início", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt(ONBOARDING);

    await waitFor(() => {
      expect(address()).toBe("/");
    });
  });
});

describe("guarda do onboarding (CA-03.1)", () => {
  it.each([
    "/",
    "/compras",
    "/senhas",
    "/configuracoes",
    "/configuracoes/perfil",
    "/configuracoes/secoes",
    "/configuracoes/seguranca",
  ])("%s leva à escolha das seções", async (path) => {
    fakeApi({ [SESSION]: json(200, pending), [LIST]: json(200, sectionList([], false)) });
    renderAt(path);

    expect(await heading("Escolha suas seções")).toBeDefined();
    expect(address()).toBe(ONBOARDING);
  });
});

describe("sidebar (RF03.6)", () => {
  it("mostra Início, as ativas na ordem do catálogo com ícone e Configurações", async () => {
    fakeApi({
      [SESSION]: json(200, signedIn),
      [LIST]: json(200, sectionList(["reminders", "todos", "shopping"])),
    });
    renderAt("/");

    await screen.findByRole("link", { name: "Lembretes", hidden: true });

    expect(menu()).toEqual(["Início", "Compras", "Lista de tarefas", "Lembretes", "Configurações"]);
    const link = screen.getByRole("link", { name: "Compras", hidden: true });
    expect(link.getAttribute("href")).toBe("/compras");
    expect(link.querySelector("svg")).not.toBeNull();
  });

  it("enquanto o catálogo não chega, só Início e Configurações", async () => {
    fakeApi({ [SESSION]: json(200, signedIn), [LIST]: json(200, sectionList(["todos"])) });
    renderAt("/");

    await heading(/Olá/);

    expect(menu()).toEqual(["Início", "Configurações"]);
    // E o Início não afirma que não há seções antes de saber.
    expect(screen.queryByRole("heading", { name: "Nenhuma seção ativa" })).toBeNull();
    await screen.findByRole("link", { name: "Lista de tarefas", hidden: true });
  });

  it("um ícone desconhecido cai num genérico e é registrado", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => undefined);

    expect(sectionIcon("cart")).toBe("cart");
    expect(sectionIcon("foguete")).toBe("info");
    expect(sectionIcon("toString")).toBe("info");

    expect(warn).toHaveBeenCalledWith(expect.stringContaining("foguete"));
  });
});

describe("rota de seção (CA-03.4)", () => {
  const notice = (label: string) => `A seção ${label} está desativada. Ative-a para acessar.`;

  it("ativa: mostra o provisório com o rótulo do catálogo", async () => {
    fakeApi({ [SESSION]: json(200, signedIn), [LIST]: json(200, sectionList(["vault"])) });
    renderAt("/senhas");

    expect(await heading("Senhas")).toBeDefined();
    expect(screen.getByText("Esta seção chega em uma próxima etapa.")).toBeDefined();
  });

  it.each(["/senhas", "/senhas/3"])("%s inativa leva a Seções com a mensagem", async (path) => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt(path);

    await waitFor(() => {
      expect(address()).toBe("/configuracoes/secoes?desativada=vault");
    });
    const message = await screen.findByText(notice("Senhas"));
    expect(message.closest("[role=alert]")).not.toBeNull();
  });

  it("a mensagem vale para quem chega pelo endereço e some ao ativar", async () => {
    const api = fakeApi({
      [SESSION]: json(200, signedIn),
      [SAVE]: json(200, sectionList(["vault"])),
    });
    renderAt("/configuracoes/secoes?desativada=vault");
    expect(await screen.findByText(notice("Senhas"))).toBeDefined();

    await userEvent.click(screen.getByRole("switch", { name: "Senhas" }));

    await waitFor(() => {
      expect(screen.queryByText(notice("Senhas"))).toBeNull();
    });
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({ enabled: ["vault"] });
  });

  it("um valor qualquer no endereço não vira mensagem", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt("/configuracoes/secoes?desativada=%3Cb%3E");

    await screen.findByRole("switch", { name: "Compras" });

    expect(screen.queryByText(/está desativada/)).toBeNull();
  });

  it("indisponível responde como página inexistente", async () => {
    const body = sectionList(ALL_KEYS);
    fakeApi({
      [SESSION]: json(200, signedIn),
      [LIST]: json(200, {
        ...body,
        sections: body.sections.map((item) =>
          item.key === "ai" ? { ...item, available: false, enabled: false } : item,
        ),
      }),
    });
    renderAt("/ia");

    expect(await heading("Página não encontrada")).toBeDefined();
  });

  it("se o catálogo falhar, não decide que está desativada", async () => {
    const api = fakeApi({
      [SESSION]: json(200, signedIn),
      [LIST]: refusal(500, "server_error", "Erro interno."),
    });
    renderAt("/tarefas");
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    expect(address()).toBe("/tarefas");

    api.on(LIST, json(200, sectionList(["todos"])));
    await userEvent.click(retry);

    expect(await heading("Lista de tarefas")).toBeDefined();
  });
});

describe("Início (RF06)", () => {
  it("sem seção ativa: saudação, código, ilustração e convite (CA-06.2)", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    const { container } = renderAt("/");

    expect(await heading("Olá, Ana Beatriz!")).toBeDefined();
    expect(screen.getByText("Código SIGP07")).toBeDefined();
    expect(await screen.findByRole("heading", { name: "Nenhuma seção ativa" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    const invite = screen.getByRole("link", { name: "Ativar seções" });
    expect(invite.getAttribute("href")).toBe("/configuracoes/secoes");
  });

  it("com seção ativa: só a saudação e o código", async () => {
    fakeApi({ [SESSION]: json(200, signedIn), [LIST]: json(200, sectionList(["todos"])) });
    renderAt("/");

    await screen.findByRole("link", { name: "Lista de tarefas", hidden: true });

    expect(screen.getByText("Código SIGP07")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhuma seção ativa" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Ativar seções" })).toBeNull();
  });

  it("se o catálogo falhar, avisa e permite tentar de novo", async () => {
    const api = fakeApi({
      [SESSION]: json(200, signedIn),
      [LIST]: refusal(500, "server_error", "Erro interno."),
    });
    renderAt("/");
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    expect(screen.queryByRole("heading", { name: "Nenhuma seção ativa" })).toBeNull();

    api.on(LIST, json(200, sectionList()));
    await userEvent.click(retry);

    expect(await screen.findByRole("heading", { name: "Nenhuma seção ativa" })).toBeDefined();
  });
});

describe("RequireOnboarding", () => {
  it("com a escolha feita, deixa a rota passar", () => {
    const session: SessionApi = {
      session: {
        status: "authenticated",
        user: { name: "Ana", code: "SIGP07" },
        account: {
          consentRequired: false,
          hasPassword: true,
          reauthRecent: false,
          showCode: false,
          onboardingCompleted: true,
        },
      },
      signIn: vi.fn(),
      signOut: vi.fn(),
      expire: vi.fn(),
      refresh: vi.fn(),
    };

    render(
      <SessionContext value={session}>
        <MemoryRouter>
          <Routes>
            <Route element={<RequireOnboarding />}>
              <Route path="/" element={<p>tela do app</p>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </SessionContext>,
    );

    expect(screen.getByText("tela do app")).toBeDefined();
  });
});
