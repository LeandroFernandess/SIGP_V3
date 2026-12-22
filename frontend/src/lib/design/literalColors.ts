const PATTERNS = [
  /#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/g,
  /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(/g,
  // Cor nomeada em atributo de SVG.
  /\b(?:fill|stroke|stop-color)="(?!currentColor"|none"|transparent"|inherit"|var\(|url\()[^"{]*"/g,
  // Cor nomeada em declaração CSS.
  /\b(?:color|background|background-color|border-color|outline-color):\s*(?:white|black|red|green|blue|gray|grey|yellow|orange|brown|purple|pink)\b/g,
];

/**
 * Lista as cores escritas diretamente num código-fonte (PRD §12.3).
 *
 * @param source - conteúdo do arquivo
 */
export function findLiteralColors(source: string): string[] {
  return PATTERNS.flatMap((pattern) => source.match(pattern) ?? []);
}
