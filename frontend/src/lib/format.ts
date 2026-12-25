/*
 * Moeda e datas em pt-BR com `Intl` (PRD RNF06 e CA-RNF.4): `R$ 1.234,56` e
 * `dd/mm/aaaa`. Instantes são lidos no fuso de São Paulo, o do sistema.
 */

const TIME_ZONE = "America/Sao_Paulo";

/** O que mostrar quando não há valor (nunca `NaN` nem `Invalid Date`). */
const EMPTY = "—";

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

/** `"1248.73"` → `R$ 1.248,73`. */
export function money(value: string | number | null | undefined, currency = "BRL"): string {
  const blank = value === null || value === undefined || String(value).trim() === "";
  const number = Number(value);
  if (blank || !Number.isFinite(number)) return EMPTY;
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: currency || "BRL",
  }).format(number);
}

/** `"2026-12-24"` → `24/12/2026`. Sem `Date`: um dia não tem fuso. */
export function day(value: string | null | undefined): string {
  const parts = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value ?? "");
  return parts ? `${parts[3]}/${parts[2]}/${parts[1]}` : EMPTY;
}

const instantIn = (value: string | null | undefined, options: Intl.DateTimeFormatOptions) => {
  const instant = new Date(value ?? "");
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
  return `${sign}${digits}.${cents.padEnd(2, "0")}`;
}

/** O decimal da API como o texto do campo: `"1234.50"` → `"1.234,50"`; nulo é vazio. */
export function moneyInput(value: string | null | undefined): string {
  return value ? DECIMAL.format(Number(value)) : "";
}
