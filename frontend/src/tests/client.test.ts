import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, createApiClient } from "../lib/api/client";

// Formato igual ao gerado pelo openapi-typescript.
interface FakePaths {
  "/api/v1/notes/": {
    get: {
      parameters: { query?: { page?: number }; path?: never };
      responses: { 200: { content: { "application/json": { count: number } } } };
    };
    post: {
      requestBody: { content: { "application/json": { title: string } } };
      responses: { 201: { content: { "application/json": { id: number } } } };
    };
    put?: never;
  };
  "/api/v1/notes/{id}/": {
    delete: {
      parameters: { path: { id: number } };
      responses: { 204: { content?: never } };
    };
    get?: never;
  };
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const fetchMock = vi.fn<typeof fetch>();
const onUnauthorized = vi.fn();
const client = createApiClient<FakePaths>({ fetch: fetchMock, onUnauthorized });

function lastCall(): { url: string; init: RequestInit; headers: Headers } {
  const [url, init = {}] = fetchMock.mock.calls.at(-1) ?? [];
  return { url: url as string, init, headers: new Headers(init.headers) };
}

async function failure(promise: Promise<unknown>): Promise<ApiError> {
  const error: unknown = await promise.then(
    () => undefined,
    (reason: unknown) => reason,
  );
  expect(error).toBeInstanceOf(ApiError);
  return error as ApiError;
}

describe("cliente da API", () => {
  beforeEach(() => {
    fetchMock.mockReset();
    onUnauthorized.mockReset();
    document.cookie = "csrftoken=abc123";
  });

  it("lê com o cookie de sessão, sem cabeçalho CSRF, e codifica a query", async () => {
    fetchMock.mockResolvedValue(json(200, { count: 2 }));

    const body = await client.get("/api/v1/notes/", { query: { page: 2 } });

    expect(body.count).toBe(2);
    expect(lastCall().url).toBe("/api/v1/notes/?page=2");
    expect(lastCall().init.method).toBe("GET");
    expect(lastCall().init.credentials).toBe("same-origin");
    expect(lastCall().headers.get("X-CSRFToken")).toBeNull();
  });

  it("envia o token CSRF e o corpo JSON na escrita", async () => {
    fetchMock.mockResolvedValue(json(201, { id: 1 }));

    await client.post("/api/v1/notes/", { body: { title: "leite" } });

    expect(lastCall().headers.get("X-CSRFToken")).toBe("abc123");
    expect(lastCall().headers.get("Content-Type")).toBe("application/json");
    expect(lastCall().init.body).toBe('{"title":"leite"}');
  });

  it("deixa o navegador definir o Content-Type de um FormData", async () => {
    fetchMock.mockResolvedValue(json(201, { id: 1 }));
    const form = new FormData();

    await client.post("/api/v1/notes/", { body: form });

    expect(lastCall().init.body).toBe(form);
    expect(lastCall().headers.get("Content-Type")).toBeNull();
  });

  it("preenche os parâmetros de caminho e aceita resposta 204", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));

    await expect(client.delete("/api/v1/notes/{id}/", { path: { id: 7 } })).resolves.toBe(
      undefined,
    );
    expect(lastCall().url).toBe("/api/v1/notes/7/");
  });

  it("recusa chamada sem um parâmetro de caminho", async () => {
    await expect(client.delete("/api/v1/notes/{id}/")).rejects.toThrow("id");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("converte o envelope de erro em ApiError", async () => {
    fetchMock.mockResolvedValue(
      json(400, {
        code: "validation_error",
        detail: "Verifique os campos informados.",
        fields: { title: ["Este campo é obrigatório."] },
      }),
    );

    const error = await failure(client.post("/api/v1/notes/", { body: { title: "" } }));

    expect(error).toMatchObject({
      status: 400,
      code: "validation_error",
      message: "Verifique os campos informados.",
      fields: { title: ["Este campo é obrigatório."] },
    });
    expect(onUnauthorized).not.toHaveBeenCalled();
  });

  it("avisa o app quando a API responde 401", async () => {
    fetchMock.mockResolvedValue(json(401, { code: "not_authenticated", detail: "x", fields: {} }));

    const error = await failure(client.get("/api/v1/notes/"));

    expect(error.status).toBe(401);
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("não trata 403 como sessão encerrada", async () => {
    fetchMock.mockResolvedValue(json(403, { code: "csrf_failed", detail: "x", fields: {} }));

    await failure(client.get("/api/v1/notes/"));

    expect(onUnauthorized).not.toHaveBeenCalled();
  });

  it("não expõe detalhes técnicos de uma resposta fora do formato", async () => {
    fetchMock.mockResolvedValue(new Response("<h1>Bad Gateway</h1>", { status: 502 }));

    const error = await failure(client.get("/api/v1/notes/"));

    expect(error.code).toBe("unexpected_error");
    expect(error.message).not.toContain("Bad Gateway");
  });

  it("trata uma resposta 200 que não é JSON como erro inesperado", async () => {
    fetchMock.mockResolvedValue(new Response("<!doctype html>", { status: 200 }));

    const error = await failure(client.get("/api/v1/notes/"));

    expect(error).toMatchObject({ status: 200, code: "unexpected_error" });
  });

  it("informa falha de rede em português", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));

    const error = await failure(client.get("/api/v1/notes/"));

    expect(error).toMatchObject({ status: 0, code: "network_error" });
    expect(error.message).toContain("conexão");
  });

  it("repassa o cancelamento sem transformar em erro de rede", async () => {
    const abort = new DOMException("cancelado", "AbortError");
    fetchMock.mockRejectedValue(abort);

    await expect(client.get("/api/v1/notes/")).rejects.toBe(abort);
  });

  it("só aceita caminhos e métodos presentes no esquema", () => {
    const typeChecks = () => {
      // @ts-expect-error caminho que não existe no esquema
      void client.get("/api/v1/nada/");
      // @ts-expect-error o esquema não declara GET neste caminho
      void client.get("/api/v1/notes/{id}/");
    };
    expect(typeChecks).toBeTypeOf("function");
  });
});
