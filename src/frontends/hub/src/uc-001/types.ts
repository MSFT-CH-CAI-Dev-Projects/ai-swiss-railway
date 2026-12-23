import type { Perspective } from "../catalog";
import type { Language } from "../messages";

/** API contract of /api/uc-001, as returned by the backend reducer (codes, not text). */
export const caseIds = ["A", "C", "D"] as const;
export type CaseId = (typeof caseIds)[number];
export const modes = ["live", "replay", "offline"] as const;
export type Mode = (typeof modes)[number];
export const beats = ["normal", "conflict", "proposal", "approval", "after"] as const;
export type Beat = (typeof beats)[number];
export type Minute = string;
export type RoleId =
  | "trainController"
  | "onCallCoordinator"
  | "resourceDispatcher"
  | "replacementBusDispatcher"
  | "freightDispatcher";
export type Skill = "overheadLine" | "treeRemoval" | "trackClearance" | "trackAndSignalling";
export type ObservationType =
  | "objectOnOverheadLine" | "objectInClearance" | "objectBesideTrack" | "damageVisible";
export type ObservedObject = "tree" | "branch" | "rock" | "unknownObject";
export type UnknownItem =
  | "clearanceNotVisible"
  | "wireBehindObject"
  | "overheadLineEnergised"
  | "overheadLineNotVisible"
  | "trackNotVisible"
  | "trackBeyond60m";
export type Verdict = "discrepancies" | "noDiscrepancyVisible" | "cannotTell";
export type Failure = "invalidOutput" | "refused" | "timeout" | "unavailable";
export type Region = [number, number, number, number];
export type PackageField =
  | "cause" | "causeStatus" | "causeBasis" | "closedTrackSection"
  | "serviceSegment" | "reopeningForecast" | "replacement";

export type Observation = {
  id: string;
  type: ObservationType;
  object: ObservedObject | null;
  recordField: string | null;
  recordValue: string | null;
  region: Region | null;
  confidence: "high" | "medium" | "low";
};

export type Unknown = {
  id: string;
  item: UnknownItem;
  recordField: string | null;
  recordValue: string | null;
  region: Region | null;
};

export type VisionReport = {
  verdict: Verdict | null;
  observations: Observation[];
  cannotSee: Unknown[] | null;
  failure: Failure | null;
  mode: Mode;
  run: string;
  language: Language;
  perspective: Perspective;
};

export type TraceStep = {
  step: "boundary" | "model" | "replay" | "offline" | "validation" | "ids";
  code: string;
  values: Record<string, number | string | boolean>;
};

export type RequiredSkill = { skill: Skill; from: string[] };
export type CrewRow = {
  crew: string;
  result: "suggested" | "excluded" | "notNeeded";
  rank: number | null;
  travelMinutes: number | null;
  covers: Skill[];
  unavailableReason: "restAfterNightJob" | "atOtherSite" | null;
};
export type CrewList = {
  at: Minute;
  accessPoint: string;
  requiredSkills: RequiredSkill[];
  rows: CrewRow[];
  uncoveredSkills: Skill[];
};
export type Fallback = { reason: Failure | "cannotTell"; skills: RequiredSkill[] };

export type Closure = {
  id: string;
  segment: string;
  from: Minute;
  until: null;
  decidedBy: RoleId;
};
export type FieldReport = {
  id: string;
  at: Minute;
  crew: string;
  language: Language;
  text: string;
  confirmations: { target: string; status: "confirmed" | "resolved" }[];
};

type Stop = { station: string; time: Minute; delayMinutes: number };
export type TrainChange = {
  kind: "reroute" | "shortTurn" | "cancel";
  train: string;
  path: string | null;
  departure: Stop | null;
  arrival: Stop | null;
  lostStops: string[];
  extraTrain: { id: string; from: string; departure: Minute; to: string; arrival: Minute } | null;
};
export type Card = {
  id: string;
  bundle: string;
  conflict: string;
  option: string;
  replaces: string | null;
  train: TrainChange | null;
  status: "proposed" | "accepted" | "rejected" | "replaced" | "withdrawn";
};
export type Bundle = {
  id: string;
  owner: RoleId;
  cards: string[];
  status: "proposed" | "accepted" | "checked" | "signedOff" | "runnable";
  signedOffAt: Minute | null;
  needs: string[];
};

export type Replacement = { stop: string; bay: string; from: string; until: string | null };
export type Facts = {
  cause: string | null;
  causeStatus: "suspected" | "confirmed";
  causeBasis: string[];
  closedTrackSection: string;
  serviceSegment: { noTrainsBetween: string[]; through: string | null };
  reopeningForecast: null;
  replacement: Replacement[];
  sources: string[];
};
export type EventPackage = Facts & {
  packageId: string;
  approvedAt: string;
  approvedBy: string[];
};
export type Draft = {
  packageId: string;
  revision: number;
  facts: Facts;
  changedFields: PackageField[];
  required: RoleId[];
  approvals: Partial<Record<RoleId, string>>;
};

export type ActionKind =
  | "markContacted" | "closeSegment" | "enterFieldReport" | "accept" | "reject"
  | "askAlternative" | "signOff" | "confirm" | "approvePlan" | "assignBay" | "approvePackage";
export type Action = {
  kind: ActionKind;
  role: RoleId | null;
  target: string | null;
  revision: number | null;
};

export type State = {
  caseId: CaseId;
  mode: Mode;
  fixtureVersion: string;
  beat: Beat;
  clock: Minute | null;
  revision: number;
  vision: VisionReport | null;
  fallback: Fallback | null;
  crews: CrewList | null;
  contacted: string[];
  closure: Closure | null;
  fieldReport: FieldReport | null;
  cards: Card[];
  bundles: Bundle[];
  heldPaths: string[];
  confirmations: string[];
  releasedHolds: string[];
  plan: { status: "open" | "approved"; owners: RoleId[]; approvals: Partial<Record<RoleId, Minute>> } | null;
  packages: { approved: EventPackage[]; draft: Draft | null };
  actions: Action[];
};

export type Sheet = {
  id: CaseId;
  fixtureVersion: string;
  start: Minute;
  alert: Record<string, unknown> & {
    alertId: string;
    detector: string;
    raisedAt: string;
    location: { line: string; km: number; accessPoint: string };
  };
  snapshotAvailable: boolean;
  roles: { id: RoleId; person: string; company: string; perspective: Perspective }[];
  crews: { id: string; base: string; skills: Skill[]; awayUntil: Minute | null; awayPlace: string | null }[];
  stations: { id: string; name: string }[];
  segments: { id: string; from: string; to: string }[];
  presets: { closure: Closure; fieldReport: FieldReport } | null;
  steps: { at: Minute; kind: ActionKind | "visionResult" | "planResult"; role: RoleId | null; target: string | null }[];
};

export type IncidentEvent = {
  seq: number;
  kind: ActionKind | "visionResult" | "planResult";
  at: Minute;
  role?: RoleId;
  target?: string;
  revision?: number;
  vision?: VisionReport;
};

export type Envelope = {
  caseId: CaseId;
  mode: Mode;
  fixtureVersion: string;
  events: IncidentEvent[];
};
