import { expect, test, type Page } from "@playwright/test";
import { messages, themes, type Language } from "../../src/messages";
import { text } from "../../src/uc-001/text";
import { checkScreen, chooseLanguage } from "./helpers";
import { canon, compare, crewRow, golden, mockApi, openDemo, segment, sheetA, ui } from "./uc-001-mock";

const { transport, walk, scripted } = golden;
const person = (role: string) => sheetA.roles.find((r) => r.id === role)!.person;
const who = (lang: Language, role: keyof typeof text.de.roles) => `${person(role)}, ${text[lang].roles[role]}`;
const station = (id: string) => sheetA.stations.find((s) => s.id === id)!.name;

const bundle = (page: Page, id: string) => ui(page).locator(`#uc001-bundle-${id.replace(/[^A-Za-z0-9-]/g, "")}`);
const card = (page: Page, id: string) =>
  ui(page).locator("article.card", { has: page.locator("h3 .code").getByText(id, { exact: true }) });
const agent = (page: Page) => ui(page).locator(".agent");

async function view(page: Page, lang: Language, perspective: "infrastructure" | "transport") {
  const switches = page.getByRole("group", { name: messages[lang].perspective }).getByRole("button");
  await (perspective === "infrastructure" ? switches.first() : switches.last()).click();
  await expect(page.locator("header")).toHaveAttribute("data-perspective", perspective);
}

/** Case A up to the closure, as in the Infrastructure walk but without package approvals. */
async function toClosure(page: Page, lang: Language) {
  const t = text[lang];
  await compare(page, t);
  for (const crew of ["FO-FB-1", "FL-BR-1"]) {
    await crewRow(page, crew).getByRole("button", { name: t.crews.contact }).click();
    await expect(crewRow(page, crew)).toContainText(t.crews.contacted("14:02"));
  }
  await ui(page).getByRole("button", { name: t.closure.decide(segment) }).click();
  await expect(ui(page).getByText(t.closure.untilFurther)).toBeVisible();
}

async function act(page: Page, scope: ReturnType<typeof ui>, name: string) {
  await scope.getByRole("button", { name, exact: true }).click();
  await expect(ui(page).locator("button[aria-busy=true]")).toHaveCount(0);
}

for (const lang of ["de", "fr", "it", "en"] as const) {
  for (const theme of themes) {
    test(`${lang} ${theme}: the Transport walk of case A`, async ({ page }, info) => {
      const t = text[lang];
      const tt = t.transport;
      const { calls, rejected } = await mockApi(page);
      await openDemo(page, lang, theme);
      await toClosure(page, lang);

      await view(page, lang, "transport");
      await expect(ui(page).getByRole("heading", { name: tt.heading })).toBeVisible();
      await expect(ui(page).getByText(tt.waitingForPlan)).toBeVisible();
      await expect(agent(page).locator(".review-status")).toHaveText(tt.agent.pending);
      await expect(agent(page).getByText(messages[lang].decisionSupport)).toBeVisible();
      await checkScreen(page, info, "before-plan");

      await act(page, agent(page), tt.agent.run);
      const request = calls.find((call) => call.path.endsWith("/plan"))?.body;
      expect(request).toMatchObject({
        caseId: "A", mode: "offline", fixtureVersion: sheetA.fixtureVersion,
        language: lang, perspective: "transport", liveCalls: 0, request: "initial",
      });
      expect(canon(request?.events)).toBe(canon(walk.closed!.events));
      await expect(ui(page).locator(".beats [aria-current=step]")).toContainText(t.frame.beats.proposal);
      await expect(ui(page).locator("section.bundle h2")).toHaveText(
        ["B-3415", "B-3412", "B-BUS", "B-47612"].map((id) => tt.bundle.heading(id)));
      await expect(agent(page).locator(".choices > li")).toHaveCount(3);
      await expect(agent(page).locator(".choices")).toContainText(tt.agent.reliefOrder("Corina Item"));
      await expect(agent(page).getByRole("button", { name: tt.agent.run })).toHaveCount(0);
      await expect(ui(page).getByText(tt.plan.held("BT-P-1432, BT-G-1638"))).toBeVisible();
      await expect(ui(page).getByText(tt.plan.preview)).toBeVisible();

      const c5 = card(page, "C5");
      await expect(c5).toContainText(tt.card.relief("Corina Item", "R-03", "14:22"));
      await expect(c5.locator(".checks li[data-result=pass]")).toHaveCount(7);
      await expect(c5.locator(".checks li").first()).toContainText("12 h 20 / 12 h 30");
      await expect(c5.locator(".checks li").nth(3)).toContainText("56 %");
      await expect(c5).toContainText(tt.card.rankLine("1", "2", "1"));
      await expect(c5).toContainText(`R5 ${tt.checks.missing(tt.checks.qualification.route!(tt.checks.qualificationValues.baseTunnel!))}`);
      await expect(c5.locator("dd ul li").filter({ hasText: "Daniel Frei" })).toContainText(tt.checks.state.offDuty);
      const c6 = card(page, "C6");
      await expect(c6.locator(".notice")).toHaveText(tt.card.open);
      await expect(c6).toContainText(`R3 10 h 45${t.report.colon}${tt.checks.result.fail}`);
      await expect(c6.getByRole("button", { name: tt.card.accept })).toHaveCount(0);
      await expect(bundle(page, "B-3415").locator(".reviewer-note")).toContainText(who(lang, "resourceDispatcher"));
      await expect(bundle(page, "B-47612").locator(".reviewer-note")).toContainText(who(lang, "freightDispatcher"));

      const duty = c5.locator("details", { hasText: tt.card.duty("R-03", "Corina Item") });
      await duty.locator("summary").click();
      await expect(duty).toContainText(tt.card.dutyFrame("12:00", "Brunnwil", "20:30", "Brunnwil"));
      await checkScreen(page, info, "plan");

      await act(page, card(page, "C2"), tt.card.accept);
      await expect(card(page, "C2").locator(".chip")).toHaveText(tt.card.acceptedAt("14:08"));
      await act(page, bundle(page, "B-3412"), tt.bundle.signOff("B-3412"));
      await expect(bundle(page, "B-3412")).toContainText(tt.bundle.signedOffAt("14:08"));
      await expect(bundle(page, "B-3412")).toContainText(tt.bundle.needOpen("RE 3490"));

      await view(page, lang, "infrastructure");
      const extra = ui(page).getByRole("heading", { name: t.confirm.heading }).locator("xpath=..")
        .locator(".rows > li").filter({ hasText: "RE 3490" });
      await act(page, extra, t.confirm.confirm);
      await expect(extra).toContainText(t.confirm.confirmed("14:09"));
      await view(page, lang, "transport");
      await expect(bundle(page, "B-3412").locator(".panel-head .chip")).toHaveText(tt.bundle.status.runnable);
      await expect(bundle(page, "B-3412")).toContainText(tt.bundle.needConfirmed("RE 3490"));

      await act(page, card(page, "C1"), tt.card.accept);
      await expect(card(page, "C1").locator(".chip")).toHaveText(tt.card.acceptedAt("14:09"));
      await act(page, card(page, "C5"), tt.card.accept);
      await act(page, bundle(page, "B-3415"), tt.bundle.signOff("B-3415"));
      await expect(bundle(page, "B-3415")).toContainText(tt.bundle.signedOffAt("14:13"));
      await act(page, card(page, "C3"), tt.card.accept);
      await act(page, bundle(page, "B-BUS"), tt.bundle.signOff("B-BUS"));
      await expect(bundle(page, "B-BUS").locator(".panel-head .chip")).toHaveText(tt.bundle.status.runnable);
      await expect(bundle(page, "B-BUS")).toContainText(tt.bundle.noNeeds);
      await expect(agent(page).locator(".review-status")).toHaveText(tt.agent.progress("4", "6"));
      await expect(ui(page).getByRole("button", { name: tt.plan.approve })).toHaveCount(0);
      await expect(ui(page).locator(`#uc001-plan .chip`).first()).toHaveText(tt.plan.status.open);
      await checkScreen(page, info, "signed-off");

      expect(rejected).toEqual([]);
      const last = calls.filter((call) => call.path.endsWith("/state")).at(-1)?.body?.events;
      expect(canon(last)).toBe(canon(transport.signedOffBUS!.events));
    });

    test(`${lang} ${theme}: the approved plan after both alternatives`, async ({ page }, info) => {
      const t = text[lang];
      const tt = t.transport;
      await mockApi(page, { states: (body) => (body.events.length === 0 ? scripted.end!.state : undefined) });
      await openDemo(page, lang, theme);
      await view(page, lang, "transport");

      await expect(ui(page).locator("#uc001-plan .panel-head .chip")).toHaveText(tt.plan.status.approved);
      await expect(ui(page).locator("#uc001-plan .rows .chip")).toHaveText(Array(3).fill(tt.plan.approvedAt("14:19")));
      await expect(agent(page).locator(".review-status")).toHaveText(tt.agent.approved("14:19"));
      await expect(agent(page).getByRole("button", { name: tt.agent.run })).toHaveCount(0);

      const b3415 = bundle(page, "B-3415");
      await expect(b3415.locator(":scope > article.card h3 .code")).toHaveText(["C1", "C5b"]);
      await expect(card(page, "C5b")).toContainText(tt.card.replaces("C5"));
      await expect(card(page, "C5b")).toContainText(tt.card.relief("Lino Bärtschi", "D-29", "14:22"));
      await expect(card(page, "C5b")).toContainText(tt.card.rankLine("1", "1", tt.card.noAgentRank));
      await b3415.locator("details.earlier > summary").click();
      await expect(b3415.locator("details.earlier > summary")).toHaveText(tt.bundle.earlier("1"));
      const rejectedCard = card(page, "C5");
      await expect(rejectedCard.locator(".card-head .chip")).toHaveText(tt.card.status.rejected);
      await expect(rejectedCard.locator("q[lang=de]")).toHaveText("Corina bleibt Reserve für die Talstrecke");
      await expect(rejectedCard).toContainText(t.report.original);

      await expect(bundle(page, "B-47612").locator("details.earlier > summary")).toHaveText(tt.bundle.earlier("2"));
      await expect(card(page, "C6b")).toContainText(tt.card.relief("Livia Rossi", "N-12", "17:42"));
      await expect(card(page, "C6b")).toContainText(tt.card.afterPlanned.parks(station("BRW")));
      await expect(ui(page).locator("#uc001-bays")).toContainText(tt.bays.assigned(station("BRW"), "B", "15:00"));
      await expect(ui(page).locator(".compare-table tbody tr")).toHaveCount(3);
      await expect(ui(page).getByText(tt.ruleOnly.summary("0", "0", "3"))).toBeVisible();
      await expect(ui(page).locator(".approved summary")).toContainText(["PKG-0117-2", "PKG-0117-1"]);
      await checkScreen(page, info, "approved");
    });
  }
}

test("1920 wide: the approved plan in English, GREEN", async ({ page }, info) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await mockApi(page, { states: (body) => (body.events.length === 0 ? scripted.end!.state : undefined) });
  await openDemo(page, "en", "green");
  await view(page, "en", "transport");
  await bundle(page, "B-47612").locator("details.earlier > summary").click();
  await expect(card(page, "C6")).toBeVisible();
  await checkScreen(page, info, "approved-1920");
});

test("the replacement-bus dispatcher assigns the bay and approves PKG-0117-2", async ({ page }) => {
  const t = text.de;
  const { bayReady, bayAssigned, package2Train, end } = scripted;
  let stage: "bay" | "package" = "bay";
  await mockApi(page, {
    states: (body) => {
      if (body.events.length === 0) return stage === "bay" ? bayReady!.state : package2Train!.state;
      const expected = { ...(stage === "bay" ? bayAssigned! : end!).events.at(-1)!, seq: 1 };
      expect(body.events).toEqual([expected]);
      return stage === "bay" ? bayAssigned!.state : end!.state;
    },
  });
  await openDemo(page);
  await view(page, "de", "transport");
  const bays = ui(page).locator("#uc001-bays");
  await expect(bays).toContainText(t.transport.bays.none);
  await expect(bays.locator(".reviewer-note")).toContainText(who("de", "replacementBusDispatcher"));
  await act(page, bays, t.transport.bays.assign(station("BRW"), "B", "15:00"));
  await expect(bays).toContainText(t.transport.bays.assigned(station("BRW"), "B", "15:00"));
  await expect(bays).toContainText("14:48");
  const draft = ui(page).getByRole("article", { name: t.packages.draft("PKG-0117-2", "3") });
  const rows = draft.locator(".rows > li");
  await expect(rows.first()).toContainText(t.packages.otherView.transport);
  await expect(rows.last().getByRole("button", { name: t.packages.approve })).toBeVisible();

  stage = "package";
  await ui(page).getByRole("button", { name: t.frame.reset }).click();
  await expect(rows.first()).toContainText(t.packages.approvedAt("13.01.2027 14:50"));
  await act(page, rows.last(), t.packages.approve);
  await expect(ui(page).locator("article.package")).toHaveCount(0);
  await expect(ui(page).locator(".approved summary")).toContainText(["PKG-0117-2", "PKG-0117-1"]);
});

test("planning in Replay without a recording, or after a failed run, says so", async ({ page }) => {
  const t = text.de.transport.agent;
  let failed = false;
  await mockApi(page, {
    states: (body) => (body.events.length === 0 ? walk.closed!.state : undefined),
    plan: (body) => failed ? { status: 502, json: { code: "planFailed", failure: "timeout", trace: [] } }
      : body.mode === "replay" ? { status: 404, json: { code: "notRecorded" } } : { status: 500, json: {} },
  });
  await openDemo(page);
  await ui(page).getByRole("button", { name: text.de.frame.modes.replay }).click();
  await view(page, "de", "transport");
  await agent(page).getByRole("button", { name: t.run }).click();
  await expect(agent(page).getByRole("alert")).toHaveText(t.errors.notRecorded!);
  await expect(agent(page).getByRole("button", { name: t.run })).toBeEnabled();
  failed = true;
  await agent(page).getByRole("button", { name: t.run }).click();
  await expect(agent(page).getByRole("alert")).toHaveText(t.errors.other!);
  await expect(agent(page).getByRole("button", { name: t.run })).toBeEnabled();
  await expect(ui(page).locator("section.bundle")).toHaveCount(0);
});

test("switching perspective or language keeps cards and approvals and makes no request", async ({ page }) => {
  const { calls } = await mockApi(page);
  await openDemo(page);
  await toClosure(page, "de");
  await view(page, "de", "transport");
  await act(page, agent(page), text.de.transport.agent.run);
  await act(page, card(page, "C2"), text.de.transport.card.accept);
  const before = calls.length;

  await chooseLanguage(page, "it");
  await expect(card(page, "C2").locator(".chip")).toHaveText(text.it.transport.card.acceptedAt("14:08"));
  await expect(agent(page).locator(".choices > li")).toHaveCount(3);
  await view(page, "it", "infrastructure");
  await expect(ui(page).getByText(text.it.closure.untilFurther)).toBeVisible();
  await view(page, "it", "transport");
  await expect(card(page, "C2").locator(".chip")).toHaveText(text.it.transport.card.acceptedAt("14:08"));
  await expect(ui(page).locator(".clock time")).toHaveText("13.01.2027 14:08");
  expect(calls.slice(before).filter((call) => !call.path.endsWith("/snapshot"))).toEqual([]);
});

test("keyboard: focus stays where the person acted, and plan links open their bundle", async ({ page }) => {
  const tt = text.de.transport;
  await mockApi(page);
  await openDemo(page);
  await toClosure(page, "de");
  await view(page, "de", "transport");
  await agent(page).getByRole("button", { name: tt.agent.run }).focus();
  await page.keyboard.press("Enter");
  await expect(agent(page).locator(".choices")).toBeVisible();
  await expect(agent(page)).toBeFocused();

  await card(page, "C2").getByRole("button", { name: tt.card.accept }).focus();
  await page.keyboard.press("Enter");
  await expect(card(page, "C2").locator(".chip")).toHaveText(tt.card.acceptedAt("14:08"));
  await expect(bundle(page, "B-3412")).toBeFocused();

  const option = card(page, "C4").locator("details", { hasText: tt.card.option("OPT-47612-P1") });
  await option.locator("summary").focus();
  await page.keyboard.press("Enter");
  await expect(option).toHaveAttribute("open", "");
  await expect(option).toContainText(tt.card.train.reroute("NSC 47612", "BT-G-1638"));

  await ui(page).locator("#uc001-plan").getByRole("button", { name: "B-47612" }).click();
  await expect(bundle(page, "B-47612")).toBeFocused();
});

test("case C: without a prepared closure, Transport has no cards and names who decides", async ({ page }) => {
  const t = text.de;
  await mockApi(page);
  await openDemo(page);
  await ui(page).getByRole("button", { name: "C", exact: true }).click();
  await expect(ui(page).locator(".clock time")).toHaveText("18.01.2027 02:14");
  await view(page, "de", "transport");
  await expect(ui(page).getByText(t.transport.noPreset)).toBeVisible();
  await expect(ui(page).getByText(t.closure.none(who("de", "trainController"), who("de", "onCallCoordinator")))).toBeVisible();
  await expect(agent(page)).toHaveCount(0);
});
