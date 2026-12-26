/*
 * Moeda e datas em pt-BR com `Intl` (PRD RNF06 e CA-RNF.4): `R$ 1.234,56` e
 * `dd/mm/aaaa`. Instantes são lidos no fuso de São Paulo, o do sistema.
 */

const TIME_ZONE = "America/Sao_Paulo";

/** O que mostrar quando não há valor (nunca `NaN` nem `Invalid Date`). */
const EMPTY = "—";

const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/;

/** Um dia que existe no calendário: mês de 1 a 12 e dia dentro do mês (bissexto incluso). */
const isCalendarDay = (year: number, month: number, day: number): boolean => {
  if (month < 1 || month > 12 || day < 1) return false;
  const date = new Date(Date.UTC(year, month - 1, day));
  return (
    date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  );
};

const DATE: Intl.DateTimeFormatOptions = {
  timeZone: TIME_ZONE,
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
};

const DECIMAL = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const KILOBYTE = 1024;
const MEGABYTE = KILOBYTE * KILOBYTE;

const SIZE = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });

/** Tamanho de arquivo em KB ou MB: `1572864` → `1,5 MB`. Menos de 1 KB conta como 1 KB. */
export function fileSize(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes) || bytes < 0) return EMPTY;
  const kilobytes = bytes === 0 ? 0 : Math.max(1, Math.round(bytes / KILOBYTE));
  // O arredondamento pode chegar a 1024 KB, que se escreve como 1 MB.
  return bytes >= MEGABYTE || kilobytes >= KILOBYTE
    ? `${SIZE.format(bytes / MEGABYTE)} MB`
    : `${SIZE.format(kilobytes)} KB`;
}

/** `"1248.73"` → `R$ 1.248,73`. */
export function money(value: string | number | null | undefined, currency = "BRL"): string {
  const blank = value === null || value === undefined || String(value).trim() === "";
  const number = Number(value);
  if (blank || !Number.isFinite(number)) return EMPTY;
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: currency || "BRL",
  }).format(number === 0 ? 0 : number);
}

/** `"2026-12-24"` → `24/12/2026`. Sem `Date`: um dia não tem fuso. */
export function day(value: string | null | undefined): string {
  const parts = DATE_ONLY.exec(value ?? "");
  if (!parts) return EMPTY;
  const valid = isCalendarDay(Number(parts[1]), Number(parts[2]), Number(parts[3]));
  return valid ? `${parts[3]}/${parts[2]}/${parts[1]}` : EMPTY;
}

const instantIn = (value: string | null | undefined, options: Intl.DateTimeFormatOptions) => {
  const text = value ?? "";
  // Sem hora, a data é o próprio dia: interpretada como UTC, voltaria um dia em São Paulo.
  if (DATE_ONLY.test(text)) return day(text);
  const parts = /^(\d{4})-(\d{2})-(\d{2})/.exec(text);
  if (!parts || !isCalendarDay(Number(parts[1]), Number(parts[2]), Number(parts[3]))) return EMPTY;
  const instant = new Date(text);
  return Number.isNaN(instant.getTime()) ? EMPTY : instant.toLocaleString("pt-BR", options);
};

/** Um instante da API como o dia em São Paulo: `24/12/2026`. */
export const date = (value: string | null | undefined) => instantIn(value, DATE);

/** Um instante da API como data e hora de São Paulo: `24/12/2026, 09:30`. */
export const moment = (value: string | null | undefined) =>
  instantIn(value, { ...DATE, hour: "2-digit", minute: "2-digit" });

/** Milhar com ponto em grupos de três (ou sem ponto) e até duas casas depois da vírgula. */
const TYPED = /^(-?)(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?$/;

/**
 * O preço digitado em pt-BR como o texto decimal da API: `"1.234,56"` → `"1234.56"`.
 *
 * Um ponto só vale como separador de milhar: `"12.50"` é recusado, em vez de virar
 * `1250` ou `12.50` por adivinhação. O sinal passa adiante; quem recusa o negativo
 * é a API.
 *
 * @returns o decimal com duas casas, `null` para campo vazio e `undefined` para o
 *   que não é um valor
 */
export function parseMoney(text: string): string | null | undefined {
  if (text.trim() === "") return null;
  const match = TYPED.exec(text.trim().replace(/^r\$\s*/i, ""));
  if (!match) return undefined;
  const [, sign = "", whole = "", cents = ""] = match;
  const digits = whole.replaceAll(".", "").replace(/^0+(?=\d)/, "");
  const decimal = `${digits}.${cents.padEnd(2, "0")}`;
  // "-0,00" é zero, não um valor negativo.
  return sign && !/^0+\.0+$/.test(decimal) ? `-${decimal}` : decimal;
}

/** O decimal da API como o texto do campo: `"1234.50"` → `"1.234,50"`; nulo é vazio. */
export function moneyInput(value: string | null | undefined): string {
  if (!value) return "";
  const number = Number(value);
  if (!Number.isFinite(number)) return "";
  return DECIMAL.format(number === 0 ? 0 : number);
}

/** Hoje em São Paulo, no formato de um campo de data: `"2026-12-25"`. */
export function today(): string {
  const parts = new Intl.DateTimeFormat("pt-BR", {
    timeZone: TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((item) => item.type === type)?.value ?? "";
  return `${part("year")}-${part("month")}-${part("day")}`;
}

/** `"5.14"` → `5,14%`. */
export function percent(value: string | null | undefined): string {
  const number = Number(value);
  if (!value || !Number.isFinite(number)) return EMPTY;
  return `${DECIMAL.format(number === 0 ? 0 : number)}%`;
}

const QUANTITY = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 8 });

/** Quantidades e cotas, sem zeros sobrando: `"0.01051400"` → `0,010514`. */
export function quantity(value: string | null | undefined): string {
  const number = Number(value);
  if (!value || !Number.isFinite(number)) return EMPTY;
  return QUANTITY.format(number === 0 ? 0 : number);
}
