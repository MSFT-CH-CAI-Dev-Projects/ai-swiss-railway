import { expect, test } from "@playwright/test";
import { messages, themes } from "../../src/messages";
import { text } from "../../src/uc-001/text";
import { checkScreen, chooseLanguage } from "./helpers";
import {
  canon, compare, crewRow, evidence, golden, mockApi, openDemo, reviewStatus, segment, sheetA, ui, type Recorded,
} from "./uc-001-mock";

for (const lang of ["de", "fr", "it", "en"] as const) {
  for (const theme of themes) {
    test(`${lang} ${theme}: the Infrastructure walk of case A`, async ({ page }, info) => {
      const t = text[lang];
      const { calls, rejected } = await mockApi(page);
      await openDemo(page, lang, theme);
      const view = ui(page);

      await expect(page.locator("header")).toHaveAttribute("data-perspective", "infrastructure");
      await expect(page.getByText(messages[lang].unreviewed)).toBeVisible();
      await expect(view.locator(".beats [aria-current=step]")).toContainText(t.frame.beats.normal);
      await expect(view.locator(".clock time")).toHaveText("13.01.2027 13:57");
      await expect(view.getByRole("button", { name: t.frame.modes.replay })).toHaveAttribute("aria-pressed", "true");
      await expect(view.getByRole("heading", { name: t.crews.heading })).toHaveCount(0);
      await expect(reviewStatus(page)).toHaveText(t.vision.pending);
      await checkScreen(page, info, "start");

      await compare(page, t);
      const vision = calls.find((call) => call.path.endsWith("/vision"));
      expect(vision?.body).toEqual({
        caseId: "A", mode: "replay", fixtureVersion: sheetA.fixtureVersion, events: [],
        language: lang, perspective: "infrastructure", liveCalls: 0,
      });
      await expect(view.locator(".verdict")).toHaveText(t.vision.verdict.discrepancies);
      await expect(view.locator(".beats [aria-current=step]")).toContainText(t.frame.beats.conflict);
      await expect(view.locator(".evidence-id")).toHaveText(["O1", "O2", "O3", "O4", "O5"]);
      await expect(evidence(page, "O1")).toContainText(
        t.vision.field(t.alarm.fields.overheadLineContact!, t.alarm.values.notEvaluated!));
      await expect(evidence(page, "O3")).toContainText(`${t.vision.noField} · ${t.vision.region}`);
      await expect(evidence(page, "O4")).toContainText(t.vision.noEvidence);
      await expect(evidence(page, "O5")).toContainText(t.vision.noEvidence);
      await expect(view.locator(".record [data-cited] .chip")).toHaveText([t.alarm.cited("O2"), t.alarm.cited("O1")]);

      await evidence(page, "O1").click();
      await expect(evidence(page, "O1")).toHaveAttribute("aria-pressed", "true");
      await expect(view.locator(".record [data-selected] dt")).toHaveText(t.alarm.fields.overheadLineContact!);
      await expect(view.locator(".snapshot svg rect")).toHaveAttribute("width", "400");
      await expect(view.getByText(t.vision.showing("O1"))).toBeAttached();
      await checkScreen(page, info, "vision");
      await evidence(page, "O4").click();
      await expect(view.locator(".snapshot svg")).toHaveCount(0);
      await expect(view.locator(".record [data-selected]")).toHaveCount(0);

      await expect(crewRow(page, "FO-FB-1")).toContainText(t.crews.suggested("1"));
      await expect(crewRow(page, "FO-FB-2")).toContainText(t.crews.rest);
      await crewRow(page, "FO-FB-1").getByRole("button", { name: t.crews.contact }).click();
      await expect(crewRow(page, "FO-FB-1")).toContainText(t.crews.contacted("14:02"));
      await expect(reviewStatus(page)).toHaveText(t.vision.used("14:02"));
      await expect(view.getByText(t.vision.errors.visionLocked!)).toHaveCount(0);
      await crewRow(page, "FL-BR-1").getByRole("button", { name: t.crews.contact }).click();
      await expect(crewRow(page, "FL-BR-1")).toContainText(t.crews.contacted("14:02"));

      await view.getByRole("button", { name: t.closure.decide(segment) }).click();
      await expect(view.getByText(t.closure.untilFurther)).toBeVisible();
      await expect(reviewStatus(page)).toHaveText(t.vision.reviewed("14:05"));
      const first = view.getByRole("article", { name: t.packages.draft("PKG-0117-1", "1") });
      await expect(first.getByText(t.packages.noForecast)).toBeVisible();
      await first.getByRole("button", { name: t.packages.approve }).click();
      await expect(view.locator(".approved summary")).toContainText(["PKG-0117-1"]);

      await view.getByRole("button", { name: t.report.enter("FR-0113-01") }).click();
      await expect(view.locator("blockquote[lang=de]")).toHaveText("Fichte liegt auf der Fahrleitung, Gleis frei.");
      await expect(view.getByText(t.report.original)).toBeVisible();
      await expect(view.locator(".panel ul.plain li").first())
        .toHaveText(`O1${t.observation.objectOnOverheadLine(t.objects.tree)}${t.report.colon}${t.report.status.confirmed}`);
      await expect(evidence(page, "O1").locator(".chip")).toHaveText(t.vision.onSite.confirmed);
      await expect(evidence(page, "O2").locator(".chip")).toHaveText(t.vision.onSite.resolved);
      const second = view.getByRole("article", { name: t.packages.draft("PKG-0117-2", "2") });
      await expect(second.locator("dt .chip")).toHaveText([t.packages.changed, t.packages.changed, t.packages.changed]);
      await checkScreen(page, info, "report");

      await second.getByRole("button", { name: t.packages.approve }).click();
      await expect(view.getByRole("article")).toHaveCount(0);
      await expect(view.locator(".approved summary")).toContainText(["PKG-0117-2", "PKG-0117-1"]);
      expect(rejected).toEqual([]);
      const last = calls.filter((call) => call.path.endsWith("/state")).at(-1)?.body?.events;
      expect(canon(last)).toBe(canon(golden.walk.package2!.events));
    });
  }
}

test("1920 wide: the case A comparison in English, GREEN", async ({ page }, info) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await mockApi(page);
  await openDemo(page, "en", "green");
  await compare(page, text.en);
  await evidence(page, "O2").click();
  await expect(ui(page).locator(".record [data-selected] dt")).toHaveText(text.en.alarm.fields.gaugeIntrusion!);
  await checkScreen(page, info, "vision-1920");
});

test("source links, keyboard selection and going back to normal operation", async ({ page }) => {
  const t = text.de;
  const { calls } = await mockApi(page);
  await openDemo(page);
  const view = ui(page);
  await view.getByRole("button", { name: t.vision.run }).focus();
  await page.keyboard.press("Enter");
  await expect(evidence(page, "O1")).toBeVisible();
  await evidence(page, "O1").focus();
  await page.keyboard.press("Space");
  await expect(evidence(page, "O1")).toHaveAttribute("aria-pressed", "true");
  expect(await evidence(page, "O1").evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe("none");
  await page.keyboard.press("Tab");
  await expect(evidence(page, "O2")).toBeFocused();
  await page.keyboard.press("Space");
  await expect(evidence(page, "O1")).toHaveAttribute("aria-pressed", "false");
  await expect(evidence(page, "O2")).toHaveAttribute("aria-pressed", "true");

  await view.locator(".sources").getByRole("button", { name: t.vision.sources.record }).click();
  await expect(page.locator(":focus")).toContainText(t.alarm.record);
  await view.getByRole("button", { name: t.vision.toClosure }).click();
  await expect(page.locator(":focus")).toContainText(t.closure.heading);

  await crewRow(page, "FO-FB-1").getByRole("button", { name: t.crews.contact }).focus();
  await page.keyboard.press("Enter");
  await expect(crewRow(page, "FO-FB-1")).toContainText(t.crews.contacted("14:02"));
  await expect(page.locator(":focus")).toHaveAttribute("aria-labelledby", /.+/);
  await expect(page.locator(":focus h2")).toHaveText(t.crews.heading);
  await page.keyboard.press("Tab");
  await expect(crewRow(page, "FL-BR-1").getByRole("button", { name: t.crews.contact })).toBeFocused();
  const back = view.locator(".beats").getByRole("button");
  await expect(back).toHaveCount(1);
  await expect(back).toHaveAccessibleName(new RegExp(`^${t.frame.beats.normal}\\s*${t.frame.back}$`));
  await back.click();
  await expect(view.getByRole("button", { name: t.vision.run })).toBeVisible();
  await expect(view.locator(".beats")).toBeFocused();
  await expect(view.getByRole("heading", { name: t.crews.heading })).toHaveCount(0);
  await expect(reviewStatus(page)).toHaveText(t.vision.pending);
  expect(calls.at(-1)?.body?.events).toEqual([]);
});

test("switching perspective or language keeps the incident and makes no request", async ({ page }) => {
  const { calls } = await mockApi(page);
  await openDemo(page);
  await compare(page, text.de);
  await crewRow(page, "FO-FB-1").getByRole("button", { name: text.de.crews.contact }).click();
  await expect(crewRow(page, "FO-FB-1")).toContainText(text.de.crews.contacted("14:02"));
  await evidence(page, "O1").click();
  const before = calls.length;

  const switches = page.getByRole("group", { name: messages.de.perspective }).getByRole("button");
  await switches.last().click();
  await expect(page.locator("header")).toHaveAttribute("data-perspective", "transport");
  await expect(ui(page).getByRole("heading", { name: text.de.transport.heading })).toBeVisible();
  await expect(ui(page).locator(".clock time")).toHaveText("13.01.2027 14:02");
  await switches.first().click();
  await chooseLanguage(page, "fr");
  await expect(crewRow(page, "FO-FB-1")).toContainText(text.fr.crews.contacted("14:02"));
  await expect(evidence(page, "O1")).toHaveAttribute("aria-pressed", "true");
  await expect(ui(page).locator(".verdict")).toHaveText(text.fr.vision.verdict.discrepancies);
  expect(calls.slice(before).filter((call) => !call.path.endsWith("/snapshot"))).toEqual([]);
});

test("case C: the AI cannot tell, a skill stays uncovered and nothing is preset", async ({ page }) => {
  const t = text.de;
  const { rejected } = await mockApi(page);
  await openDemo(page);
  await ui(page).getByRole("button", { name: "C", exact: true }).click();
  await expect(ui(page).getByRole("heading", { name: t.alarm.heading(golden.sheets.C!.alert.detector) })).toBeVisible();
  await expect(ui(page).locator(".clock time")).toHaveText("18.01.2027 02:14");
  await compare(page, t);
  await expect(ui(page).locator(".verdict")).toHaveText(t.vision.verdict.cannotTell);
  await expect(ui(page).getByText(t.crews.uncovered(t.skills.trackClearance))).toBeVisible();
  await expect(ui(page).getByRole("button", { name: t.crews.contact })).toHaveCount(0);
  const roles = golden.sheets.C!.roles;
  const person = (id: string) => roles.find((r) => r.id === id)!.person;
  await expect(ui(page).getByText(t.closure.none(person("trainController"), person("onCallCoordinator")))).toBeVisible();
  await expect(ui(page).getByRole("button", { name: t.vision.toClosure })).toHaveCount(0);
  await expect(ui(page).getByRole("heading", { name: t.packages.heading })).toHaveCount(0);
  expect(rejected).toEqual([]);
});

test("case D: no discrepancy visible and no crew needed", async ({ page }) => {
  const t = text.de;
  await mockApi(page);
  await openDemo(page);
  await ui(page).getByRole("button", { name: "D", exact: true }).click();
  await expect(ui(page).locator(".clock time")).toHaveText("20.01.2027 10:23");
  await compare(page, t);
  await expect(ui(page).locator(".verdict")).toHaveText(t.vision.verdict.noDiscrepancyVisible);
  await expect(ui(page).getByText(t.vision.noObservations)).toBeVisible();
  await expect(ui(page).getByText(t.crews.noneNeeded)).toBeVisible();
});

test("presenters start in Replay; Replay without a recording says so and keeps the comparison available", async ({ page }) => {
  const t = text.de;
  const { calls } = await mockApi(page, {
    vision: (body) => body.mode === "replay"
      ? { status: 404, json: { code: "notRecorded" } } : { status: 200, json: golden.vision.A },
  });
  await openDemo(page);
  await expect(ui(page).getByRole("button", { name: t.frame.modes.replay })).toHaveAttribute("aria-pressed", "true");
  await expect(ui(page).locator(".note[data-mode=replay]")).toHaveText(t.frame.modeNote.replay);
  await ui(page).getByRole("button", { name: t.frame.modes.offline }).click();
  await expect.poll(() => calls.filter((call) => call.path.endsWith("/state")).at(-1)?.body?.mode).toBe("offline");
  await ui(page).getByRole("button", { name: t.frame.modes.replay }).click();
  await expect.poll(() => calls.filter((call) => call.path.endsWith("/state")).at(-1)?.body?.mode).toBe("replay");
  await ui(page).getByRole("button", { name: t.vision.run }).click();
  await expect(ui(page).getByRole("alert")).toHaveText(t.vision.errors.notRecorded!);
  await expect(ui(page).getByRole("button", { name: t.vision.run })).toBeEnabled();
});

test("a failed load offers a retry", async ({ page }) => {
  await mockApi(page, { sheetFailures: 1 });
  await page.goto("/tests/browser/index.html");
  await page.getByRole("listitem").filter({ has: page.getByRole("button") }).first().getByRole("button").click();
  await expect(ui(page).getByRole("alert")).toContainText(text.de.errors.other);
  await ui(page).getByRole("button", { name: text.de.errors.retry }).click();
  await expect(ui(page).getByRole("heading", { name: text.de.alarm.heading(sheetA.alert.detector) })).toBeVisible();
});

test("the train controller confirms a path change after the dispatch sign-off", async ({ page }) => {
  const t = text.de;
  const { signedOff, confirmed, end } = golden.scripted as Record<string, Recorded>;
  let finished = false;
  const expected = { ...confirmed!.events.at(-1)!, seq: 1 };
  await mockApi(page, {
    states: (body) => {
      if (body.events.length === 0) return finished ? end!.state : signedOff!.state;
      expect(body.events).toEqual([expected]);
      return confirmed!.state;
    },
  });
  await openDemo(page);
  const rows = ui(page).getByRole("heading", { name: t.confirm.heading }).locator("xpath=..").locator(".rows > li");
  await expect(rows).toHaveCount(3);
  const path = rows.filter({ hasText: "RE 3490" });
  await expect(rows.filter({ hasText: "BT-P-1432" })).toContainText(t.confirm.waiting(
    `${sheetA.roles.find((r) => r.id === "resourceDispatcher")!.person}, ${t.roles.resourceDispatcher}`));
  await path.getByRole("button", { name: t.confirm.confirm }).click();
  await expect(path).toContainText(t.confirm.confirmed("14:09"));

  finished = true;
  await ui(page).getByRole("button", { name: t.frame.reset }).click();
  await expect(ui(page).getByText(t.confirm.released("BT-G-1638"))).toBeVisible();
  await expect(ui(page).locator(".approved summary")).toHaveCount(2);
  await expect(ui(page).getByRole("button", { name: t.confirm.confirm })).toHaveCount(0);
});
