import { useCallback, useEffect, useId, useRef, useState, type MouseEvent } from "react";
import type { DemoProps } from "../catalog";
import { Icon } from "../components";
import { ApiError, checkVision, loadSheet, loadState, requestExplanations, requestPlan } from "./client";
import { actionEvent, minuteDate, minuteTime, planEvent, rewind, visionEvent, type Entry } from "./log";
import { Infrastructure, actionKey } from "./Infrastructure";
import { contentKey, inScope, textOf } from "./shared";
import { Transport } from "./Transport";
import { text, type Uc001Text } from "./text";
import {
  beats, caseIds, modes, type Action, type Beat, type CaseId, type Explaining, type IncidentEvent, type Mode,
  type PlanError,
  type PlanReport, type PlanTraceStep, type PreviewCard, type Sheet, type State, type TraceStep,
} from "./types";
import "./uc-001.css";

// Presenters start in Replay: recorded Live runs answer at once, and Live stays one switch away.
const DEFAULT_MODE: Mode = "replay";

function code(error: unknown) {
  return error instanceof ApiError ? error.code : "other";
}

function planFailure(error: unknown, request: PlanReport["request"]): PlanError {
  const body = error instanceof ApiError ? error.body : {};
  return {
    request,
    code: code(error),
    failure: typeof body.failure === "string" ? body.failure : null,
    preview: Array.isArray(body.preview) ? body.preview as PreviewCard[] : [],
  };
}

const without = <T,>(all: Record<string, T>, key: string) =>
  Object.fromEntries(Object.entries(all).filter(([k]) => k !== key));

const working = (busy: string | null) =>
  busy !== null && busy !== "vision" && busy !== "plan" && !busy.startsWith("alternative:");

function Frame({ t, caseId, mode, state, sheet, entries, busy, onCase, onMode, onReset, onRewind }: {
  t: Uc001Text; caseId: CaseId; mode: Mode; state: State | null; sheet: Sheet | null; entries: Entry[];
  busy: string | null; onCase: (id: CaseId) => void; onMode: (mode: Mode) => void; onReset: () => void;
  onRewind: (beat: Beat) => void;
}) {
  const ids = { case: useId(), mode: useId(), note: useId() };
  const clock = state?.clock ?? sheet?.start;
  return (
    <section className="incident" aria-label={t.frame.label}>
      <div className="incident-controls">
        <div className="control">
          <span id={ids.case} className="control-label">{t.frame.case}</span>
          <div className="segments" role="group" aria-labelledby={ids.case} aria-describedby={ids.note}>
            {caseIds.map((id) => (
              <button key={id} type="button" aria-pressed={id === caseId} onClick={() => onCase(id)}>{id}</button>
            ))}
          </div>
        </div>
        <div className="control">
          <span id={ids.mode} className="control-label">{t.frame.mode}</span>
          <div className="segments" role="group" aria-labelledby={ids.mode} aria-describedby={ids.note}>
            {modes.map((option) => (
              <button key={option} type="button" aria-pressed={option === mode} onClick={() => onMode(option)}>
                {t.frame.modes[option]}
              </button>
            ))}
          </div>
        </div>
        <button type="button" className="act" onClick={onReset}><Icon name="refresh" />{t.frame.reset}</button>
        <p id={ids.note} className="meta switch-note">{t.frame.switchNote}</p>
        {clock && (
          <p className="clock">
            <span className="meta">{t.frame.clock}</span>
            <time dateTime={clock}>{minuteDate(clock)} {minuteTime(clock)}</time>
          </p>
        )}
      </div>
      <ol className="beats" tabIndex={-1} aria-label={t.frame.timeline}>
        {beats.map((beat, index) => {
          const current = state?.beat === beat;
          const reached = beat === "normal" || entries.some((entry) => entry.beat === beat);
          const label = t.frame.beats[beat];
          const content = <><span className="beat-no" aria-hidden="true">{index + 1}</span>{label}</>;
          return (
            <li key={beat} data-state={current ? "current" : reached ? "done" : "next"}
              aria-current={current ? "step" : undefined}>
              {reached && !current && state ? (
                <button type="button" disabled={busy !== null} onClick={() => onRewind(beat)}>
                  {content}<span className="visually-hidden">{t.frame.back}</span>
                </button>
              ) : <span>{content}</span>}
            </li>
          );
        })}
      </ol>
      <div className="incident-notes">
        <span className="note" data-mode={mode}><Icon name="info" />{t.frame.modeNote[mode]}</span>
        <span className="note"><Icon name="info" />{t.frame.aiReview}</span>
        {working(busy) && <span className="note" role="status">{t.frame.updating}</span>}
      </div>
    </section>
  );
}

/** The UC-001 demo: the incident frame and the view of the selected perspective. */
export function Incident({ language, perspective }: DemoProps) {
  const t = text[language];
  const [caseId, setCaseId] = useState<CaseId>("A");
  const [mode, setMode] = useState<Mode>(DEFAULT_MODE);
  const [start, setStart] = useState(0);
  const [sheet, setSheet] = useState<Sheet | null>(null);
  const [entries, setEntries] = useState<Entry[]>([]);
  const [state, setState] = useState<State | null>(null);
  const [trace, setTrace] = useState<TraceStep[]>([]);
  const [busy, setBusy] = useState<string | null>("load");
  const [error, setError] = useState<string | null>(null);
  const [visionError, setVisionError] = useState<string | null>(null);
  // Each planning run's trace, by the seq of the planResult event that logged it.
  const [planTraces, setPlanTraces] = useState<Record<number, PlanTraceStep[]>>({});
  const [planError, setPlanError] = useState<PlanError | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  // Explanations by language, perspective, revision and the cards' content; a reset drops them all.
  const [explanations, setExplanations] = useState<Record<string, Explaining>>({});
  const explainEpoch = useRef(0);
  const explainCalls = useRef(new Set<AbortController>());
  // Every reset, case or mode switch starts a new generation; late answers of an older one are dropped.
  const generation = useRef(0);
  const inflight = useRef<AbortController | null>(null);
  const liveCalls = useRef(0);
  // The button a person last pressed, and the nearest focusable region around it.
  const origin = useRef<{ button: HTMLButtonElement; home: HTMLElement | null } | null>(null);

  // A pressed button often turns into its result, such as a chip or a fact list. Once the
  // request settles, keep keyboard and screen reader users where they were instead of on <body>.
  useEffect(() => {
    if (busy !== null || !origin.current) return;
    const { button, home } = origin.current;
    origin.current = null;
    if (document.activeElement && document.activeElement !== document.body && document.activeElement !== button) return;
    if (button.isConnected && !button.disabled) button.focus();
    else if (home?.isConnected) home.focus();
  }, [busy]);

  function remember(event: MouseEvent) {
    const button = (event.target as Element).closest("button");
    if (button) origin.current = { button, home: button.parentElement?.closest<HTMLElement>("[tabindex='-1']") ?? null };
  }

  const begin = useCallback(() => {
    inflight.current?.abort();
    generation.current += 1;
    const controller = new AbortController();
    inflight.current = controller;
    return { gen: generation.current, signal: controller.signal };
  }, []);

  useEffect(() => {
    const { gen, signal } = begin();
    setEntries([]);
    setState(null);
    setTrace([]);
    setError(null);
    setVisionError(null);
    setPlanTraces({});
    setPlanError(null);
    setSelected(null);
    explainEpoch.current += 1;
    explainCalls.current.forEach((controller) => controller.abort());
    explainCalls.current.clear();
    setExplanations({});
    setBusy("load");
    (async () => {
      const nextSheet = await loadSheet(caseId, signal);
      const first = await loadState(
        { caseId, mode, fixtureVersion: nextSheet.fixtureVersion, events: [] }, signal,
      );
      if (gen !== generation.current) return;
      setSheet(nextSheet);
      setState(first);
      setBusy(null);
    })().catch((reason: unknown) => {
      if (gen !== generation.current || signal.aborted) return;
      setError(code(reason));
      setBusy(null);
    });
    return () => inflight.current?.abort();
  }, [caseId, mode, start, begin]);

  async function commit(events: IncidentEvent[], next: (result: State) => Entry[], key: string) {
    if (!sheet) return;
    const { gen, signal } = begin();
    setBusy(key);
    setError(null);
    try {
      const result = await loadState({ caseId, mode, fixtureVersion: sheet.fixtureVersion, events }, signal);
      if (gen !== generation.current) return;
      const kept = next(result);
      setEntries(kept);
      setState(result);
      if (!result.vision) {
        setTrace([]);
        setSelected(null);
      }
      setPlanTraces((traces) => Object.fromEntries(
        Object.entries(traces).filter(([seq]) => Number(seq) <= kept.length)));
      // A failed alternative stays visible while its request is still open.
      setPlanError((current) => (current?.request === "alternative" && result.pending ? current : null));
    } catch (reason) {
      if (gen === generation.current && !signal.aborted) setError(code(reason));
    } finally {
      if (gen === generation.current) setBusy(null);
    }
  }

  function perform(action: Action) {
    if (!sheet || !state || busy) return;
    const event = actionEvent(entries, sheet, state.clock, action);
    void commit([...entries.map((e) => e.event), event], (result) => [...entries, { event, beat: result.beat }],
      actionKey(action));
  }

  function back(beat: Beat) {
    if (busy) return;
    const kept = rewind(entries, beat);
    void commit(kept.map((e) => e.event), () => kept, "rewind");
  }

  async function compare() {
    if (!sheet || !state || busy) return;
    const { gen, signal } = begin();
    setBusy("vision");
    setVisionError(null);
    setError(null);
    const events = entries.map((e) => e.event);
    const sent = liveCalls.current;
    if (mode === "live") liveCalls.current += 1;
    try {
      const result = await checkVision(
        { caseId, mode, fixtureVersion: sheet.fixtureVersion, events, language, perspective, liveCalls: sent },
        signal,
      );
      if (gen !== generation.current) return;
      const event = visionEvent(entries, sheet, state.clock, result.vision);
      const next = await loadState(
        { caseId, mode, fixtureVersion: sheet.fixtureVersion, events: [...events, event] }, signal,
      );
      if (gen !== generation.current) return;
      setEntries([...entries, { event, beat: next.beat }]);
      setState(next);
      setTrace(result.trace);
    } catch (reason) {
      if (gen === generation.current && !signal.aborted) setVisionError(code(reason));
    } finally {
      if (gen === generation.current) setBusy(null);
    }
  }

  /** Asks for the initial plan, or for the alternative the open request needs, and logs the result. */
  async function runPlan(kept: Entry[], current: State, gen: number, signal: AbortSignal) {
    if (!sheet) return;
    const pending = current.pending;
    const events = kept.map((e) => e.event);
    const reason = pending ? events.find((e) => e.seq === pending.seq)?.reason : undefined;
    const sent = liveCalls.current;
    // An alternative without a reason goes to the solver and never calls the model.
    if (mode === "live" && (!pending || reason !== undefined)) liveCalls.current += 1;
    const result = await requestPlan(
      {
        caseId, mode, fixtureVersion: sheet.fixtureVersion, events, language, perspective, liveCalls: sent,
        ...(pending ? { request: "alternative", answers: pending.seq } : { request: "initial" }),
      },
      signal,
    );
    if (gen !== generation.current) return;
    const event = planEvent(kept, sheet, current.clock, current.revision, result.plan);
    const next = await loadState(
      { caseId, mode, fixtureVersion: sheet.fixtureVersion, events: [...events, event] }, signal,
    );
    if (gen !== generation.current) return;
    setEntries([...kept, { event, beat: next.beat }]);
    setState(next);
    setPlanTraces((traces) => ({ ...traces, [event.seq]: result.trace }));
  }

  /** The initial plan, or a retry of the alternative that an open reject or request still needs. */
  async function plan() {
    if (!sheet || !state || busy) return;
    const { gen, signal } = begin();
    const pending = state.pending;
    setBusy(pending ? `alternative:${pending.target}` : "plan");
    setPlanError(null);
    setError(null);
    try {
      await runPlan(entries, state, gen, signal);
    } catch (reason) {
      if (gen === generation.current && !signal.aborted) {
        setPlanError(planFailure(reason, pending ? "alternative" : "initial"));
      }
    } finally {
      if (gen === generation.current) setBusy(null);
    }
  }

  /** A reject, with or without a reason, or a request for an alternative, followed by the alternative. */
  async function review(action: Action, reason?: string) {
    if (!sheet || !state || busy || !action.target) return;
    const { gen, signal } = begin();
    setBusy(`alternative:${action.target}`);
    setPlanError(null);
    setError(null);
    const event = actionEvent(entries, sheet, state.clock, action, reason);
    let logged = false;
    try {
      const asked = await loadState(
        { caseId, mode, fixtureVersion: sheet.fixtureVersion, events: [...entries.map((e) => e.event), event] }, signal,
      );
      if (gen !== generation.current) return;
      const kept = [...entries, { event, beat: asked.beat }];
      setEntries(kept);
      setState(asked);
      logged = true;
      await runPlan(kept, asked, gen, signal);
    } catch (failure) {
      if (gen !== generation.current || signal.aborted) return;
      if (logged) setPlanError(planFailure(failure, "alternative"));
      else setError(code(failure));
    } finally {
      if (gen === generation.current) setBusy(null);
    }
  }

  /** Takes back an open reject or request while it is still the last step in the log. */
  function withdraw() {
    if (busy || !state?.pending || entries.at(-1)?.event.seq !== state.pending.seq) return;
    const kept = entries.slice(0, -1);
    void commit(kept.map((e) => e.event), () => kept, "withdraw");
  }

  // Asks /explain once per language, perspective and set of cards under review, after the log settles.
  // Texts never change a choice, so requests run beside the person's actions and stay cached across
  // switches. A rejection only narrows the set, so an answer with a text for every remaining card is reused.
  const scope = state ? inScope(state, perspective) : [];
  const explainHead = state ? [language, perspective, state.revision].join("|") : "";
  const explainKey = state && scope.length > 0 ? `${explainHead}|${scope.map(contentKey).join(",")}` : null;
  const explaining = !explainKey ? undefined : explanations[explainKey] ?? Object.entries(explanations)
    .find(([key, entry]) => key.startsWith(`${explainHead}|`) && entry.status === "done"
      && !entry.explanations.failure && scope.every((card) => textOf(entry.explanations, card)))?.[1];
  useEffect(() => {
    if (!explainKey || !sheet || !state || busy !== null || explaining) return;
    const key = explainKey;
    const epoch = explainEpoch.current;
    const controller = new AbortController();
    explainCalls.current.add(controller);
    const sent = liveCalls.current;
    if (mode === "live") liveCalls.current += 1;
    setExplanations((all) => ({ ...all, [key]: { status: "loading" } }));
    requestExplanations(
      { caseId, mode, fixtureVersion: sheet.fixtureVersion, events: entries.map((e) => e.event), language, perspective,
        liveCalls: sent },
      controller.signal,
    ).then((result) => {
      if (epoch === explainEpoch.current) setExplanations((all) => ({ ...all, [key]: { status: "done", ...result } }));
    }).catch((error: unknown) => {
      if (epoch !== explainEpoch.current || controller.signal.aborted) return;
      setExplanations((all) => ({ ...all, [key]: { status: "failed", code: code(error) } }));
    }).finally(() => explainCalls.current.delete(controller));
  }, [explainKey, explaining, busy, sheet, state, entries, caseId, mode, language, perspective]);

  function retryExplanations() {
    if (explainKey) setExplanations((all) => without(all, explainKey));
  }

  function select(id: string) {
    setSelected((current) => (current === id ? null : id));
  }

  return (
    <div className="uc001" onClickCapture={remember}>
      <Frame t={t} caseId={caseId} mode={mode} state={state} sheet={sheet} entries={entries} busy={busy}
        onCase={setCaseId} onMode={setMode} onReset={() => setStart((n) => n + 1)} onRewind={back} />
      {error && (
        <div className="state" data-state="error" role="alert">
          <span className="state-icon"><Icon name="alert" /></span>
          <div>
            <p className="state-title">
              {error === "eventRejected" || error === "fixtureVersionMismatch" || error === "forbidden"
                ? t.errors[error] : t.errors.other}
            </p>
          </div>
          {!state && error !== "forbidden" && (
            <button type="button" className="act primary" onClick={() => setStart((n) => n + 1)}>
              <Icon name="refresh" />{t.errors.retry}
            </button>
          )}
        </div>
      )}
      {!state || !sheet ? (
        !error && <p className="loading" role="status">{t.frame.loading}</p>
      ) : perspective === "infrastructure" ? (
        <Infrastructure language={language} sheet={sheet} state={state} entries={entries} mode={mode}
          trace={trace} busy={busy} visionError={visionError} selected={selected} onSelect={select}
          onVision={() => void compare()} onAction={perform}
          explaining={explaining} onExplainRetry={retryExplanations} />
      ) : (
        <Transport language={language} sheet={sheet} state={state} entries={entries} mode={mode}
          planTraces={planTraces} busy={busy} planError={planError} onPlan={() => void plan()} onAction={perform}
          onReview={(action, reason) => void review(action, reason)} onWithdraw={withdraw}
          explaining={explaining} onExplainRetry={retryExplanations} />
      )}
    </div>
  );
}
