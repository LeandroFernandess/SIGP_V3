/*
 * Tela Renda mensal (RF09): salário em pt-BR indo como texto decimal (CA-09.1),
 * valor recusado pela API (CA-09.2), alteração (CA-09.3) e estado vazio em SVG.
 */
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  EMPTY_SALARY,
  fakeApi,
  heading,
  json,
  refusal,
  renderAt,
  salary,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const SALARY = "GET /api/v1/income/salary/";
const SAVE = "PUT /api/v1/income/salary/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, current: unknown = EMPTY_SALARY) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["income"])),
    [SALARY]: json(200, current),
    ...routes,
  });
  const view = renderAt("/renda");
  return { api, ...view };
}

const salaryField = () => screen.findByLabelText(/^Salário mensal/);
const save = async () => userEvent.click(screen.getByRole("button", { name: "Salvar" }));

describe("Renda mensal", () => {
  it("sem salário: estado vazio em SVG, título e o campo para digitar", async () => {
    const { container } = start();

    expect(await heading("Renda mensal")).toBeDefined();
    expect(await screen.findByRole("heading", { name: "Nenhum salário cadastrado" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(document.title).toBe("Renda mensal — SIGP");
    await waitFor(() => {
      expect(document.activeElement).toBe(screen.getByLabelText(/^Salário mensal/));
    });
    expect(screen.queryByRole("button", { name: "Alterar salário" })).toBeNull();
    // Sem salário não há o que cancelar: o formulário é a própria tela.
    expect(screen.queryByRole("button", { name: "Cancelar" })).toBeNull();
  });

  it("CA-09.1: 4.250,50 vai como 4250.50 e a tela mostra R$ 4.250,50", async () => {
    const { api } = start({ [SAVE]: json(200, salary("4250.50")) });
    await salaryField();
    await userEvent.type(await salaryField(), "4.250,50");
    api.on(SALARY, json(200, salary("4250.50")));

    await save();

    expect(await screen.findByText("Salário salvo.")).toBeDefined();
    expect(api.last("PUT", "/api/v1/income/salary/")?.body).toEqual({ amount: "4250.50" });
    expect(api.last("PUT", "/api/v1/income/salary/")?.headers.get("X-CSRFToken")).toBe("abc123");
    expect(await screen.findByText("R$ 4.250,50")).toBeDefined();
    expect(screen.getByText("Atualizado em 20/12/2026, 12:00")).toBeDefined();
    expect(document.activeElement).toBe(
      await screen.findByRole("button", { name: "Alterar salário" }),
    );
  });

  it("sem valor: o campo vazio e o que não é valor não chamam a API", async () => {
    const { api } = start();
    await salaryField();

    await save();
    expect(await screen.findByText("Informe o salário mensal.")).toBeDefined();

    await userEvent.type(await salaryField(), "12.50");
    await save();

    expect(await screen.findByText("Informe um valor como 4.250,50.")).toBeDefined();
    const field = await salaryField();
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(field);
    expect(api.calls.some((call) => call.method === "PUT")).toBe(false);
  });

  it("o negativo vai à API e a recusa aparece no campo (CA-09.2)", async () => {
    const message = "Informe um valor maior que zero.";
    const { api } = start({
      [SAVE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        amount: [message],
      }),
    });
    await userEvent.type(await salaryField(), "-10");

    await save();

    expect(await screen.findByText(message)).toBeDefined();
    expect(api.last("PUT", "/api/v1/income/salary/")?.body).toEqual({ amount: "-10.00" });
    const field = await salaryField();
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(field);
  });

  it("ao sair do campo, o valor aparece formatado", async () => {
    start();
    await userEvent.type(await salaryField(), "4250");

    await userEvent.tab();

    expect(((await salaryField()) as HTMLInputElement).value).toBe("4.250,00");
  });

  it("com salário: mostra o valor e a data; alterar envia o novo valor", async () => {
    const { api } = start({}, salary("4250.50"));

    expect(await screen.findByText("R$ 4.250,50")).toBeDefined();
    expect(screen.getByText("Atualizado em 20/12/2026, 12:00")).toBeDefined();
    expect(screen.queryByRole("textbox", { name: /Salário mensal/ })).toBeNull();

    await userEvent.click(await screen.findByRole("button", { name: "Alterar salário" }));
    expect(await screen.findByRole("heading", { name: "Alterar salário" })).toBeDefined();
    expect(((await salaryField()) as HTMLInputElement).value).toBe("4.250,50");
    await userEvent.clear(await salaryField());
    await userEvent.type(await salaryField(), "5.000,00");
    api.on(SALARY, json(200, salary("5000.00")));
    api.on(SAVE, json(200, salary("5000.00")));

    await save();

    expect(await screen.findByText("Salário salvo.")).toBeDefined();
    expect(api.last("PUT", "/api/v1/income/salary/")?.body).toEqual({ amount: "5000.00" });
    expect(await screen.findByText("R$ 5.000,00")).toBeDefined();
    expect(screen.queryByRole("form")).toBeNull();
  });

  it("salvar sem mudar nada só fecha o formulário, sem PUT", async () => {
    const { api } = start({}, salary("4250.50"));
    await userEvent.click(await screen.findByRole("button", { name: "Alterar salário" }));
    await salaryField();

    await save();

    await waitFor(() => {
      expect(screen.queryByRole("form")).toBeNull();
    });
    expect(api.calls.some((call) => call.method === "PUT")).toBe(false);
    expect(document.activeElement).toBe(
      await screen.findByRole("button", { name: "Alterar salário" }),
    );
  });

  it("cancelar fecha o formulário sem enviar e devolve o foco", async () => {
    const { api } = start({}, salary("4250.50"));
    await userEvent.click(await screen.findByRole("button", { name: "Alterar salário" }));
    await userEvent.type(await salaryField(), "0");

    await userEvent.click(screen.getByRole("button", { name: "Cancelar" }));

    await waitFor(() => {
      expect(screen.queryByRole("form")).toBeNull();
    });
    expect(api.calls.some((call) => call.method === "PUT")).toBe(false);
    expect(document.activeElement).toBe(
      await screen.findByRole("button", { name: "Alterar salário" }),
    );
  });

  it("se a carga falhar, permite tentar de novo", async () => {
    const { api } = start({ [SALARY]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(SALARY, json(200, EMPTY_SALARY));
    await userEvent.click(retry);

    expect(await salaryField()).toBeDefined();
  });
});
