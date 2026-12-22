// @vitest-environment node
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

describe("contrato da API (CA-RNF.8)", () => {
  it("schema.d.ts está atualizado em relação ao schema.yml", () => {
    const frontend = fileURLToPath(new URL("../..", import.meta.url));

    expect(() => execFileSync("npm", ["run", "api:check"], { cwd: frontend })).not.toThrow();
  });
});
