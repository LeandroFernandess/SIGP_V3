/* Configurações → Foto e tema (RF04, CA-04.3, CA-04.4) e o avatar na casca. */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  address,
  anonymous,
  fakeApi,
  heading,
  json,
  profile,
  refusal,
  renderAt,
  signedIn,
  USER,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const LOGIN = "POST /api/v1/auth/login/";
const ME = "GET /api/v1/me/";
const PATCH = "PATCH /api/v1/me/";
const UPLOAD = "POST /api/v1/me/avatar/";
const REMOVE = "DELETE /api/v1/me/avatar/";
const PATH = "/configuracoes/foto-e-tema";
const PHOTO = "/api/v1/me/avatar/?v=abc";

const withPhoto = (url: string | null) => ({ ...signedIn, user: { ...USER, avatar_url: url } });
const png = (name = "foto.png", size = 10) =>
  new File([new Uint8Array(size)], name, { type: "image/png" });

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
  document.documentElement.dataset.theme = "light";
  URL.createObjectURL = vi.fn(() => "blob:teste/1");
  URL.revokeObjectURL = vi.fn();
});

const panel = () => within(screen.getByRole("tabpanel"));
/** O avatar do rodapé da sidebar (a imagem ao lado do nome é decorativa). */
const sidebarAvatar = () => document.querySelector("#menu-lateral .rounded-full");
const chooser = () => screen.findByLabelText<HTMLInputElement>(/^(Escolher|Trocar) foto$/);
const choose = async (file: File) =>
  userEvent.upload(await chooser(), file, { applyAccept: false });
const button = (name: string) => screen.getByRole("button", { name });
const theme = () => document.documentElement.dataset.theme;
const themeSwitch = () => screen.findByRole("switch", { name: "Tema escuro" });

function desktop() {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("1024"),
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}

describe(PATH, () => {
  it("chega pelas Configurações, com o código e o rótulo da guia", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt("/configuracoes");

    await userEvent.click(await screen.findByRole("link", { name: /^Foto e tema/ }));

    await heading("Foto e tema");
    expect(address()).toBe(PATH);
    expect(panel().getByText("Código SIGP07")).toBeDefined();
  });

  describe("foto", () => {
    it("sem foto, mostra as iniciais e não oferece remover", async () => {
      fakeApi({ [SESSION]: json(200, signedIn) });
      renderAt(PATH);

      await chooser();

      expect(panel().getByRole("img", { name: "Ana Beatriz" }).tagName).toBe("svg");
      expect(screen.queryByRole("button", { name: "Remover foto" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Salvar foto" })).toBeNull();
    });

    it("envia a foto escolhida e a mostra na página e na sidebar (CA-04.1)", async () => {
      desktop();
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [UPLOAD]: json(200, { ...profile, avatar_url: PHOTO }),
      });
      renderAt(PATH);
      const file = png("minha.png");
      await choose(file);
      api.on(SESSION, json(200, withPhoto(PHOTO)));

      await userEvent.click(button("Salvar foto"));

      expect(await screen.findByText("Foto atualizada.")).toBeDefined();
      const call = api.last("POST", "/api/v1/me/avatar/");
      expect(call?.body).toBeInstanceOf(FormData);
      expect((call?.body as FormData).get("avatar")).toStrictEqual(file);
      expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
      expect(call?.headers.get("Content-Type")).toBeNull();
      expect(panel().getByRole("img", { name: "Ana Beatriz" }).getAttribute("src")).toBe(PHOTO);
      await waitFor(() => {
        expect(sidebarAvatar()?.getAttribute("src")).toBe(PHOTO);
      });
      expect(screen.queryByRole("button", { name: "Salvar foto" })).toBeNull();
      expect(screen.queryByRole("img", { name: "Prévia da foto escolhida" })).toBeNull();
      expect(document.activeElement).toBe(await chooser());
    });

    it("um arquivo recusado no navegador não chega à API", async () => {
      const api = fakeApi({ [SESSION]: json(200, signedIn) });
      renderAt(PATH);

      await choose(png("grande.png", 2 * 1024 * 1024 + 1));

      expect(screen.getByText("A foto deve ter no máximo 2 MB.")).toBeDefined();
      expect(screen.queryByRole("button", { name: "Salvar foto" })).toBeNull();
      expect(api.calls.some((call) => call.method === "POST")).toBe(false);
    });

    it("mostra a recusa do servidor no campo (CA-04.2)", async () => {
      fakeApi({
        [SESSION]: json(200, signedIn),
        [UPLOAD]: refusal(400, "validation_error", "Verifique os campos informados.", {
          avatar: ["O conteúdo do arquivo não é um PNG válido."],
        }),
      });
      renderAt(PATH);
      await choose(png("texto.png"));

      await userEvent.click(button("Salvar foto"));

      expect(await screen.findByText(/não é um PNG válido/)).toBeDefined();
      expect((await chooser()).getAttribute("aria-invalid")).toBe("true");
      expect(document.activeElement).toBe(await chooser());
      expect(screen.queryByText("Foto atualizada.")).toBeNull();

      await choose(png("outra.png"));
      expect(screen.queryByText(/não é um PNG válido/)).toBeNull();
    });

    it("mostra o erro geral, como o envio grande demais", async () => {
      fakeApi({
        [SESSION]: json(200, signedIn),
        [UPLOAD]: refusal(413, "request_too_large", "O envio é grande demais."),
      });
      renderAt(PATH);
      await choose(png());

      await userEvent.click(button("Salvar foto"));

      expect(await screen.findByText("O envio é grande demais.")).toBeDefined();
    });

    it("remove depois de confirmar e volta às iniciais (CA-04.3)", async () => {
      desktop();
      const api = fakeApi({
        [SESSION]: json(200, withPhoto(PHOTO)),
        [ME]: json(200, { ...profile, avatar_url: PHOTO }),
        [REMOVE]: json(200, profile),
      });
      renderAt(PATH);
      await screen.findByRole("button", { name: "Remover foto" });
      expect(await chooser()).toBeDefined();
      expect(screen.getByLabelText("Trocar foto")).toBeDefined();

      await userEvent.click(button("Remover foto"));
      const dialog = screen.getByRole("dialog", { name: "Remover a foto?" });
      expect(api.last("DELETE", "/api/v1/me/avatar/")).toBeUndefined();
      await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
      expect(screen.queryByRole("dialog", { name: "Remover a foto?" })).toBeNull();

      api.on(SESSION, json(200, signedIn));
      await userEvent.click(button("Remover foto"));
      await userEvent.click(
        within(screen.getByRole("dialog")).getByRole("button", { name: "Remover" }),
      );

      expect(await screen.findByText("Foto removida.")).toBeDefined();
      expect(panel().getByRole("img", { name: "Ana Beatriz" }).tagName).toBe("svg");
      await waitFor(() => {
        expect(sidebarAvatar()?.tagName).toBe("svg");
      });
      expect(screen.queryByRole("button", { name: "Remover foto" })).toBeNull();
      expect(document.activeElement).toBe(await chooser());
    });

    it("se a remoção falhar, a foto continua e o erro aparece", async () => {
      fakeApi({
        [SESSION]: json(200, withPhoto(PHOTO)),
        [ME]: json(200, { ...profile, avatar_url: PHOTO }),
        [REMOVE]: refusal(500, "server_error", "Erro interno. Tente novamente em instantes."),
      });
      renderAt(PATH);
      await userEvent.click(await screen.findByRole("button", { name: "Remover foto" }));

      await userEvent.click(
        within(screen.getByRole("dialog")).getByRole("button", { name: "Remover" }),
      );

      expect(await screen.findByText(/Erro interno/)).toBeDefined();
      expect(panel().getByRole("img", { name: "Ana Beatriz" }).getAttribute("src")).toBe(PHOTO);
    });

    it("uma foto escolhida e não salva pede confirmação ao fechar a guia", async () => {
      desktop();
      fakeApi({ [SESSION]: json(200, signedIn) });
      renderAt(PATH);
      await choose(png());

      await userEvent.keyboard("{Alt>}w{/Alt}");

      expect(screen.getByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
    });

    it("se o perfil não carregar, oferece tentar de novo", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [ME]: refusal(500, "server_error", "Erro interno."),
      });
      renderAt(PATH);
      await screen.findByText("Não foi possível carregar a sua foto.");
      api.on(ME, json(200, profile));

      await userEvent.click(button("Tentar de novo"));

      expect(await chooser()).toBeDefined();
    });
  });

  describe("tema (CA-04.4)", () => {
    it("aplica na hora, grava no servidor e vale para a topbar e as outras guias", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [PATCH]: json(200, { ...profile, theme: "dark" }),
      });
      renderAt(PATH);

      await userEvent.click(await themeSwitch());

      expect(theme()).toBe("dark");
      await waitFor(() => {
        expect(api.last("PATCH", "/api/v1/me/")?.body).toEqual({ theme: "dark" });
      });
      expect(document.cookie).toContain("sigp_theme=dark");
      expect((await themeSwitch()).getAttribute("aria-checked")).toBe("true");
      expect(button("Usar tema claro")).toBeDefined();
    });

    it("o botão da topbar também grava quando há sessão", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [PATCH]: json(200, { ...profile, theme: "dark" }),
      });
      renderAt("/");

      await userEvent.click(await screen.findByRole("button", { name: "Usar tema escuro" }));

      expect(theme()).toBe("dark");
      await waitFor(() => {
        expect(api.last("PATCH", "/api/v1/me/")?.body).toEqual({ theme: "dark" });
      });
    });

    it("sem sessão, só o cookie muda: nada é enviado", async () => {
      const api = fakeApi();
      renderAt("/entrar");

      await userEvent.click(await screen.findByRole("button", { name: "Usar tema escuro" }));

      expect(theme()).toBe("dark");
      expect(document.cookie).toContain("sigp_theme=dark");
      expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
    });

    it("se a gravação falhar, volta o tema anterior e avisa", async () => {
      fakeApi({
        [SESSION]: json(200, signedIn),
        [PATCH]: refusal(500, "server_error", "Erro interno."),
      });
      renderAt(PATH);

      await userEvent.click(await themeSwitch());

      expect(await screen.findByText(/Não foi possível salvar o tema/)).toBeDefined();
      expect(theme()).toBe("light");
      expect((await themeSwitch()).getAttribute("aria-checked")).toBe("false");
      expect(document.cookie).toContain("sigp_theme=light");
    });

    it("trocas seguidas são enviadas em ordem e a última vale", async () => {
      const api = fakeApi({ [SESSION]: json(200, signedIn) });
      api.on(PATCH, (call) => json(200, { ...profile, ...(call.body as { theme: string }) })());
      renderAt(PATH);
      const toggle = await themeSwitch();

      await userEvent.click(toggle);
      await userEvent.click(toggle);
      await userEvent.click(toggle);

      await waitFor(() => {
        expect(api.calls.filter((call) => call.method === "PATCH")).toHaveLength(3);
      });
      expect(api.calls.filter((call) => call.method === "PATCH").map((call) => call.body)).toEqual([
        { theme: "dark" },
        { theme: "light" },
        { theme: "dark" },
      ]);
      expect(theme()).toBe("dark");
    });

    it("várias trocas que falham voltam ao tema que o servidor tem", async () => {
      fakeApi({
        [SESSION]: json(200, signedIn),
        [PATCH]: refusal(500, "server_error", "Erro interno."),
      });
      renderAt(PATH);
      const toggle = await themeSwitch();

      await userEvent.click(toggle);
      await userEvent.click(toggle);
      await userEvent.click(toggle);

      await waitFor(() => {
        expect(theme()).toBe("light");
      });
      expect(toggle.getAttribute("aria-checked")).toBe("false");
    });

    it("o tema da conta é aplicado ao abrir o app", async () => {
      fakeApi({ [SESSION]: json(200, { ...signedIn, user: { ...USER, theme: "dark" } }) });

      renderAt("/");

      await heading(/^Olá/);
      expect(theme()).toBe("dark");
    });

    it("o tema da conta é aplicado logo depois do login, sem recarregar", async () => {
      fakeApi({ [LOGIN]: json(200, { ...signedIn, user: { ...USER, theme: "dark" } }) });
      renderAt("/entrar");
      await heading("Entrar");
      expect(theme()).toBe("light");

      await userEvent.type(screen.getByLabelText(/^Usuário/), "SIGP07");
      await userEvent.type(screen.getByLabelText(/^Senha/), "senha bem longa");
      await userEvent.click(button("Entrar"));

      await heading(/^Olá/);
      expect(theme()).toBe("dark");
    });

    it("depois de sair, o tema continua o mesmo na tela de login", async () => {
      fakeApi({
        [SESSION]: json(200, { ...signedIn, user: { ...USER, theme: "dark" } }),
        "POST /api/v1/auth/logout/": () => new Response(null, { status: 204 }),
      });
      renderAt("/");
      await heading(/^Olá/);
      desktop();

      await userEvent.click(await screen.findByRole("button", { name: "Abrir menu" }));
      await userEvent.click(screen.getByRole("button", { name: "Sair" }));

      await heading("Entrar");
      expect(theme()).toBe("dark");
    });
  });
});

describe("avatar na casca e no Perfil (CA-04.3)", () => {
  it.each([
    ["com foto, a imagem", PHOTO, "img"],
    ["sem foto, as iniciais em SVG", null, "svg"],
  ])("%s", async (_, url, tag) => {
    desktop();
    fakeApi({
      [SESSION]: json(200, withPhoto(url)),
      [ME]: json(200, { ...profile, avatar_url: url }),
    });
    renderAt("/configuracoes/perfil");

    await screen.findByLabelText(/^Nome completo/);

    const avatar = panel().getByRole("img", { name: "Ana Beatriz" });
    expect(avatar.tagName.toLowerCase()).toBe(tag);
    expect(sidebarAvatar()?.tagName.toLowerCase()).toBe(tag);
    expect(panel().getByRole("link", { name: /foto/i }).getAttribute("href")).toBe(PATH);
  });

  it("se a foto não carregar, mostra as iniciais; uma foto nova é tentada de novo", async () => {
    const api = fakeApi({
      [SESSION]: json(200, withPhoto(PHOTO)),
      [ME]: json(200, { ...profile, avatar_url: PHOTO }),
      [UPLOAD]: json(200, { ...profile, avatar_url: "/api/v1/me/avatar/?v=novo" }),
    });
    renderAt(PATH);
    await chooser();
    const image = panel().getByRole("img", { name: "Ana Beatriz" });

    image.dispatchEvent(new Event("error"));

    await waitFor(() => {
      expect(panel().getByRole("img", { name: "Ana Beatriz" }).tagName).toBe("svg");
    });
    api.on(SESSION, json(200, withPhoto("/api/v1/me/avatar/?v=novo")));
    await choose(png());
    await userEvent.click(button("Salvar foto"));
    await screen.findByText("Foto atualizada.");
    expect(panel().getByRole("img", { name: "Ana Beatriz" }).getAttribute("src")).toContain("novo");
  });

  it("sem sessão não há avatar nem pedido de foto", async () => {
    const api = fakeApi({ [SESSION]: json(200, anonymous) });
    renderAt("/entrar");

    await heading("Entrar");

    expect(api.calls.map((call) => call.path)).not.toContain("/api/v1/me/");
  });
});
