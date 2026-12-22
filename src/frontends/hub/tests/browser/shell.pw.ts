import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page, type TestInfo } from "@playwright/test";
import { messages, themes, type Language, type Theme } from "../../src/messages";

const entries = [
  { id: "uc-901", perspectives: ["transport", "infrastructure"] },
  { id: "uc-902", perspectives: ["transport"] },
];

async function chooseLanguage(page: Page, lang: Language) {
  const button = page.getByRole("button", { name: new RegExp(`^${lang.toUpperCase()} ·`) });
  await button.click();
  await expect(page.locator("html")).toHaveAttribute("lang", lang);
  await expect(button).toHaveAttribute("aria-pressed", "true");
}

function themeButton(page: Page, lang: Language, theme: Theme) {
  return page.getByRole("group", { name: messages[lang].theme })
    .getByRole("button", { name: messages[lang].themes[theme] });
}

async function chooseTheme(page: Page, lang: Language, theme: Theme) {
  await themeButton(page, lang, theme).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
  await expect(themeButton(page, lang, theme)).toHaveAttribute("aria-pressed", "true");
}

const token = (page: Page, name: string) => page.evaluate(
  (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim(),
  name,
);

async function checkScreen(page: Page, info: TestInfo, name: string) {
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

const sizes = [{ width: 1366, height: 768 }, { width: 1920, height: 1080 }];
for (const size of sizes) {
  for (const lang of ["de", "fr", "it", "en"] as const) {
    for (const theme of themes) {
      test(`${lang} ${theme} at ${size.width}: catalog states and review`, async ({ page }, info) => {
        await page.setViewportSize(size);
        const t = messages[lang];
        let next = 0;
        await page.route("**/api/demos", (route) => {
          next++;
          if (next === 1) return route.fulfill({ json: [] });
          if (next === 2) return route.fulfill({ status: 503 });
          return route.fulfill({ json: entries });
        });
        await page.goto("/tests/browser/index.html");
        await expect(page.locator("html")).toHaveAttribute("data-theme", "red");
        await expect(page.getByText(messages.de.empty)).toBeVisible();
        await chooseLanguage(page, lang);
        await expect(page.getByRole("group", { name: t.theme }).getByRole("button"))
          .toHaveText([/\bRED\b/, /\bGREEN\b/]);
        await chooseTheme(page, lang, theme);
        await expect(page.getByText(t.synthetic)).toBeVisible();
        await expect(page.getByText(t.independent, { exact: true })).toBeVisible();
        await expect(page.locator("footer")).toHaveText(t.disclaimer);
        await expect(page.getByRole("status")).toContainText(t.emptyHint);
        await expect.poll(() => page.locator(".hero img").evaluate(
          (img: HTMLImageElement) => img.naturalWidth,
        )).toBeGreaterThan(0);
        await checkScreen(page, info, "empty");

        await page.getByRole("button", { name: t.refresh }).click();
        await expect(page.getByRole("alert")).toContainText(t.error);
        await expect(page.getByText(t.empty)).toHaveCount(0);
        await checkScreen(page, info, "error");
        await page.getByRole("button", { name: t.retry }).click();
        const items = page.getByRole("listitem").filter({ has: page.getByRole("button") });
        await expect(items).toHaveCount(2);
        await expect(items.first()).toContainText(t.short.infrastructure);
        await expect(items.first()).toContainText(t.short.transport);
        await expect(items.last()).not.toContainText(t.short.infrastructure);
        await checkScreen(page, info, "catalog");

        await items.first().getByRole("button").click();
        await expect(page).toHaveURL(/\/demos\/uc-901$/);
        await page.getByRole("combobox").selectOption("B");
        await page.getByRole("textbox").fill("Notiz 7");
        const switches = page.getByRole("group", { name: t.perspective }).getByRole("button");
        await expect(switches.first()).toHaveAttribute("aria-pressed", "true");
        await expect(page.locator("header")).toHaveAttribute("data-perspective", "infrastructure");
        await expect(page.getByText(t.unreviewed)).toBeVisible();
        await expect(page.getByText(t.synthetic)).toBeVisible();
        await expect(page.locator("footer")).toHaveText(t.disclaimer);
        await expect(page.getByText("22.12.2026 14:05").first()).toBeVisible();
        await expect(page.getByText("+7 min")).toBeVisible();
        await expect(page.getByText("CHF 1'250.50")).toBeVisible();
        await expect(page.locator(".ai-label")).toHaveText(t.draft);
        await expect(page.locator(".ai-label")).toHaveCSS("color", "rgb(0, 103, 184)");
        await expect(page.locator(".review")).toHaveCSS("border-left-color", "rgb(0, 120, 212)");
        const reviewer = page.locator(".reviewer strong");
        const controller = await reviewer.innerText();
        await checkScreen(page, info, "infrastructure");

        await switches.last().click();
        await expect(switches.last()).toHaveAttribute("aria-pressed", "true");
        await expect.poll(() => switches.last().evaluate((button) => {
          const header = button.closest("header");
          return header && getComputedStyle(header).borderBottomColor === getComputedStyle(button).color;
        })).toBe(true);
        await expect(page.getByRole("combobox")).toHaveValue("B");
        await expect(page.getByRole("textbox")).toHaveValue("Notiz 7");
        await expect(reviewer).not.toHaveText(controller);
        await checkScreen(page, info, "transport");

        await chooseLanguage(page, lang === "en" ? "de" : "en");
        await expect(page.getByRole("combobox")).toHaveValue("B");
        await expect(page.getByRole("textbox")).toHaveValue("Notiz 7");
        await expect(page.locator("header")).toHaveAttribute("data-perspective", "transport");
        await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
        expect(next).toBe(3);
      });
    }
  }
}

test("keyboard theme switching keeps the open case and persists across routes and reload", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({ json: entries }));
  await page.goto("/tests/browser/index.html");
  const t = messages.fr;
  expect(await token(page, "--action")).toBe("#de0611");
  await chooseLanguage(page, "fr");
  const items = page.getByRole("listitem").filter({ has: page.getByRole("button") });
  await items.first().getByRole("button").click();
  await page.getByRole("combobox").selectOption("B");
  await page.getByRole("textbox").fill("Brouillon 12");
  await page.getByRole("group", { name: t.perspective }).getByRole("button").last().click();
  await expect(page.locator("header")).toHaveAttribute("data-perspective", "transport");
  await page.getByRole("button", { name: t.accept }).click();
  const status = page.locator(".review-status");
  await expect(status).toHaveText(t.status.accept);

  await page.getByRole("link", { name: t.brand }).focus();
  await page.keyboard.press("Tab");
  await expect(themeButton(page, "fr", "red")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(themeButton(page, "fr", "green")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "green");
  await expect(themeButton(page, "fr", "green")).toBeFocused();
  expect(await token(page, "--action")).toBe("#082c9c");
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Space");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "red");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Space");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "green");

  await expect(page).toHaveURL(/\/demos\/uc-901$/);
  await expect(page.locator("html")).toHaveAttribute("lang", "fr");
  await expect(page.locator("header")).toHaveAttribute("data-perspective", "transport");
  await expect(page.getByRole("combobox")).toHaveValue("B");
  await expect(page.getByRole("textbox")).toHaveValue("Brouillon 12");
  await expect(status).toHaveText(t.status.accept);
  await expect(page.getByText(t.synthetic)).toBeVisible();

  await page.getByRole("button", { name: t.home }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "green");
  await items.last().getByRole("button").click();
  await expect(page).toHaveURL(/\/demos\/uc-902$/);
  await expect(themeButton(page, "fr", "green")).toHaveAttribute("aria-pressed", "true");

  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "green");
  await expect(page.locator("html")).toHaveAttribute("lang", "fr");
  await expect(themeButton(page, "fr", "green")).toHaveAttribute("aria-pressed", "true");
  expect(await token(page, "--signature")).toBe("#9fdd0e");
});

test("keyboard navigation, review actions, history and single perspective", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({ json: entries }));
  await page.goto("/tests/browser/index.html");
  const t = messages.de;
  const items = page.getByRole("listitem").filter({ has: page.getByRole("button") });
  await expect(items).toHaveCount(2);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: t.skip })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: t.cta })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(items.first().getByRole("button")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("combobox")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("textbox")).toBeFocused();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Weiche 12: Endlage fehlt, Gleis 2 gesperrt.")).toBeVisible();
  const status = page.locator(".review-status");
  await expect(status).toHaveText(t.status.pending);
  for (const action of ["accept", "edit", "reject"] as const) {
    await page.keyboard.press("Tab");
    await page.keyboard.press("Space");
    await expect(status).toHaveText(t.status[action]);
    await expect(page.getByRole("button", { name: t[action] })).toHaveAttribute("aria-pressed", "true");
  }
  await page.goBack();
  await items.last().getByRole("button").click();
  await expect(page.locator(".indicator")).toContainText(t.transport);
  await expect(page.getByText("Redaktorin Kundeninformation")).toBeVisible();
  await expect(page.getByRole("group", { name: t.perspective })).toHaveCount(0);
  await expect(page.getByText(t.unreviewed)).toHaveCount(0);
  await page.getByRole("button", { name: t.home }).click();
  await expect(items).toHaveCount(2);
});

test("an obsolete stored theme is replaced with the default colour mode", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("hub.theme", "unknown"));
  await page.route("**/api/demos", (route) => route.fulfill({ json: [] }));
  await page.goto("/tests/browser/index.html");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "red");
  await expect(themeButton(page, "de", "red")).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => localStorage.getItem("hub.theme"))).toBe("red");
});

test("denied access is not an empty catalog", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({ status: 403 }));
  await page.goto("/");
  await expect(page.getByText(messages.de.forbidden)).toBeVisible();
  await expect(page.getByText(messages.de.empty)).toHaveCount(0);
});

test("expired session navigates to sign-in instead of rendering a login response", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({ status: 401 }));
  await page.route("**/.auth/login/**", (route) => route.fulfill({ body: "Sign in" }));
  await page.goto("/");
  await expect(page).toHaveURL(/\/\.auth\/login\/aad\?/);
});

test("a platform login redirect starts a new sign-in instead of retrying the catalog", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({
    status: 302, headers: { Location: "/.auth/login/aad" },
  }));
  await page.route("**/.auth/login/**", (route) => route.fulfill({ body: "Sign in" }));
  await page.goto("/");
  await expect(page).toHaveURL(/\/\.auth\/login\/aad\?/);
});

test("the production registry never publishes test workspaces or unmapped entries", async ({ page }) => {
  await page.route("**/api/demos", (route) => route.fulfill({ json: entries }));
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText(messages.de.error);
  await expect(page.getByRole("listitem").filter({ has: page.getByRole("button") })).toHaveCount(0);
});
