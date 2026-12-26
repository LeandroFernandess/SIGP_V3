/* Escala e eixos do gráfico de um marcador, calculados sem medir o SVG. */
import { decimal } from "../../lib/format";

/** Altura do desenho; a largura acompanha o espaço na tela (1 unidade = 1 px). */
export const CHART_HEIGHT = 240;
const MARGIN = { right: 16, top: 12, bottom: 28 };
/** Margem esquerda: a mínima e a largura aproximada de um dígito do rótulo. */
const MIN_LEFT = 48;
const CHAR_WIDTH = 7;
/** Abaixo disso o eixo x mostra só a primeira e a última data. */
const ROOM_FOR_MIDDLE = 480;
/** Distância mínima entre dois rótulos de data. */
const LABEL_GAP = 90;
const DAY = 86_400_000;

interface Sample {
  collected_on: string;
  value: string;
}

/** O rótulo de uma marca do eixo y. */
export const tickLabel = (tick: number) => decimal(String(tick), 10);

const dayNumber = (date: string) => Date.parse(`${date}T00:00:00Z`) / DAY;

/** Tira o ruído do ponto flutuante (0,30000000000000004). */
const clean = (value: number) => Math.round(value * 1e10) / 1e10;

/** O menor passo "redondo" (1, 2, 2,5 ou 5 × 10ⁿ) que não fica abaixo de `raw`. */
function niceStep(raw: number): number {
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const factor = [1, 2, 2.5, 5].find((item) => item * magnitude >= raw) ?? 10;
  return factor * magnitude;
}

/** O domínio dos valores e da faixa, com folga; o que não é negativo não desce de zero. */
function valueDomain(values: readonly number[]): [number, number] {
  const low = Math.min(...values);
  const high = Math.max(...values);
  const pad = (high - low) * 0.1 || Math.abs(high) * 0.1 || 1;
  return [low >= 0 ? Math.max(0, low - pad) : low - pad, high + pad];
}

/** Onde cada coisa vai no desenho. */
export function trendScale(
  points: readonly Sample[],
  referenceMin: string | null,
  referenceMax: string | null,
  width: number,
) {
  const dates = [...new Set(points.map((point) => point.collected_on))].sort();
  const first = dayNumber(dates[0] ?? "1970-01-01");
  const span = dayNumber(dates.at(-1) ?? "1970-01-01") - first;
  const references = [referenceMin, referenceMax].filter((value) => value !== null);
  const domain = valueDomain([...points.map((point) => point.value), ...references].map(Number));
  const [low, high] = domain;

  const step = niceStep((high - low) / 4);
  const yTicks: number[] = [];
  for (let index = Math.ceil(clean(low / step)); clean(index * step) <= high; index += 1) {
    yTicks.push(clean(index * step));
  }
  const longest = Math.max(...yTicks.map((tick) => tickLabel(tick).length));
  const plot = {
    left: Math.max(MIN_LEFT, longest * CHAR_WIDTH + 12),
    right: width - MARGIN.right,
    top: MARGIN.top,
    bottom: CHART_HEIGHT - MARGIN.bottom,
  };

  const x = (date: string) =>
    span === 0
      ? (plot.left + plot.right) / 2
      : plot.left + ((dayNumber(date) - first) / span) * (plot.right - plot.left);
  const y = (value: number) =>
    plot.top + ((high - value) / (high - low)) * (plot.bottom - plot.top);

  const ends = dates.length > 1 ? [dates[0], dates.at(-1)] : dates;
  const middle = dates[Math.floor((dates.length - 1) / 2)];
  const fits =
    width >= ROOM_FOR_MIDDLE &&
    middle !== undefined &&
    !ends.includes(middle) &&
    ends.every((end) => end !== undefined && Math.abs(x(end) - x(middle)) >= LABEL_GAP);
  const xTicks = (fits ? [ends[0], middle, ends[1]] : ends) as string[];

  const band =
    referenceMin !== null && referenceMax !== null
      ? { y: y(Number(referenceMax)), height: y(Number(referenceMin)) - y(Number(referenceMax)) }
      : undefined;

  return { width, height: CHART_HEIGHT, plot, domain, x, y, yTicks, xTicks, band };
}
