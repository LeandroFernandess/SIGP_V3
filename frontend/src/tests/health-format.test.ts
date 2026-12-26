/* Valores de exames em pt-BR: exibição, digitação e atalhos de período. */
import { describe, expect, it } from "vitest";

import {
  decimal,
  decimalInput,
  decimalPlaces,
  oneYearBefore,
  parseDecimal,
  signedDecimal,
  signedPercent,
} from "../lib/format";

describe("decimal", () => {
  it.each([
    ["92.0000", "92"],
    ["92.5000", "92,5"],
    ["0.8500", "0,85"],
    ["-2.0000", "-2"],
    ["250000.0000", "250.000"],
    ["0.0045", "0,0045"],
    ["0.0000", "0"],
    ["-0.0000", "0"],
  ])("%s vira %s", (value, expected) => {
    expect(decimal(value)).toBe(expected);
  });

  it("arredonda no máximo de casas pedido", () => {
    expect(decimal("101.3333", 2)).toBe("101,33");
  });

  it.each([null, undefined, "", "abc"])("sem número (%s), mostra o traço", (value) => {
    expect(decimal(value)).toBe("—");
  });

  it.each([
    ["92.0000", 0],
    ["5.2000", 1],
    ["0.0045", 4],
    [null, 0],
  ])("conta as casas úteis de %s", (value, places) => {
    expect(decimalPlaces(value)).toBe(places);
  });
});

describe("diferença com sinal (CA-10.6)", () => {
  it.each([
    ["18.0000", "+18"],
    ["-18.5000", "-18,5"],
    ["0.0000", "0"],
  ])("%s vira %s", (value, expected) => {
    expect(signedDecimal(value)).toBe(expected);
  });

  it.each([
    ["19.6", "+19,6%"],
    ["-16.4", "-16,4%"],
    ["18.0", "+18,0%"],
    ["0.0", "0,0%"],
  ])("%s vira %s", (value, expected) => {
    expect(signedPercent(value)).toBe(expected);
  });

  it("sem valor, o traço", () => {
    expect(signedDecimal(null)).toBe("—");
    expect(signedPercent(null)).toBe("—");
  });
});

describe("parseDecimal", () => {
  it.each([
    ["92", "92"],
    [" 92,5 ", "92.5"],
    ["0,85", "0.85"],
    ["0.85", "0.85"],
    ["5.2", "5.2"],
    ["1.234,5", "1234.5"],
    ["1.234.567", "1234567"],
    ["0.850", "0.850"],
    ["-2,5", "-2.5"],
    ["007", "7"],
    ["0,0001", "0.0001"],
    ["9999999999", "9999999999"],
  ])("%s vira %s", (text, expected) => {
    expect(parseDecimal(text)).toBe(expected);
  });

  it("vazio é nulo", () => {
    expect(parseDecimal("  ")).toBeNull();
  });

  it.each([
    "abc",
    "1,2,3",
    "12,",
    ",5",
    "< 0,5",
    "1e5",
    "Infinity",
    "0,00001",
    "12345678901",
    "12.34,5",
  ])("recusa %s", (text) => {
    expect(parseDecimal(text)).toBeUndefined();
  });

  it.each(["1.234", "7.500", "250.000"])(
    "recusa %s: pode ser milhar ou casas decimais, e adivinhar erraria por mil vezes",
    (text) => {
      expect(parseDecimal(text)).toBeUndefined();
    },
  );
});

describe("decimalInput", () => {
  it.each([
    ["92.0000", "92"],
    ["0.8500", "0,85"],
    ["250000.0000", "250000"],
    ["-2.5000", "-2,5"],
    ["1.2340", "1,234"],
    [null, ""],
  ])("%s vira %s no campo", (value, expected) => {
    expect(decimalInput(value)).toBe(expected);
  });

  it.each(["92.0000", "250000.0000", "1.2340", "7.5000", "-0.0001"])(
    "o que o campo mostra para %s volta ao mesmo número",
    (value) => {
      expect(Number(parseDecimal(decimalInput(value)))).toBe(Number(value));
    },
  );
});

describe("oneYearBefore", () => {
  it.each([
    ["2026-12-26", "2025-12-26"],
    ["2028-02-29", "2027-02-28"],
    ["2026-01-01", "2025-01-01"],
  ])("%s vira %s", (from, expected) => {
    expect(oneYearBefore(from)).toBe(expected);
  });
});
