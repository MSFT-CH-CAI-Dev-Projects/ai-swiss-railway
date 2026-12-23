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

export type Stop = { station: string; time: Minute; delayMinutes: number };
export type TrainChange = {
  kind: "reroute" | "shortTurn" | "cancel";
  train: string;
  path: string | null;
  departure: Stop | null;
  arrival: Stop | null;
  lostStops: string[];
  extraTrain: { id: string; from: string; departure: Minute; to: string; arrival: Minute } | null;
};
export type CheckId = "R1" | "R2" | "R3" | "R4" | "R5" | "R6" | "R7";
export const checkIds: readonly CheckId[] = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"];
export type Availability = "onDuty" | "standby" | "earlierSignOn" | "offDuty" | "busy";
export type Check = {
  check: CheckId;
  result: "pass" | "fail" | "notVerified" | "notApplicable";
  beforeMinutes: number | null;
  afterMinutes: number | null;
  measuredTo: Minute | null;
  minutes: number | null;
  percent: number | null;
  missing: string[] | null;
  state: Availability | null;
  place: string | null;
  arrival: Minute | null;
  takeover: Minute | null;
};
export type PartKind = "work" | "standby" | "break" | "passenger";
export type DutyPart = { kind: PartKind; from: Minute; to: Minute; place: string | null };
export type PlannedDriver = {
  driver: string;
  duty: string;
  signOn: Minute | null;
  signOff: Minute | null;
  checks: Partial<Record<CheckId, Check>>;
  failed: Check[];
  after: "standbyUnchangedTimes" | "parksTrainInSidingsUnchangedDuty" | null;
  afterPlace: string | null;
};
export type DutyChange = {
  status: "changedDuty" | "relief" | "openNoValidRelief";
  driver: string | null;
  duty: string | null;
  option: string | null;
  takeover: Minute;
  signOn: Minute | null;
  signOff: Minute | null;
  plannedDriver: PlannedDriver | null;
  after: DutyPart[];
  checks: Partial<Record<CheckId, Check>>;
  valid: { driver: string; option: string; solverRank: number; agentRank: number | null }[];
  notProposed: { driver: string; signOn: Minute | null; signOff: Minute | null; checks: Partial<Record<CheckId, Check>>; failed: Check[] }[];
};
export type Trip = { from: string; departure: Minute; to: string; arrival: Minute };
export type BusChange = {
  operator: string;
  between: string[];
  headwayMinutes: number;
  rotations: { bus: string; leavesDepot: Minute; reachesFirstStop: Minute; trips: Trip[] }[];
};
export type CardStatus = "proposed" | "accepted" | "rejected" | "replaced" | "withdrawn";
export type Card = {
  id: string;
  bundle: string;
  conflict: string | null;
  option: string | null;
  replaces: string | null;
  train: TrainChange | null;
  duty: DutyChange | null;
  buses: BusChange | null;
  status: CardStatus;
  reason: { preset: string | null; note: string | null } | null;
};
export type CheckFailure = {
  code: "pathUsedTwice" | "driverUsedTwice" | "dutyCheckFailed" | "openDuty" | "tooLate";
  cards: string[];
  value: string;
};
export type BundleStatus = "proposed" | "accepted" | "checked" | "signedOff" | "runnable";
export type Bundle = {
  id: string;
  owner: RoleId;
  cards: string[];
  status: BundleStatus;
  signedOffAt: Minute | null;
  needs: string[];
  planCheck: CheckFailure[];
};
export type Conflict = { train: string; entersClosedSegment: Minute; legFrom: string; legTo: string };
export type PathOption = { id: string; conflict: string; change: TrainChange; cost: number; solverRank: number };
export type Note = {
  conflict: string | null;
  code: "unknownOption" | "pathRepeated" | "unknownRelief" | "noFurtherAlternative";
  value: string;
};
export type Comparison = {
  conflict: string;
  solverOption: string | null;
  agentOption: string | null;
  solverRelief: string | null;
  agentRelief: string | null;
  differs: boolean;
  accepted: boolean;
};
export type Bay = { id: string; at: Minute; station: string; bay: string; start: string; until: string | null };
export type Choice = { conflict: string; option: string; reliefOrder: string[]; reason?: string | null };
export type Constraint = { kind: "excludeDriver"; driver: string } | { kind: "excludePath"; path: string };
export type PlanReport = {
  request: "initial" | "alternative";
  answers?: number | null;
  choices: Choice[];
  constraint?: Constraint | null;
  mode: Mode;
  run: string;
};
/** One step of a planning run: a model turn, a tool call or a validation, as codes and values. */
export type PlanTraceStep = { step: string; code: string; values: Record<string, number | string | boolean> };
/** A planning request that came back without a plan; a failed initial Live run brings the rule-only cards. */
export type PlanError = {
  request: PlanReport["request"];
  code: string;
  failure: string | null;
  preview: PreviewCard[];
};
/** A rule-only card shown as a preview: never reviewed, so it has no status or reason. */
export type PreviewCard = Omit<Card, "status" | "reason">;

/** One card's text from /explain, for the content `key` (card ID and option) it was written for. */
export type Explained = { card: string; key: string; run: string; text: string };
export type Explanations = {
  revision: number;
  language: Language;
  perspective: Perspective;
  mode: Mode;
  run: string | null;
  cards: Explained[];
  failure: Failure | null;
};
export type ExplainStep = { step: string; code: string; values: Record<string, number | string | boolean> };
/** The explanations for one language, perspective and set of cards: asked, answered or failed. */
export type Explaining =
  | { status: "loading" }
  | { status: "done"; explanations: Explanations; trace: ExplainStep[] }
  | { status: "failed"; code: string };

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
  conflicts: Conflict[];
  options: PathOption[];
  cards: Card[];
  bundles: Bundle[];
  heldPaths: string[];
  confirmations: string[];
  releasedHolds: string[];
  plan: { status: "open" | "approved"; owners: RoleId[]; approvals: Partial<Record<RoleId, Minute>> } | null;
  notes: Note[];
  pending: { seq: number; kind: "reject" | "askAlternative"; target: string } | null;
  bays: Bay[];
  packages: { approved: EventPackage[]; draft: Draft | null };
  ruleOnly: { comparison: Comparison[]; reorders: number; accepted: number } | null;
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
  companies: { id: string; name: string }[];
  drivers: {
    id: string;
    name: string;
    company: string;
    duty: {
      id: string; kind: "train" | "reserve" | "mixed"; signOn: Minute; signOnPlace: string;
      signOff: Minute; signOffPlace: string; parts: DutyPart[] | null;
    } | null;
  }[];
  presets: {
    closure: Closure;
    fieldReport: FieldReport;
    rejectionReasons: { id: string; target: string; language: Language; text: string }[];
    bayAssignments: { id: string; at: Minute; station: string; bay: string; from: string; until: string | null }[];
  } | null;
  steps: { at: Minute; kind: ActionKind | "visionResult" | "planResult"; role: RoleId | null; target: string | null }[];
};

export type IncidentEvent = {
  seq: number;
  kind: ActionKind | "visionResult" | "planResult";
  at: Minute;
  role?: RoleId;
  target?: string;
  revision?: number;
  /** A rejection's preset ID or the text a person typed, shown untranslated. */
  reason?: string;
  vision?: VisionReport;
  plan?: PlanReport;
};

export type Envelope = {
  caseId: CaseId;
  mode: Mode;
  fixtureVersion: string;
  events: IncidentEvent[];
};
