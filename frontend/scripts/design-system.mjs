// Gera design_system/design-system.html (PRD §12.1). Com --check, só confere se
// o arquivo versionado está atualizado.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { createServer } from "vite";

const root = fileURLToPath(new URL("..", import.meta.url));
const output = fileURLToPath(new URL("../../design_system/design-system.html", import.meta.url));
const tokens = fileURLToPath(new URL("../src/styles/tokens.css", import.meta.url));

const server = await createServer({
  root,
  logLevel: "error",
  appType: "custom",
  server: { middlewareMode: true, hmr: false, ws: false },
});
let html;
try {
  const { renderDesignSystem } = await server.ssrLoadModule("/src/design/render.tsx");
  const { default: css } = await server.ssrLoadModule("/src/styles/index.css?inline");
  html = renderDesignSystem(css, readFileSync(tokens, "utf8"));
} finally {
  await server.close();
}

if (process.argv.includes("--check")) {
  if (readFileSync(output, "utf8") !== html) {
    console.error("design-system.html desatualizado: rode npm run design:build.");
    process.exit(1);
  }
  console.log("design-system.html atualizado.");
} else {
  mkdirSync(new URL("../../design_system/", import.meta.url), { recursive: true });
  writeFileSync(output, html);
  console.log(`Gerado: ${output}`);
}
