import { fileURLToPath } from "node:url";

import { defineConfig, devices } from "@playwright/test";

// Com E2E_BASE_URL os testes rodam contra uma stack já no ar (ex.: Docker Compose).
const externalBaseUrl = process.env.E2E_BASE_URL;
const fromHere = (path: string) => fileURLToPath(new URL(path, import.meta.url));
const python = process.env.E2E_PYTHON ?? fromHere("../.venv/bin/python");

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
          command: `npm run build && ${python} ${fromHere("../manage.py")} runserver 127.0.0.1:8000 --noreload`,
          url: "http://127.0.0.1:8000/health/",
          reuseExistingServer: false,
        },
        {
          command: "npm run dev",
          url: "http://127.0.0.1:5173",
          reuseExistingServer: false,
        },
      ],
});
