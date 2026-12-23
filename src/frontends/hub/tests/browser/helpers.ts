import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, type TestInfo } from "@playwright/test";
import { messages, type Language, type Theme } from "../../src/messages";

export async function chooseLanguage(page: Page, lang: Language) {
  const button = page.getByRole("button", { name: new RegExp(`^${lang.toUpperCase()} ·`) });
  await button.click();
  await expect(page.locator("html")).toHaveAttribute("lang", lang);
  await expect(button).toHaveAttribute("aria-pressed", "true");
}

export function themeButton(page: Page, lang: Language, theme: Theme) {
  return page.getByRole("group", { name: messages[lang].theme })
    .getByRole("button", { name: messages[lang].themes[theme] });
}

export async function chooseTheme(page: Page, lang: Language, theme: Theme) {
  await themeButton(page, lang, theme).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
  await expect(themeButton(page, lang, theme)).toHaveAttribute("aria-pressed", "true");
}

export async function checkScreen(page: Page, info: TestInfo, name: string) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    window.scrollTo(0, 0);
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true, animations: "disabled" });
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map(({ id, nodes }) => [id, nodes.map((node) => node.target)])).toEqual([]);
}
