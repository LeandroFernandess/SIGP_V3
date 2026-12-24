import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

import { svgrPlugin } from "./svgr.config.ts";

export default defineConfig(({ command, mode }) => {
  // O .env fica na raiz do repositório. Só o config o lê: nada vai para o bundle.
  const rootDir = fileURLToPath(new URL("..", import.meta.url));
  const env = { ...loadEnv(mode, rootDir, ""), ...process.env };
  const target = env.VITE_PROXY_TARGET || "http://127.0.0.1:8000";
  const adminPath = (env.ADMIN_URL || "admin/").replace(/^\/+|\/+$/g, "");

  // Mesma origem em dev e produção (PRD §14.2): o Vite repassa ao Django.
  const djangoPrefixes = [
    "api",
    "_allauth",
    "accounts",
    // Não existe: assim o Vite responde o 404 do Django, como em produção (PRD §15.4).
    "media",
    "media-protegida",
    adminPath,
    "health",
    "static",
  ];
  const proxy = Object.fromEntries(
    djangoPrefixes.map((prefix) => [`^/${prefix}(/|$)`, { target, changeOrigin: false }]),
  );

  return {
    // No build, o WhiteNoise serve os assets sob /static/.
    base: command === "build" ? "/static/" : "/",
    plugins: [react(), tailwindcss(), svgrPlugin()],
    server: { host: "127.0.0.1", port: 5173, strictPort: true, proxy },
  };
});
