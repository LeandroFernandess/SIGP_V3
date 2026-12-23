const NAMED_COLORS = "white|black|red|green|blue|gray|grey|yellow|orange|brown|purple|pink";
const COLOR_PROPERTIES =
  "color|background(?:-color)?|border(?:-[a-z]+)?|outline(?:-color)?|box-shadow|text-shadow|fill|stroke";

const PATTERNS = [
  /#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/g,
  /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(/gi,
  // Cor nomeada em atributo de SVG.
  /\b(?:fill|stroke|stop-color)="(?!currentColor"|none"|transparent"|inherit"|var\(|url\()[^"{]*"/g,
  // Cor nomeada em declaração CSS, inclusive em atalhos (ex.: `border`).
  new RegExp(`\\b(?:${COLOR_PROPERTIES})\\s*:[^;{}"']*\\b(?:${NAMED_COLORS})\\b`, "gi"),
];

/**
 * Lista as cores escritas diretamente num código-fonte (PRD §12.3).
 *
 * @param source - conteúdo do arquivo
 */
export function findLiteralColors(source: string): string[] {
  return PATTERNS.flatMap((pattern) => source.match(pattern) ?? []);
}
