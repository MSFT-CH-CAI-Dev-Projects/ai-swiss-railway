import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { Icon } from "../components";
import { swissDelay, swissNumber } from "../format";
import { messages, type Language } from "../messages";
import { actedAt, minuteDate, minuteTime, type Entry } from "./log";
import {
  ActionButton, ExplainStatus, Explanation, Packages, ReviewerNote, focusSection, makeShared, sections, segmentName,
  stationName, type Resolve, type Shared,
} from "./shared";
import type { Uc001Text } from "./text";
import {
  checkIds, type Action, type Bundle, type BusChange, type Card, type Check, type DutyChange, type DutyPart,
  type Explaining, type Mode, type PlanError, type PlanReport, type PlanTraceStep, type PreviewCard, type RoleId,
  type Sheet, type State, type TrainChange,
} from "./types";

export type TransportProps = {
  language: Language;
  sheet: Sheet;
  state: State;
  entries: Entry[];
  mode: Mode;
  planTraces: Record<number, PlanTraceStep[]>;
  busy: string | null;
  planError: PlanError | null;
  /** The initial plan, or a retry of the alternative an open request still needs. */
  onPlan: () => void;
  onAction: (action: Action) => void;
  /** A reject (with a preset ID, typed text or no reason) or askAlternative, followed by the alternative. */
  onReview: (action: Action, reason?: string) => void;
  onWithdraw: () => void;
  explaining: Explaining | undefined;
  onExplainRetry: () => void;
};

type Review = Pick<TransportProps, "mode" | "planError" | "onPlan" | "onReview" | "onWithdraw">;

/** The messages a failed planning request shows, for the run it belongs to. */
function planMessage(t: Uc001Text, error: PlanError): string {
  const ta = t.transport.agent;
  if (error.code === "planFailed") return (error.failure && ta.failure[error.failure]) || ta.errors.other!;
  if (error.request === "alternative" && error.code === "notRecorded") return t.transport.reject.notRecorded;
  return ta.errors[error.code] ?? ta.errors.other!;
}

const transportRoles: RoleId[] = ["resourceDispatcher", "replacementBusDispatcher", "freightDispatcher"];

const hm = (minutes: number) => `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")}`;

function driverName(sheet: Sheet, id: string) {
  return sheet.drivers.find((d) => d.id === id)?.name ?? id;
}

function companyName(sheet: Sheet, id: string) {
  return sheet.companies.find((c) => c.id === id)?.name ?? id;
}

/** A missing qualification code such as "route:baseTunnel", in words. */
function qualification(t: Uc001Text, code: string) {
  const [kind = "", value = ""] = code.split(":");
  const phrase = t.transport.checks.qualification[kind];
  return phrase ? phrase(t.transport.checks.qualificationValues[value] ?? value) : code;
}

/** The value a check measured, in the words of the selected language; empty when the result says it all. */
function checkValue(t: Uc001Text, sheet: Sheet, c: Check): string {
  const tc = t.transport.checks;
  switch (c.check) {
    case "R1":
      if (c.beforeMinutes === null) return "";
      return c.afterMinutes === null ? hm(c.beforeMinutes) : `${hm(c.beforeMinutes)} / ${hm(c.afterMinutes)}`;
    case "R2":
    case "R3":
      return c.minutes === null ? "" : hm(c.minutes);
    case "R4":
      return c.percent === null ? "" : `${swissNumber(Math.round(c.percent))} %`;
    case "R5":
      return c.missing?.length ? tc.missing(c.missing.map((m) => qualification(t, m)).join(", ")) : "";
    case "R6":
      return c.state ? tc.state[c.state] : "";
    case "R7":
      if (!c.place) return "";
      return c.arrival && c.takeover
        ? tc.late(stationName(sheet, c.place), minuteTime(c.arrival), minuteTime(c.takeover))
        : tc.at(stationName(sheet, c.place));
  }
}

function Checks({ checks, t, sheet }: { checks: Partial<Record<string, Check>>; t: Uc001Text; sheet: Sheet }) {
  const shown = checkIds.map((id) => checks[id]).filter((c): c is Check => !!c && c.result !== "notApplicable");
  return (
    <ul className="checks">
      {shown.map((c) => (
        <li key={c.check} data-result={c.result}>
          <span className="code">{c.check}</span>
          <span className="check-name">{t.transport.checks.names[c.check]}</span>
          <span className="check-outcome">
            {checkValue(t, sheet, c) && <span className="check-value">{checkValue(t, sheet, c)}</span>}
            {c.result === "pass"
              ? <span className="check-result"><Icon name="check" /><span className="visually-hidden">{t.transport.checks.result.pass}</span></span>
              : <strong className="check-result">{t.transport.checks.result[c.result]}</strong>}
          </span>
        </li>
      ))}
    </ul>
  );
}

function failedList(t: Uc001Text, sheet: Sheet, failed: Check[]) {
  return failed.map((c) => `${[c.check, checkValue(t, sheet, c)].filter(Boolean).join(" ")}${t.report.colon}${t.transport.checks.result[c.result]}`)
    .join(" · ");
}

function Parts({ parts, t, sheet }: { parts: DutyPart[]; t: Uc001Text; sheet: Sheet }) {
  return (
    <ol className="parts">
      {parts.map((p) => (
        <li key={`${p.kind}-${p.from}`}>
          <span>{t.transport.card.parts[p.kind]}</span>
          <span className="code">{minuteTime(p.from)}–{minuteTime(p.to)}</span>
          {p.place && <span className="meta">{stationName(sheet, p.place)}</span>}
        </li>
      ))}
    </ol>
  );
}

function trainTitle(t: Uc001Text, sheet: Sheet, change: TrainChange) {
  const tc = t.transport.card.train;
  return change.kind === "reroute" ? tc.reroute(change.train, change.path ?? "")
    : change.kind === "shortTurn" ? tc.shortTurn(change.train, change.arrival ? stationName(sheet, change.arrival.station) : "")
      : tc.cancel(change.train);
}

function TrainLines({ change, t, sheet }: { change: TrainChange; t: Uc001Text; sheet: Sheet }) {
  const tc = t.transport.card.train;
  const station = (id: string) => stationName(sheet, id);
  const stop = (s: { station: string; time: string; delayMinutes: number }) =>
    `${station(s.station)} ${minuteTime(s.time)}${s.delayMinutes ? ` (${swissDelay(s.delayMinutes)})` : ""}`;
  const title = trainTitle(t, sheet, change);
  return (
    <div className="card-block">
      <p className="card-line">{title}</p>
      {(change.departure || change.arrival) && change.kind !== "cancel" && (
        <p className="meta">
          {[change.departure && stop(change.departure), change.arrival && stop(change.arrival)].filter(Boolean).join(" → ")}
        </p>
      )}
      {change.lostStops.length > 0 && <p className="meta">{tc.lostStops(change.lostStops.map(station).join(", "))}</p>}
      {change.extraTrain && (
        <p className="card-line">
          {tc.extra(change.extraTrain.id)}{" "}
          <span className="meta">
            {station(change.extraTrain.from)} {minuteTime(change.extraTrain.departure)} → {station(change.extraTrain.to)} {minuteTime(change.extraTrain.arrival)}
          </span>
        </p>
      )}
    </div>
  );
}

function DutyLines({ duty, t, sheet }: { duty: DutyChange; t: Uc001Text; sheet: Sheet }) {
  const tc = t.transport.card;
  const planned = duty.plannedDriver;
  const chosen = duty.valid.find((v) => v.driver === duty.driver);
  return (
    <div className="card-block">
      {duty.status === "openNoValidRelief" ? (
        <p className="notice"><Icon name="alert" />{tc.open}</p>
      ) : duty.driver && (
        <p className="card-line">
          {duty.status === "relief" ? tc.relief(driverName(sheet, duty.driver), duty.duty ?? "", minuteTime(duty.takeover))
            : tc.changed(driverName(sheet, duty.driver), duty.duty ?? "")}
        </p>
      )}
      <dl className="facts card-facts">
        {planned && (
          <>
            <dt>{tc.before}</dt>
            <dd>
              <span>{tc.planned(driverName(sheet, planned.driver), planned.duty)}</span>
              {planned.failed.length > 0 && <span className="meta">{failedList(t, sheet, planned.failed)}</span>}
              {planned.after && duty.status !== "openNoValidRelief" && (
                <span className="meta">{planned.after === "standbyUnchangedTimes" ? tc.afterPlanned.standby
                  : tc.afterPlanned.parks(stationName(sheet, planned.afterPlace ?? ""))}</span>
              )}
            </dd>
          </>
        )}
        {duty.after.length > 0 && (
          <>
            <dt>{tc.after}</dt>
            <dd>
              <Parts parts={duty.after} t={t} sheet={sheet} />
              {duty.signOff && <span className="meta">{tc.signOff(minuteDate(duty.signOff), minuteTime(duty.signOff))}</span>}
            </dd>
          </>
        )}
        {Object.keys(duty.checks).length > 0 && (
          <>
            <dt>{tc.checks}</dt>
            <dd><Checks checks={duty.checks} t={t} sheet={sheet} /></dd>
          </>
        )}
        {chosen && (
          <>
            <dt>{tc.rank}</dt>
            <dd>{tc.rankLine(String(chosen.solverRank), String(duty.valid.length),
              chosen.agentRank === null ? tc.noAgentRank : String(chosen.agentRank))}</dd>
          </>
        )}
        {duty.notProposed.length > 0 && (
          <>
            <dt>{tc.notProposed}</dt>
            <dd>
              <ul className="plain">
                {duty.notProposed.map((n) => (
                  <li key={n.driver}>{driverName(sheet, n.driver)}: <span className="meta">{failedList(t, sheet, n.failed)}</span></li>
                ))}
              </ul>
            </dd>
          </>
        )}
      </dl>
    </div>
  );
}

function BusLines({ buses, t, sheet }: { buses: BusChange; t: Uc001Text; sheet: Sheet }) {
  const tc = t.transport.card.buses;
  const station = (id: string) => stationName(sheet, id);
  const [from, to] = buses.between;
  return (
    <div className="card-block">
      <p className="card-line">{tc.line(companyName(sheet, buses.operator), station(from ?? ""), station(to ?? ""), String(buses.headwayMinutes))}</p>
      <ul className="plain rotations">
        {buses.rotations.map((r) => (
          <li key={r.bus}>
            <details className="trips-drawer">
              <summary>
                <span className="row-title code">{r.bus}</span>
                <span className="meta">
                  {tc.depot(minuteTime(r.leavesDepot), r.trips[0] ? station(r.trips[0].from) : "", minuteTime(r.reachesFirstStop))}
                  {" · "}{tc.trips(String(r.trips.length))}
                </span>
              </summary>
              <ol className="trips">
                {r.trips.map((trip) => (
                  <li key={trip.departure}>
                    <span className="code">{minuteTime(trip.departure)}</span> {station(trip.from)} → {station(trip.to)} <span className="code">{minuteTime(trip.arrival)}</span>
                  </li>
                ))}
              </ol>
            </details>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** One line per card, for the rule-only preview after a failed run. */
function cardSummary(t: Uc001Text, sheet: Sheet, card: PreviewCard) {
  const tc = t.transport.card;
  if (card.train) return trainTitle(t, sheet, card.train);
  if (card.buses) {
    const [from = "", to = ""] = card.buses.between;
    return tc.buses.line(companyName(sheet, card.buses.operator), stationName(sheet, from), stationName(sheet, to),
      String(card.buses.headwayMinutes));
  }
  const duty = card.duty;
  if (!duty?.driver || duty.status === "openNoValidRelief") return tc.open;
  return duty.status === "relief" ? tc.relief(driverName(sheet, duty.driver), duty.duty ?? "", minuteTime(duty.takeover))
    : tc.changed(driverName(sheet, duty.driver), duty.duty ?? "");
}

function cardKind(card: PreviewCard): keyof Uc001Text["transport"]["card"]["kinds"] {
  if (card.train) return "train";
  if (card.buses) return "buses";
  if (card.duty?.status === "openNoValidRelief") return "open";
  return card.duty?.status === "changedDuty" ? "changedDuty" : "relief";
}

function Evidence({ card, shared }: { card: Card; shared: Shared }) {
  const { t, sheet, state } = shared;
  const tc = t.transport.card;
  const optionId = card.duty?.option ?? card.option;
  const option = state.options.find((o) => o.id === card.option);
  const dutyDriver = card.duty?.driver ?? card.duty?.plannedDriver?.driver ?? null;
  const driver = dutyDriver ? sheet.drivers.find((d) => d.id === dutyDriver) : undefined;
  if (!optionId && !driver?.duty) return null;
  return (
    <div className="card-sources">
      <span className="meta">{tc.sources}</span>
      {optionId && (
        <details className="source-drawer">
          <summary>{tc.option(optionId)}</summary>
          {option ? (
            <dl className="facts">
              <dt>{tc.solverRank}</dt><dd>{option.solverRank}</dd>
              <dt>{tc.cost}</dt><dd>{option.cost}</dd>
              <dt>{tc.change}</dt><dd><TrainLines change={option.change} t={t} sheet={sheet} /></dd>
            </dl>
          ) : <p className="meta">{tc.reliefOption}</p>}
        </details>
      )}
      {driver?.duty && (
        <details className="source-drawer">
          <summary>{tc.duty(driver.duty.id, driver.name)}</summary>
          <p className="meta">
            {tc.dutyFrame(minuteTime(driver.duty.signOn), stationName(sheet, driver.duty.signOnPlace),
              minuteTime(driver.duty.signOff), stationName(sheet, driver.duty.signOffPlace))}
          </p>
          {driver.duty.parts ? <Parts parts={driver.duty.parts} t={t} sheet={sheet} /> : <p className="meta">{tc.noParts}</p>}
        </details>
      )}
    </div>
  );
}

/** The reasons a person can give: the case's preset, an own text, or none. */
function RejectForm({ card, action, shared, review, onClose }: {
  card: Card; action: Action; shared: Shared; review: Review; onClose: () => void;
}) {
  const { t, sheet, busy } = shared;
  const tr = t.transport.reject;
  const presets = sheet.presets?.rejectionReasons.filter((r) => r.target === card.id) ?? [];
  const [choice, setChoice] = useState(presets[0]?.id ?? "none");
  const [own, setOwn] = useState("");
  const name = useId();
  const ids = { legend: useId(), hint: useId(), mode: useId() };
  const first = useRef<HTMLInputElement>(null);
  const text = useRef<HTMLTextAreaElement>(null);
  useEffect(() => first.current?.focus(), []);
  useEffect(() => {
    if (choice === "own") text.current?.focus();
  }, [choice]);
  const ready = choice !== "own" || own.trim().length > 0;
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!ready || busy !== null) return;
    review.onReview(action, choice === "none" ? undefined : choice === "own" ? own.trim() : choice);
  }
  function escape(event: KeyboardEvent) {
    if (event.key !== "Escape") return;
    event.stopPropagation();
    onClose();
  }
  const option = (value: string, label: ReactNode, index: number) => (
    <label key={value} className="option">
      <input ref={index === 0 ? first : undefined} type="radio" name={name} value={value} checked={choice === value}
        disabled={busy !== null} onChange={() => setChoice(value)} />
      <span>{label}</span>
    </label>
  );
  return (
    <form className="reject-form" aria-labelledby={ids.legend} aria-describedby={ids.mode} onSubmit={submit}
      onKeyDown={escape}>
      <fieldset>
        <legend id={ids.legend}>{tr.legend(card.id)}</legend>
        {presets.map((p, index) => option(p.id, (
          <><q lang={p.language}>{p.text}</q> <span className="chip">{t.report.original}</span></>
        ), index))}
        {option("own", tr.own, presets.length)}
        {choice === "own" && (
          <div className="field">
            <textarea ref={text} aria-label={tr.own} aria-describedby={ids.hint} rows={2} maxLength={300} value={own}
              disabled={busy !== null} onChange={(e) => setOwn(e.target.value)} />
            <span id={ids.hint} className="field-hint">
              <span>{tr.ownHint}</span><span className="code" aria-hidden="true">{own.length}/300</span>
            </span>
          </div>
        )}
        {option("none", tr.none, presets.length + 1)}
      </fieldset>
      <p id={ids.mode} className="meta">{tr.modes[review.mode]}</p>
      <div className="card-actions">
        <button type="submit" className="act compact primary" disabled={!ready || busy !== null}
          aria-busy={busy === `alternative:${card.id}`}>{tr.submit}</button>
        <button type="button" className="act compact" disabled={busy !== null} onClick={onClose}>{tr.cancel}</button>
      </div>
    </form>
  );
}

/** A card whose reject or request still waits for its alternative: running, failed or not asked yet. */
function OpenAlternative({ card, shared, review }: { card: Card; shared: Shared; review: Review }) {
  const { t, state, entries, busy } = shared;
  const tr = t.transport.reject;
  const pending = state.pending;
  if (!pending || pending.target !== card.id) return null;
  if (busy === `alternative:${card.id}`) {
    return (
      <div className="open-alternative">
        <p className="meta" role="status">{tr.running(card.id)}</p>
        <div className="skeleton" aria-hidden="true"><span /><span /><span /></div>
      </div>
    );
  }
  const error = review.planError?.request === "alternative" ? review.planError : null;
  const withdrawable = entries.at(-1)?.event.seq === pending.seq;
  return (
    <div className="open-alternative">
      {error ? <p className="notice" role="alert"><Icon name="alert" />{planMessage(t, error)}</p>
        : <p className="meta">{tr.open(card.id)}</p>}
      <div className="card-actions">
        {error?.code !== "notRecorded" && (
          <button type="button" className="act compact" disabled={busy !== null} onClick={review.onPlan}>
            <Icon name="refresh" />{tr.retry}
          </button>
        )}
        {withdrawable && (
          <button type="button" className="act compact" disabled={busy !== null} onClick={review.onWithdraw}>
            {tr.withdraw[pending.kind]}
          </button>
        )}
      </div>
    </div>
  );
}

function CardView({ card, bundle, shared, review }: { card: Card; bundle: Bundle; shared: Shared; review: Review }) {
  const { t, sheet, entries, allowed, busy } = shared;
  const tc = t.transport.card;
  const heading = useId();
  const accept = allowed("accept", card.id, bundle.owner);
  const reject = allowed("reject", card.id, bundle.owner);
  const ask = allowed("askAlternative", card.id, bundle.owner);
  const [rejecting, setRejecting] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!reject) setRejecting(false);
  }, [reject]);
  function close() {
    setRejecting(false);
    requestAnimationFrame(() => opener.current?.focus());
  }
  const acceptedAt = card.status === "accepted" ? actedAt(entries, "accept", card.id) : undefined;
  const preset = card.reason?.preset ? sheet.presets?.rejectionReasons.find((r) => r.id === card.reason?.preset) : undefined;
  const reason = preset?.text ?? card.reason?.note ?? null;
  return (
    <article className="card" data-status={card.status} data-kind={cardKind(card)} aria-labelledby={heading}>
      <div className="card-head">
        <h3 id={heading}><span className="code">{card.id}</span> · {tc.kinds[cardKind(card)]}</h3>
        <span className="chip" data-status={card.status}>
          {card.status === "accepted" && <Icon name="check" />}
          {acceptedAt ? tc.acceptedAt(minuteTime(acceptedAt)) : tc.status[card.status]}
        </span>
      </div>
      {card.replaces && <p className="meta">{tc.replaces(card.replaces)}</p>}
      <Explanation card={card} shared={shared} />
      {card.train && <TrainLines change={card.train} t={t} sheet={sheet} />}
      {card.duty && <DutyLines duty={card.duty} t={t} sheet={sheet} />}
      {card.buses && <BusLines buses={card.buses} t={t} sheet={sheet} />}
      {reason && (
        <p className="meta">
          {tc.reason}: <q lang={preset?.language ?? undefined}>{reason}</q> <span className="chip">{t.report.original}</span>
        </p>
      )}
      <Evidence card={card} shared={shared} />
      <OpenAlternative card={card} shared={shared} review={review} />
      {rejecting && reject ? (
        <RejectForm card={card} action={reject} shared={shared} review={review} onClose={close} />
      ) : (accept || reject || ask) && (
        <div className="card-actions">
          {accept && <ActionButton action={accept} shared={shared} compact>{tc.accept}</ActionButton>}
          {reject && (
            <button ref={opener} type="button" className="act compact" disabled={busy !== null}
              aria-expanded="false" onClick={() => setRejecting(true)}>{tc.reject}</button>
          )}
          {ask && (
            <button type="button" className="act compact" disabled={busy !== null}
              aria-busy={busy === `alternative:${card.id}`} onClick={() => review.onReview(ask)}>{tc.askAlternative}</button>
          )}
        </div>
      )}
    </article>
  );
}

function BundlePanel({ bundle, shared, review }: { bundle: Bundle; shared: Shared; review: Review }) {
  const { t, sheet, state, who, allowed } = shared;
  const tb = t.transport.bundle;
  const current = bundle.cards.map((id) => state.cards.find((c) => c.id === id)).filter((c): c is Card => !!c);
  const earlier = state.cards.filter((c) => c.bundle === bundle.id && !bundle.cards.includes(c.id));
  const signOff = allowed("signOff", bundle.id, bundle.owner);
  const id = sections.bundle(bundle.id);
  return (
    <section id={id} className="panel bundle" tabIndex={-1} aria-labelledby={`${id}-h`} data-status={bundle.status}>
      <div className="panel-head">
        <h2 id={`${id}-h`}>{tb.heading(bundle.id)}</h2>
        <span className="chip" data-status={bundle.status}>
          {bundle.status === "runnable" && <Icon name="check" />}{tb.status[bundle.status]}
        </span>
      </div>
      <p className="meta">
        {who(bundle.owner)}
        {bundle.signedOffAt && <> · {tb.signedOffAt(minuteTime(bundle.signedOffAt))}</>}
      </p>
      {current.map((card) => <CardView key={card.id} card={card} bundle={bundle} shared={shared} review={review} />)}
      {earlier.length > 0 && (
        <details className="earlier">
          <summary>{tb.earlier(String(earlier.length))}</summary>
          {earlier.map((card) => <CardView key={card.id} card={card} bundle={bundle} shared={shared} review={review} />)}
        </details>
      )}
      {bundle.planCheck.length > 0 && (
        <ul className="plain">
          {bundle.planCheck.map((f) => (
            <li key={`${f.code}-${f.value}`} className="notice">
              <Icon name="alert" />
              {tb.checkFailed[f.code](f.cards.join(", "), f.code === "driverUsedTwice" ? driverName(sheet, f.value) : f.value)}
            </li>
          ))}
        </ul>
      )}
      <p className="meta">
        {bundle.needs.length === 0 ? tb.noNeeds : bundle.needs.map((need) =>
          state.confirmations.includes(need) ? tb.needConfirmed(need) : tb.needOpen(need)).join(" · ")}
        {bundle.needs.length > 0 && <> · {tb.confirmedBy(who("trainController"))}</>}
      </p>
      <ReviewerNote who={who(bundle.owner)} action={tb.reviewAction} />
      {signOff && <div><ActionButton action={signOff} shared={shared}>{tb.signOff(bundle.id)}</ActionButton></div>}
    </section>
  );
}

function PlanPanel({ shared }: { shared: Shared }) {
  const { t, state, who, allowed } = shared;
  const tp = t.transport.plan;
  const plan = state.plan;
  if (!plan) return null;
  return (
    <section id={sections.plan} className="panel" tabIndex={-1} aria-labelledby={`${sections.plan}-h`}>
      <div className="panel-head">
        <h2 id={`${sections.plan}-h`}>{tp.heading}</h2>
        <span className="chip" data-status={plan.status}>
          {plan.status === "approved" && <Icon name="check" />}{tp.status[plan.status]}
        </span>
      </div>
      <ul className="plain bundle-summary">
        {state.bundles.map((b) => (
          <li key={b.id}>
            <button type="button" className="ref" onClick={() => focusSection(sections.bundle(b.id))}>{b.id}</button>
            <span className="meta">{t.transport.bundle.status[b.status]}</span>
          </li>
        ))}
      </ul>
      {state.heldPaths.length > 0 && <p className="meta">{tp.held(state.heldPaths.join(", "))}</p>}
      {state.notes.map((note) => (
        <p key={`${note.code}-${note.value}`} className="notice"><Icon name="alert" />{tp.notes[note.code](note.value)}</p>
      ))}
      <h3>{tp.approvals}</h3>
      <ul className="rows">
        {plan.owners.map((role) => {
          const at = plan.approvals[role];
          const approve = allowed("approvePlan", null, role);
          return (
            <li key={role}>
              <span className="row-title">{who(role)}</span>
              <span className="row-status">
                {at ? <span className="chip ok"><Icon name="check" />{tp.approvedAt(minuteTime(at))}</span>
                  : approve ? <ActionButton action={approve} shared={shared} compact>{tp.approve}</ActionButton>
                    : <span className="meta">{tp.notYet}</span>}
              </span>
            </li>
          );
        })}
      </ul>
      {plan.status === "open" && !allowed("approvePlan") && <p className="meta">{tp.waiting}</p>}
    </section>
  );
}

function BaysPanel({ shared }: { shared: Shared }) {
  const { t, sheet, state, who, allowed } = shared;
  const tb = t.transport.bays;
  const presets = sheet.presets?.bayAssignments ?? [];
  const offered = presets.map((p) => ({ preset: p, action: allowed("assignBay", p.id) })).filter((o) => o.action);
  if (state.bays.length === 0 && offered.length === 0) return null;
  return (
    <section id={sections.bays} className="panel" tabIndex={-1} aria-labelledby={`${sections.bays}-h`}>
      <h2 id={`${sections.bays}-h`}>{tb.heading}</h2>
      {state.bays.length > 0 ? (
        <ul className="plain">
          {state.bays.map((b) => (
            <li key={b.id}>{tb.assigned(stationName(sheet, b.station), b.bay, b.start)} <span className="meta">· {minuteTime(b.at)}</span></li>
          ))}
        </ul>
      ) : <p className="meta">{tb.none}</p>}
      <ReviewerNote who={who("replacementBusDispatcher")} action={tb.reviewAction} />
      {offered.map(({ preset, action }) => action && (
        <div key={preset.id}>
          <ActionButton action={action} shared={shared}>{tb.assign(stationName(sheet, preset.station), preset.bay, preset.from)}</ActionButton>
        </div>
      ))}
    </section>
  );
}

function RuleOnlyPanel({ shared }: { shared: Shared }) {
  const { t, state, sheet } = shared;
  const tr = t.transport.ruleOnly;
  const heading = useId();
  const ruleOnly = state.ruleOnly;
  if (!ruleOnly) return null;
  const relief = (option: string | null) => {
    if (!option) return "–";
    const driver = state.cards.find((c) => c.duty?.valid.some((v) => v.option === option))
      ?.duty?.valid.find((v) => v.option === option)?.driver;
    return driver ? `${driverName(sheet, driver)} (${option})` : option;
  };
  const rank = (option: string | null) => state.options.find((o) => o.id === option)?.solverRank;
  return (
    <section className="panel" aria-labelledby={heading}>
      <div className="panel-head">
        <h2 id={heading}>{tr.heading}</h2>
        <p className="meta">{tr.intro}</p>
      </div>
      <div className="table-scroll">
        <table className="compare-table">
          <thead>
            <tr>
              <th scope="col">{tr.columns.conflict}</th>
              <th scope="col">{tr.columns.solver}</th>
              <th scope="col">{tr.columns.agent}</th>
              <th scope="col">{tr.columns.result}</th>
            </tr>
          </thead>
          <tbody>
            {ruleOnly.comparison.map((row) => (
              <tr key={row.conflict} data-differs={row.differs ? "true" : undefined}>
                <th scope="row">{row.conflict}</th>
                <td>
                  <span className="code">{row.solverOption ?? "–"}</span>
                  {rank(row.solverOption) !== undefined && <span className="meta"> · {tr.rank(String(rank(row.solverOption)))}</span>}
                  {row.solverRelief && <span className="meta block">{relief(row.solverRelief)}</span>}
                </td>
                <td>
                  <span className="code">{row.agentOption ?? "–"}</span>
                  {row.agentRelief && <span className="meta block">{relief(row.agentRelief)}</span>}
                </td>
                <td>
                  {row.differs ? tr.differs : tr.same}
                  {row.accepted && <span className="meta block">{tr.accepted}</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="meta">{tr.summary(String(ruleOnly.reorders), String(ruleOnly.accepted), String(ruleOnly.comparison.length))}</p>
    </section>
  );
}

/** After a failed initial run: the rule-only cards, labelled as a preview and never offered for review. */
function PreviewPanel({ cards, shared }: { cards: PreviewCard[]; shared: Shared }) {
  const { t, sheet } = shared;
  const tp = t.transport.agent.preview;
  const heading = useId();
  return (
    <section className="panel preview" aria-labelledby={heading}>
      <div className="panel-head">
        <h2 id={heading}>{tp.heading}</h2>
      </div>
      <p className="meta">{tp.note}</p>
      <ul className="plain preview-cards">
        {cards.map((card) => (
          <li key={card.id}>
            <span className="code">{card.id}</span>
            <span className="meta">{t.transport.card.kinds[cardKind(card)]}</span>
            <span>{cardSummary(t, sheet, card)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

const alternativeNotes = ["reasonNotInterpreted", "invalidConstraint", "noConstraint", "noReason"] as const;

function AgentPanel({ props, shared }: { props: TransportProps; shared: Shared }) {
  const { state, sheet, entries, planTraces, busy, planError, mode, onPlan } = props;
  const { t, who } = shared;
  const ta = t.transport.agent;
  const hub = messages[props.language];
  const heading = useId();
  const results = entries.flatMap(({ event }) =>
    event.kind === "planResult" && event.plan ? [{ seq: event.seq, at: event.at, plan: event.plan }] : []);
  const initial = results.find((r) => r.plan.request === "initial")?.plan;
  const alternatives = results.filter((r) => r.plan.request === "alternative");
  const last = results.at(-1);
  const traced = results.findLast((r) => (planTraces[r.seq]?.length ?? 0) > 0);
  const initialError = planError?.request === "initial" ? planError : null;
  const runLabel = (plan: PlanReport) => plan.run === "solver" ? ta.solverRun
    : plan.mode === "offline" ? t.vision.preAuthored : t.vision.runLabel(plan.run);
  const rank = (option: string) => state.options.find((o) => o.id === option)?.solverRank;
  const answered = (seq: number) => entries.find((e) => e.event.seq === seq)?.event;
  /** Why an alternative has no constraint, from its trace, or from the request when the trace is gone. */
  const note = (seq: number, plan: PlanReport) => {
    const codes = (planTraces[seq] ?? []).map((step) => step.code);
    const found = alternativeNotes.find((code) => codes.includes(code));
    if (found) return ta.notes[found];
    const request = plan.answers ? answered(plan.answers) : undefined;
    return request && request.reason === undefined ? ta.notes.noReason : null;
  };
  const cardsTotal = state.cards.filter((c) => c.status !== "replaced" && c.status !== "withdrawn").length;
  const accepted = state.cards.filter((c) => c.status === "accepted").length;
  const approvedAt = state.plan?.status === "approved"
    ? Object.values(state.plan.approvals).sort().at(-1) : undefined;
  const status = approvedAt ? ta.approved(minuteTime(approvedAt))
    : accepted > 0 ? ta.progress(String(accepted), String(cardsTotal)) : ta.pending;
  const reliefName = (option: string) => {
    const driver = state.cards.flatMap((c) => c.duty?.valid ?? []).find((v) => v.option === option)?.driver;
    return driver ? driverName(sheet, driver) : option;
  };
  return (
    <section className="review agent" tabIndex={-1} aria-labelledby={heading} aria-busy={busy === "plan"}>
      <div className="review-head">
        <span className="ai-label">{hub.draft}</span>
        {last && <span className="meta">{runLabel(last.plan)} · {minuteTime(last.at)}</span>}
      </div>
      <h2 id={heading}>{ta.heading}</h2>
      {!initial && !state.plan && (
        <div className="review-body">
          <p>{ta.intro}</p>
          {busy === "plan" ? (
            <div className="skeleton" role="status">
              <span className="visually-hidden">{ta.running}</span>
              <span /><span /><span />
            </div>
          ) : state.closure ? (
            <div>
              <button type="button" className="act primary" onClick={onPlan} disabled={busy !== null}>
                {initialError ? <><Icon name="refresh" />{ta.retry}</> : ta.run}
              </button>
            </div>
          ) : <p className="meta">{ta.afterClosure}</p>}
          {initialError && (
            <p className="notice" role="alert"><Icon name="alert" />{planMessage(t, initialError)}</p>
          )}
          <p className="meta">{t.frame.modeNote[mode]}</p>
        </div>
      )}
      {initial && (
        <div className="review-body">
          <h3>{ta.choices}</h3>
          <ul className="plain choices">
            {initial.choices.map((choice) => (
              <li key={choice.conflict}>
                <span className="row-title">{choice.conflict}</span>
                <span>
                  <span className="code">{choice.option}</span>
                  {rank(choice.option) !== undefined && <span className="meta"> · {ta.solverRank(String(rank(choice.option)))}</span>}
                </span>
                {choice.reliefOrder.length > 0 && (
                  <span className="meta block">{ta.reliefOrder(choice.reliefOrder.map(reliefName).join(" → "))}</span>
                )}
                {choice.reason && <span className="meta block">{ta.reason} <span className="code">{choice.reason}</span></span>}
              </li>
            ))}
          </ul>
          {alternatives.length > 0 && (
            <>
              <h3>{ta.alternatives}</h3>
              <ul className="plain">
                {alternatives.map(({ seq, at, plan }) => {
                  const request = plan.answers ? answered(plan.answers) : undefined;
                  const why = plan.constraint ? null : note(seq, plan);
                  return (
                    <li key={seq}>
                      {ta.alternative(request?.target ?? "", minuteTime(at))}
                      <span className="meta"> · {runLabel(plan)}</span>
                      {plan.constraint && (
                        <span className="meta block">
                          {plan.constraint.kind === "excludeDriver" ? ta.excludeDriver(driverName(sheet, plan.constraint.driver))
                            : ta.excludePath(plan.constraint.path)}
                        </span>
                      )}
                      {why && <span className="meta block">{why}</span>}
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </div>
      )}
      <ExplainStatus shared={shared} perspective="transport" />
      <div className="sources">
        <span>{hub.sources}</span>
        <span className="source-static">{ta.sources}</span>
      </div>
      <div className="review-foot">
        <p className="reviewer">
          <span>{hub.review} <strong>{transportRoles.map((r) => sheet.roles.find((x) => x.id === r)?.person ?? r).join(", ")}</strong></span>
          <span>{ta.reviewAction}</span>
          <span className="decision">{hub.decisionSupport}</span>
        </p>
        <p className="review-status" role="status" data-status={accepted > 0 || approvedAt ? "reviewed" : "pending"}>{status}</p>
        {state.closure && <p className="meta">{ta.closure(segmentName(sheet, state.closure.segment), minuteTime(state.closure.from), who(state.closure.decidedBy))}</p>}
      </div>
      {traced && (
        <details className="trace">
          <summary>
            {t.vision.trace} · {traced.plan.request === "initial" ? ta.initialRun
              : ta.alternative(traced.plan.answers ? answered(traced.plan.answers)?.target ?? "" : "", minuteTime(traced.at))}
          </summary>
          <ol>
            {planTraces[traced.seq]!.map((step, index) => (
              <li key={index}>
                <span>{ta.traceSteps[step.step] ?? step.step}</span>
                <span className="code">{step.code}</span>
                {Object.entries(step.values).map(([key, value]) => (
                  <span key={key} className="code">{key} {String(value)}</span>
                ))}
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}

/** The Transport perspective: the dispatchers' card board next to the planning agent's draft. */
export function Transport(props: TransportProps) {
  const { sheet, state } = props;
  const shared = makeShared(props);
  const { t } = shared;
  const resolve: Resolve = (source) => {
    const bundle = /^bundle (\S+)/.exec(source)?.[1];
    if (bundle) return () => focusSection(sections.bundle(bundle));
    if (source.startsWith("bay assignment")) return () => focusSection(sections.bays);
    return null;
  };
  if (!sheet.presets) {
    return (
      <section className="panel" aria-labelledby="uc001-transport">
        <h2 id="uc001-transport">{t.transport.heading}</h2>
        <p>{t.transport.noPreset}</p>
        <p className="meta">{t.closure.none(shared.who("trainController"), shared.who("onCallCoordinator"))}</p>
      </section>
    );
  }
  const preview = props.planError?.request === "initial" ? props.planError.preview : [];
  const board: ReactNode = state.bundles.length > 0
    ? state.bundles.map((bundle) => <BundlePanel key={bundle.id} bundle={bundle} shared={shared} review={props} />)
    : preview.length > 0 ? <PreviewPanel cards={preview} shared={shared} /> : (
      <section className="panel" aria-labelledby="uc001-transport">
        <h2 id="uc001-transport">{t.transport.heading}</h2>
        <p>{state.closure ? t.transport.waitingForPlan : t.transport.beforeClosure(shared.who("trainController"))}</p>
      </section>
    );
  return (
    <div className="split transport">
      <div className="stack">
        <PlanPanel shared={shared} />
        {board}
        <BaysPanel shared={shared} />
        <Packages shared={shared} perspective="transport" resolve={resolve} />
        <RuleOnlyPanel shared={shared} />
      </div>
      <AgentPanel props={props} shared={shared} />
    </div>
  );
}
