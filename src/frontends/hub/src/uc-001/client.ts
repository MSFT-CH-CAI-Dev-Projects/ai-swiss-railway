import type { Perspective } from "../catalog";
import type { Language } from "../messages";
import type {
  CaseId, Envelope, ExplainStep, Explanations, PlanReport, PlanTraceStep, Sheet, State, TraceStep, VisionReport,
} from "./types";

/** An API failure as a code and the error body; the backend never echoes request content. */
export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, readonly body: Record<string, unknown> = {}) {
    super(code);
  }
}

const base = "/api/uc-001";

async function call<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(`${base}${path}`, { ...init, redirect: "manual", cache: "no-store" });
  if (response.type === "opaqueredirect" || response.status === 401) {
    window.location.replace("/.auth/login/aad?post_login_redirect_uri=/demos/uc-001");
    throw new ApiError(401, "signIn");
  }
  if (response.status === 403) throw new ApiError(403, "forbidden");
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const fields = body && typeof body === "object" && !Array.isArray(body) ? body as Record<string, unknown> : {};
    throw new ApiError(response.status, typeof fields.code === "string" ? fields.code : "other", fields);
  }
  return await response.json() as T;
}

function post(body: unknown, signal: AbortSignal): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  };
}

export const loadSheet = (caseId: CaseId, signal: AbortSignal) =>
  call<Sheet>(`/cases/${caseId}`, { signal });

export const loadState = (envelope: Envelope, signal: AbortSignal) =>
  call<State>(`/cases/${envelope.caseId}/state`, post(envelope, signal));

export type VisionRequest = Envelope & { language: Language; perspective: Perspective; liveCalls: number };

export const checkVision = (request: VisionRequest, signal: AbortSignal) =>
  call<{ vision: VisionReport; trace: TraceStep[] }>(
    `/cases/${request.caseId}/vision`, post(request, signal),
  );

export type PlanRequest = Envelope & {
  language: Language;
  perspective: Perspective;
  liveCalls: number;
  request: PlanReport["request"];
  answers?: number;
};

export const requestPlan = (request: PlanRequest, signal: AbortSignal) =>
  call<{ plan: PlanReport; trace: PlanTraceStep[] }>(`/cases/${request.caseId}/plan`, post(request, signal));

/** Texts for the cards in scope; a card without one keeps its template on screen. */
export const requestExplanations = (request: VisionRequest, signal: AbortSignal) =>
  call<{ explanations: Explanations; trace: ExplainStep[] }>(`/cases/${request.caseId}/explain`, post(request, signal));

export const snapshotUrl = (caseId: CaseId) => `${base}/cases/${caseId}/snapshot`;
