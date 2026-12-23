import { useCallback, useEffect, useId, useRef, useState, type MouseEvent } from "react";
import type { DemoProps } from "../catalog";
import { Icon } from "../components";
import { ApiError, checkVision, loadSheet, loadState, requestPlan } from "./client";
import { actionEvent, minuteDate, minuteTime, planEvent, rewind, visionEvent, type Entry } from "./log";
import { Infrastructure, actionKey } from "./Infrastructure";
import { Transport } from "./Transport";
import { text, type Uc001Text } from "./text";
import {
  beats, caseIds, modes, type Action, type Beat, type CaseId, type IncidentEvent, type Mode, type PlanTraceStep,
  type Sheet, type State, type TraceStep,
} from "./types";
import "./uc-001.css";

const DEFAULT_MODE: Mode = "offline";

function code(error: unknown) {
  return error instanceof ApiError ? error.code : "other";
}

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
        {busy && busy !== "vision" && busy !== "plan" && <span className="note" role="status">{t.frame.updating}</span>}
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
  const [planTrace, setPlanTrace] = useState<PlanTraceStep[]>([]);
  const [planError, setPlanError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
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
    setPlanTrace([]);
    setPlanError(null);
    setSelected(null);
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
      if (!kept.some((e) => e.event.kind === "planResult")) {
        setPlanTrace([]);
        setPlanError(null);
      }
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

  async function plan() {
    if (!sheet || !state || busy) return;
    const { gen, signal } = begin();
    setBusy("plan");
    setPlanError(null);
    setError(null);
    const events = entries.map((e) => e.event);
    const sent = liveCalls.current;
    if (mode === "live") liveCalls.current += 1;
    try {
      const result = await requestPlan(
        {
          caseId, mode, fixtureVersion: sheet.fixtureVersion, events, language, perspective, liveCalls: sent,
          request: "initial",
        },
        signal,
      );
      if (gen !== generation.current) return;
      const event = planEvent(entries, sheet, state.clock, state.revision, result.plan);
      const next = await loadState(
        { caseId, mode, fixtureVersion: sheet.fixtureVersion, events: [...events, event] }, signal,
      );
      if (gen !== generation.current) return;
      setEntries([...entries, { event, beat: next.beat }]);
      setState(next);
      setPlanTrace(result.trace);
    } catch (reason) {
      if (gen === generation.current && !signal.aborted) setPlanError(code(reason));
    } finally {
      if (gen === generation.current) setBusy(null);
    }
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
          onVision={() => void compare()} onAction={perform} />
      ) : (
        <Transport language={language} sheet={sheet} state={state} entries={entries} mode={mode}
          planTrace={planTrace} busy={busy} planError={planError} onPlan={() => void plan()} onAction={perform} />
      )}
    </div>
  );
}
