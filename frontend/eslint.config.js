import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import tsdoc from "eslint-plugin-tsdoc";
import { defineConfig, globalIgnores } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

// PRD §12.3: nenhuma cor literal fora de tokens.css (hex, rgb, hsl e afins).
const LITERAL_COLOR =
  "#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\\w-])|\\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch)\\(";
const LITERAL_COLOR_MESSAGE = "Cor literal proibida: use um token de src/styles/tokens.css.";

const RESTRICTED_SYNTAX = [
  // PRD §15.8: HTML cru é proibido.
  {
    selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']",
    message: "dangerouslySetInnerHTML é proibido (XSS).",
  },
  { selector: `Literal[value=/${LITERAL_COLOR}/]`, message: LITERAL_COLOR_MESSAGE },
  { selector: `TemplateElement[value.raw=/${LITERAL_COLOR}/]`, message: LITERAL_COLOR_MESSAGE },
];

export default defineConfig(
  globalIgnores([
    "dist",
    "coverage",
    "test-results",
    "playwright-report",
    "src/lib/api/schema.d.ts",
  ]),
  js.configs.recommended,
  {
    files: ["**/*.{ts,tsx}"],
    extends: [tseslint.configs.strictTypeChecked, reactHooks.configs.flat.recommended],
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    plugins: { tsdoc },
    rules: {
      "tsdoc/syntax": "error",
      "no-restricted-syntax": ["error", ...RESTRICTED_SYNTAX],
      "@typescript-eslint/restrict-template-expressions": ["error", { allowNumber: true }],
    },
  },
  {
    // PRD §12.4: os componentes desenham ícones pelo `Icon`, nunca pelo Lucide direto.
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/icons/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["lucide-react", "lucide-react/*"],
              message: "Use o componente Icon (src/icons).",
            },
          ],
        },
      ],
    },
  },
  {
    // Os testes citam cores para conferir os tokens e a própria regra.
    files: ["src/tests/**", "e2e/**"],
    rules: { "no-restricted-syntax": ["error", RESTRICTED_SYNTAX[0]] },
  },
  { files: ["**/*.js", "**/*.mjs"], languageOptions: { globals: globals.node } },
);
