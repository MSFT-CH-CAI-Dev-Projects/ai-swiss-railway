import { readFileSync } from "node:fs";
import { describe, expect, test } from "vitest";
import {
  actionEvent, minuteDate, minuteTime, planEvent, rewind, scenarioTime, visionEvent, type Entry,
} from "../src/uc-001/log";
import type { IncidentEvent, PlanReport, Sheet, VisionReport } from "../src/uc-001/types";

const fixture = JSON.parse(readFileSync(new URL("./browser/uc-001-states.json", import.meta.url), "utf8"));
const sheetA: Sheet = fixture.sheets.A;
const sheetC: Sheet = fixture.sheets.C;
const vision: VisionReport = fixture.vision.A.vision;

const entry = (seq: number, kind: IncidentEvent["kind"], beat: Entry["beat"]): Entry =>
  ({ event: { seq, kind, at: "2027-01-13T14:00" }, beat });

describe("scenario time", () => {
  test("takes the worked example's time for a scripted step still ahead", () => {
    expect(scenarioTime(sheetA, "2027-01-13T13:57", "closeSegment", "trainController", "CL-0113-01"))
      .toBe("2027-01-13T14:05");
    expect(scenarioTime(sheetA, null, "visionResult", null, sheetA.alert.alertId)).toBe("2027-01-13T13:57");
  });

  test("uses the later occurrence of a repeated step", () => {
    expect(scenarioTime(sheetA, "2027-01-13T14:05", "accept", "resourceDispatcher", "C1"))
      .toBe("2027-01-13T14:09");
    expect(scenarioTime(sheetA, "2027-01-13T14:12", "accept", "resourceDispatcher", "C1"))
      .toBe("2027-01-13T14:13");
  });

  test("keeps the clock for unscripted or passed steps, and starts at the alert", () => {
    expect(scenarioTime(sheetA, "2027-01-13T14:41", "closeSegment", "trainController", "CL-0113-01"))
      .toBe("2027-01-13T14:41");
    expect(scenarioTime(sheetC, null, "visionResult", null, sheetC.alert.alertId)).toBe("2027-01-18T02:14");
  });
});

test("events carry only the fields of their kind and number on from the log", () => {
  const log = [entry(1, "visionResult", "conflict")];
  expect(actionEvent(log, sheetA, "2027-01-13T13:57",
    { kind: "markContacted", role: "onCallCoordinator", target: "FO-FB-1", revision: null }))
    .toEqual({ seq: 2, kind: "markContacted", at: "2027-01-13T14:02", role: "onCallCoordinator", target: "FO-FB-1" });
  expect(actionEvent(log, sheetA, "2027-01-13T14:18",
    { kind: "approvePlan", role: "freightDispatcher", target: null, revision: 3 }))
    .toEqual({ seq: 2, kind: "approvePlan", at: "2027-01-13T14:19", role: "freightDispatcher", revision: 3 });
  expect(visionEvent([], sheetA, null, vision)).toEqual({
    seq: 1, kind: "visionResult", at: "2027-01-13T13:57", target: "TSD-FB-07-20270113-1357", vision,
  });
});

test("a plan result is bound to the revision it was computed for and timed by its request", () => {
  const initial: PlanReport = fixture.transport.plan.events.at(-1).plan;
  const log = [entry(1, "visionResult", "conflict"), entry(2, "closeSegment", "conflict")];
  expect(planEvent(log, sheetA, "2027-01-13T14:05", 0, initial))
    .toEqual({ seq: 3, kind: "planResult", at: "2027-01-13T14:07", target: "initial", revision: 0, plan: initial });
  const alternative: PlanReport = { ...initial, request: "alternative", answers: 9 };
  expect(planEvent(log, sheetA, "2027-01-13T14:12", 4, alternative))
    .toMatchObject({ at: "2027-01-13T14:12", target: "alternative", revision: 4 });
  expect(planEvent(log, sheetA, "2027-01-13T14:13", 5, alternative).at).toBe("2027-01-13T14:15");
});

test("going back to a beat keeps the log as it stood when the beat began", () => {
  const log = [
    entry(1, "visionResult", "conflict"),
    entry(2, "closeSegment", "conflict"),
    entry(3, "planResult", "proposal"),
    entry(4, "accept", "approval"),
  ];
  expect(rewind(log, "normal")).toEqual([]);
  expect(rewind(log, "conflict").map((e) => e.event.seq)).toEqual([1]);
  expect(rewind(log, "proposal").map((e) => e.event.seq)).toEqual([1, 2, 3]);
  expect(rewind(log, "after")).toBe(log);
});

test("scenario minutes read as Swiss date and time without a time zone shift", () => {
  expect(minuteDate("2027-01-14T02:30")).toBe("14.01.2027");
  expect(minuteTime("2027-01-14T02:30")).toBe("02:30");
});
