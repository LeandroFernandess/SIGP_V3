import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/** CA-RNF.5: nenhuma violação grave ou crítica na tela atual. */
export async function expectAccessible(page: Page): Promise<void> {
  const { violations } = await new AxeBuilder({ page }).analyze();

  expect(violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
}

/** A tela não pode ter rolagem horizontal. */
export async function expectNoOverflow(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );

  expect(overflow).toBeLessThanOrEqual(0);
}
