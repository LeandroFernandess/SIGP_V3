import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

import { svgrPlugin } from "./svgr.config.ts";

export default defineConfig({
  plugins: [react(), svgrPlugin()],
  test: {
    environment: "jsdom",
    include: ["src/tests/**/*.test.{ts,tsx}"],
    setupFiles: ["src/tests/setup.ts"],
    restoreMocks: true,
    unstubGlobals: true,
    coverage: {
      provider: "v8",
      include: ["src/lib/**/*.{ts,tsx}", "src/features/**/*.{ts,tsx}"],
      exclude: ["src/lib/api/schema.d.ts"],
      thresholds: { statements: 80, branches: 80, functions: 80, lines: 80 },
    },
  },
});
