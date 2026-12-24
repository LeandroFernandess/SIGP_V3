import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig, devices } from "@playwright/test";

// Com E2E_BASE_URL os testes rodam contra uma stack já no ar (ex.: Docker Compose).
const externalBaseUrl = process.env.E2E_BASE_URL;
const fromHere = (path: string) => fileURLToPath(new URL(path, import.meta.url));
const python = process.env.E2E_PYTHON ?? fromHere("../.venv/bin/python");

// O `testserver` cria um banco descartável: as contas dos testes não entram no banco de
// desenvolvimento, onde cada cadastro consumiria um código SIGP. Ele exige uma fixture,
// daí a vazia. Os e-mails vão para
// .mail/, de onde o teste lê o link de recuperação.
const djangoEnv = {
  ...(process.env as Record<string, string>),
  DEBUG: "True",
  TEST_DATABASE_NAME: "test_sigp_e2e",
  EMAIL_BACKEND: "django.core.mail.backends.filebased.EmailBackend",
  EMAIL_FILE_PATH: process.env.E2E_MAIL_DIR ?? fromHere("../.mail"),
  FRONTEND_BASE_URL: "http://127.0.0.1:5173",
  // As fotos dos testes não entram na `media/` do projeto.
  MEDIA_ROOT: join(tmpdir(), "sigp-e2e-media"),
  // Google de mentira: as jornadas J3 não saem para a rede (README).
  GOOGLE_OAUTH_SIMULATED: "true",
};

const viewport = (width: number, height: number) => ({
  ...devices["Desktop Chrome"],
  viewport: { width, height },
});

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: externalBaseUrl ?? "http://127.0.0.1:5173",
    locale: "pt-BR",
    timezoneId: "America/Sao_Paulo",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "mobile-375", use: viewport(375, 812) },
    { name: "tablet-768", use: viewport(768, 1024) },
    { name: "desktop-1280", use: viewport(1280, 800) },
  ],
  webServer: externalBaseUrl
    ? undefined
    : [
        {
          // O build vem antes: a `spa_shell` serve o frontend/dist.
          command: `npm run build && ${python} ${fromHere("../manage.py")} testserver ${fromHere("e2e/empty-fixture.json")} --addrport 127.0.0.1:8000 --noinput`,
          url: "http://127.0.0.1:8000/health/",
          env: djangoEnv,
          reuseExistingServer: false,
        },
        {
          command: "npm run dev",
          url: "http://127.0.0.1:5173",
          reuseExistingServer: false,
        },
      ],
});
