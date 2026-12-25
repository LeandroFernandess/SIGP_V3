import { money, percent } from "./format";

/** Um rendimento com o percentual: `R$ 79,67 (3,98%)`. Sem valor, o travessão. */
export function profit(value: string | null, share: string | null, currency = "BRL"): string {
  return value === null ? "—" : `${money(value, currency)} (${percent(share)})`;
}

/** Contrato sem saldo devedor não é contrato quitado (RF24.15). */
export const NO_BALANCE = "sem saldo devedor informado";
