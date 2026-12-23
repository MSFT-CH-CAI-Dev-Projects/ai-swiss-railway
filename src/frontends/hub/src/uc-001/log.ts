import type { Action, Beat, IncidentEvent, Minute, PlanReport, RoleId, Sheet, VisionReport } from "./types";

/** One logged event and the beat the backend derived after it. */
export type Entry = { event: IncidentEvent; beat: Beat };

/**
 * The scenario time of the next event: the worked example's time for a scripted
 * step that is still ahead, otherwise the incident's clock, which never runs back.
 */
export function scenarioTime(
  sheet: Sheet, clock: Minute | null, kind: IncidentEvent["kind"], role: RoleId | null, target: string | null,
): Minute {
  const floor = clock ?? sheet.start;
  const step = sheet.steps.find((s) =>
    s.kind === kind && s.role === role && s.target === target && s.at >= floor);
  return step?.at ?? floor;
}

export function actionEvent(
  entries: Entry[], sheet: Sheet, clock: Minute | null, action: Action, reason?: string,
): IncidentEvent {
  const event: IncidentEvent = {
    seq: entries.length + 1,
    kind: action.kind,
    at: scenarioTime(sheet, clock, action.kind, action.role, action.target),
  };
  if (action.role) event.role = action.role;
  if (action.target) event.target = action.target;
  if (action.revision !== null) event.revision = action.revision;
  if (reason !== undefined) event.reason = reason;
  return event;
}

export function visionEvent(
  entries: Entry[], sheet: Sheet, clock: Minute | null, vision: VisionReport,
): IncidentEvent {
  const target = sheet.alert.alertId;
  return {
    seq: entries.length + 1,
    kind: "visionResult",
    at: scenarioTime(sheet, clock, "visionResult", null, target),
    target,
    vision,
  };
}

/** A planning result, bound to the revision it was computed for. */
export function planEvent(
  entries: Entry[], sheet: Sheet, clock: Minute | null, revision: number, plan: PlanReport,
): IncidentEvent {
  return {
    seq: entries.length + 1,
    kind: "planResult",
    at: scenarioTime(sheet, clock, "planResult", null, plan.request),
    target: plan.request,
    revision,
    plan,
  };
}

/** The log as it stood when the incident first reached `beat`. */
export function rewind(entries: Entry[], beat: Beat): Entry[] {
  if (beat === "normal") return [];
  const index = entries.findIndex((entry) => entry.beat === beat);
  return index < 0 ? entries : entries.slice(0, index + 1);
}

/** When a person took an action, from the log; undefined if nobody did. */
export function actedAt(entries: Entry[], kind: IncidentEvent["kind"], target?: string, role?: RoleId) {
  return entries.find(({ event }) =>
    event.kind === kind
    && (target === undefined || event.target === target)
    && (role === undefined || event.role === role))?.event.at;
}

/** Scenario minutes ("2027-01-13T14:05") as Swiss date and time without a time zone shift. */
export const minuteDate = (value: Minute) =>
  `${value.slice(8, 10)}.${value.slice(5, 7)}.${value.slice(0, 4)}`;

export const minuteTime = (value: Minute) => value.slice(11, 16);
