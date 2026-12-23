/* Os dois envelopes de erro que chegam pelas rotas do allauth. */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, setUnauthorizedHandler } from "../lib/api";
import { listProviderAccounts, unlinkProviderAccount } from "../lib/api/allauth";

const account = { uid: "108", display: "ana@gmail.com", provider: { id: "google", name: "G" } };
const onUnauthorized = vi.fn();
let forget: () => void;

function respond(status: number, body: string): void {
  vi.stubGlobal("fetch", () =>
    Promise.resolve(
      new Response(body, { status, headers: { "Content-Type": "application/json" } }),
    ),
  );
}

async function failure(promise: Promise<unknown>): Promise<ApiError> {
  const error: unknown = await promise.then(
    () => undefined,
    (reason: unknown) => reason,
  );
  expect(error).toBeInstanceOf(ApiError);
  return error as ApiError;
}

describe("contas vinculadas (allauth headless)", () => {
  beforeEach(() => {
    onUnauthorized.mockReset();
    forget = setUnauthorizedHandler(onUnauthorized);
  });

  afterEach(() => {
    forget();
  });

  it("entende o envelope do projeto (falha de CSRF)", async () => {
    const detail = "Falha na verificação de segurança (CSRF).";
    respond(403, JSON.stringify({ code: "csrf_failed", detail, fields: {} }));

    const error = await failure(unlinkProviderAccount(account));

    expect(error).toMatchObject({ status: 403, code: "csrf_failed", message: detail, fields: {} });
    expect(onUnauthorized).not.toHaveBeenCalled();
  });

  it("entende o envelope do allauth, sem repetir o texto em inglês", async () => {
    const errors = [{ code: "no_password", message: "Technical text." }];
    respond(400, JSON.stringify({ status: 400, errors }));

    const error = await failure(unlinkProviderAccount(account));

    expect(error).toMatchObject({ status: 400, code: "no_password", message: "" });
  });

  it.each([
    ["do allauth", { status: 401 }, "unexpected_error"],
    ["do projeto", { code: "not_authenticated", detail: "x", fields: {} }, "not_authenticated"],
  ])("avisa que a sessão acabou no 401 %s", async (_, body, code) => {
    respond(401, JSON.stringify(body));

    const error = await failure(listProviderAccounts());

    expect(error.code).toBe(code);
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("trata uma resposta que não é JSON", async () => {
    respond(500, "<html>");

    const error = await failure(listProviderAccounts());

    expect(error).toMatchObject({ status: 500, code: "unexpected_error" });
  });
});
