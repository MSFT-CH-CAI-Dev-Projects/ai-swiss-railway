import { useId, useState, type ReactNode } from "react";
import { Icon } from "../components";
import { swissDelay, swissNumber } from "../format";
import { messages, type Language } from "../messages";
import { snapshotUrl } from "./client";
import { actedAt, minuteTime, type Entry } from "./log";
import { text, type Uc001Text } from "./text";
import type {
  Action, Bundle, Card, Facts, Mode, PackageField, Region, RoleId, Sheet, State, TraceStep,
} from "./types";

export const sections = {
  record: "uc001-record",
  closure: "uc001-closure",
  report: "uc001-report",
  packages: "uc001-packages",
} as const;

export type InfrastructureProps = {
  language: Language;
  sheet: Sheet;
  state: State;
  entries: Entry[];
  mode: Mode;
  trace: TraceStep[];
  busy: string | null;
  visionError: string | null;
  selected: string | null;
  onSelect: (id: string) => void;
  onVision: () => void;
  onAction: (action: Action) => void;
};

type Shared = Pick<InfrastructureProps, "language" | "sheet" | "state" | "entries" | "busy" | "onAction"> & {
  t: Uc001Text;
  who: (role: RoleId) => string;
  allowed: (kind: Action["kind"], target?: string | null, role?: RoleId) => Action | undefined;
};

export const actionKey = (action: Action) => `${action.kind}:${action.target ?? ""}:${action.role ?? ""}`;

function focusSection(id: string) {
  document.getElementById(id)?.focus();
}

function stationName(sheet: Sheet, id: string) {
  return sheet.stations.find((station) => station.id === id)?.name ?? id;
}

function segmentName(sheet: Sheet, id: string) {
  const segment = sheet.segments.find((s) => s.id === id);
  return segment ? `${segment.from} – ${segment.to}` : id;
}

function recordValue(t: Uc001Text, value: unknown): ReactNode {
  if (typeof value === "number") return swissNumber(value);
  if (typeof value === "boolean") return t.alarm.video;
  const raw = String(value);
  const label = t.alarm.values[raw];
  return label ?? <span lang="en">{raw}</span>;
}

function leaf(record: Record<string, unknown>, path: string): unknown {
  return path.split(".").reduce<unknown>(
    (node, key) => (node && typeof node === "object" ? (node as Record<string, unknown>)[key] : undefined),
    record,
  );
}

const recordFields = [
  "location.line", "location.km", "location.track", "location.accessPoint", "eventClass", "objectClass",
  "deviceConfidence", "gaugeIntrusion", "overheadLineContact", "conditions.light",
  "conditions.precipitation", "conditions.wind", "snapshot.takenAt", "videoRetainedOnDevice",
];

function evidenceItems(state: State) {
  const vision = state.vision;
  if (!vision) return [];
  return [
    ...vision.observations.map((o) => ({ ...o, kind: "observation" as const })),
    ...(vision.cannotSee ?? []).map((u) => ({ ...u, kind: "unknown" as const })),
  ];
}

function itemTitle(t: Uc001Text, state: State, id: string) {
  const item = evidenceItems(state).find((i) => i.id === id);
  if (!item) return id;
  if (item.kind === "unknown") return t.unknownItems[item.item];
  return t.observation[item.type](item.object ? t.objects[item.object] : t.someObject);
}

function Snapshot({ sheet, state, selected, t }: { sheet: Sheet; state: State; selected: string | null; t: Uc001Text }) {
  const [size, setSize] = useState<[number, number] | null>(null);
  const [failed, setFailed] = useState(false);
  const region: Region | null = evidenceItems(state).find((i) => i.id === selected)?.region ?? null;
  if (!sheet.snapshotAvailable || failed) {
    return (
      <figure className="snapshot">
        <div className="snapshot-missing"><Icon name="image" /><span>{t.alarm.noSnapshot}</span></div>
      </figure>
    );
  }
  return (
    <figure className="snapshot">
      <div className="snapshot-frame">
        <img src={snapshotUrl(sheet.id)} alt={t.alarm.snapshot}
          onLoad={(event) => setSize([event.currentTarget.naturalWidth, event.currentTarget.naturalHeight])}
          onError={() => setFailed(true)} />
        {size && region && (
          <svg viewBox={`0 0 ${size[0]} ${size[1]}`} preserveAspectRatio="none" aria-hidden="true">
            <rect x={region[0]} y={region[1]} width={region[2]} height={region[3]} />
          </svg>
        )}
      </div>
      <figcaption>{t.alarm.snapshot} · {t.alarm.aiMade}</figcaption>
    </figure>
  );
}

function Alarm({ sheet, state, selected, t }: { sheet: Sheet; state: State; selected: string | null; t: Uc001Text }) {
  const heading = useId();
  const alert = sheet.alert;
  const cited = new Map<string, string[]>();
  for (const item of evidenceItems(state)) {
    if (item.recordField) cited.set(item.recordField, [...(cited.get(item.recordField) ?? []), item.id]);
  }
  const selectedField = evidenceItems(state).find((i) => i.id === selected)?.recordField;
  return (
    <section className="panel" aria-labelledby={heading}>
      <div className="panel-head">
        <h2 id={heading}>{t.alarm.heading(alert.detector)}</h2>
        <p className="meta">
          <time>{alert.raisedAt}</time> · <span className="code">{alert.alertId}</span>
        </p>
      </div>
      <div className="alarm-body">
        <Snapshot key={sheet.id} sheet={sheet} state={state} selected={selected} t={t} />
        <div id={sections.record} className="record" tabIndex={-1}>
          <h3>{t.alarm.record}</h3>
          <dl>
            {recordFields.map((field) => {
              const ids = cited.get(field);
              return (
                <div key={field} data-cited={ids ? "true" : undefined}
                  data-selected={selectedField === field ? "true" : undefined}>
                  <dt>{t.alarm.fields[field] ?? field}</dt>
                  <dd>
                    {recordValue(t, leaf(alert, field))}
                    {ids && <span className="chip ai">{t.alarm.cited(ids.join(", "))}</span>}
                  </dd>
                </div>
              );
            })}
          </dl>
        </div>
      </div>
    </section>
  );
}

function VisionPanel({ props, shared }: { props: InfrastructureProps; shared: Shared }) {
  const { state, sheet, mode, trace, busy, visionError, selected, onSelect, onVision, language, entries } = props;
  const { t, who } = shared;
  const hub = messages[language];
  const heading = useId();
  const vision = state.vision;
  const locked = !vision && (state.closure !== null || state.contacted.length > 0);
  const onSite = new Map(state.fieldReport?.confirmations.map((c) => [c.target, c.status]) ?? []);
  const site = (id: string) => {
    const status = onSite.get(id);
    return status ? t.vision.onSite[status] : undefined;
  };
  const closedAt = state.closure ? actedAt(entries, "closeSegment") ?? state.closure.from : undefined;
  const contactedAt = actedAt(entries, "markContacted");
  const status = closedAt ? t.vision.reviewed(minuteTime(closedAt))
    : contactedAt ? t.vision.used(minuteTime(contactedAt)) : t.vision.pending;
  const runLabel = vision && (vision.run === "preAuthored" ? t.vision.preAuthored : t.vision.runLabel(vision.run));
  const visionAt = actedAt(entries, "visionResult");

  function evidence(field: string | null, value: string | null, region: Region | null) {
    if (field) {
      const label = t.alarm.fields[field] ?? field;
      const shown = t.alarm.values[value ?? "unknown"] ?? value ?? "unknown";
      return [t.vision.field(label, shown), region ? t.vision.region : null].filter(Boolean).join(" · ");
    }
    return region ? `${t.vision.noField} · ${t.vision.region}` : t.vision.noEvidence;
  }

  return (
    <section className="review vision" tabIndex={-1} aria-labelledby={heading} aria-busy={busy === "vision"}>
      <div className="review-head">
        <span className="ai-label">{hub.draft}</span>
        {runLabel && <span className="meta">{runLabel}{visionAt && ` · ${minuteTime(visionAt)}`}</span>}
      </div>
      <h2 id={heading}>{t.vision.heading}</h2>
      {!vision && (
        <div className="review-body">
          <p>{t.vision.intro}</p>
          {busy === "vision" ? (
            <div className="skeleton" role="status">
              <span className="visually-hidden">{t.vision.running}</span>
              <span /><span /><span />
            </div>
          ) : locked ? (
            <p className="meta">{t.vision.errors.visionLocked}</p>
          ) : (
            <div><button type="button" className="act primary" onClick={onVision} disabled={busy !== null}>
              {t.vision.run}
            </button></div>
          )}
          {visionError && (
            <p className="notice" role="alert"><Icon name="alert" />
              {t.vision.errors[visionError] ?? t.vision.errors.other}
            </p>
          )}
          <p className="meta">{t.frame.modeNote[mode]}</p>
        </div>
      )}
      {vision && (
        <div className="review-body">
          <p className="verdict">{vision.verdict ? t.vision.verdict[vision.verdict] : t.vision.failed}</p>
          <p className="meta">
            {vision.verdict ? t.vision.verdictNote[vision.verdict]
              : vision.failure ? t.vision.failure[vision.failure] : null}
          </p>
          {vision.observations.length > 0 && (
            <>
              <h3>{t.vision.observations}</h3>
              <ul className="evidence-list">
                {vision.observations.map((o) => (
                  <Evidence key={o.id} id={o.id} selected={selected === o.id} onSelect={onSelect}
                    title={t.observation[o.type](o.object ? t.objects[o.object] : t.someObject)}
                    meta={[t.vision.confidence[o.confidence], evidence(o.recordField, o.recordValue, o.region)]}
                    onSite={site(o.id)} />
                ))}
              </ul>
            </>
          )}
          {vision.cannotSee && vision.cannotSee.length > 0 && (
            <>
              <h3>{t.vision.unknowns}</h3>
              <ul className="evidence-list">
                {vision.cannotSee.map((u) => (
                  <Evidence key={u.id} id={u.id} selected={selected === u.id} onSelect={onSelect}
                    title={t.unknownItems[u.item]} meta={[evidence(u.recordField, u.recordValue, u.region)]}
                    onSite={site(u.id)} />
                ))}
              </ul>
            </>
          )}
          {vision.verdict && vision.observations.length === 0 && !vision.cannotSee?.length && (
            <p>{t.vision.noObservations}</p>
          )}
          <p className="visually-hidden" aria-live="polite">{selected ? t.vision.showing(selected) : ""}</p>
        </div>
      )}
      <div className="sources">
        <span>{hub.sources}</span>
        <button type="button" onClick={() => focusSection(sections.record)}>{t.vision.sources.record}</button>
        {sheet.snapshotAvailable && <span className="source-static">{t.vision.sources.snapshot}</span>}
      </div>
      <div className="review-foot">
        <p className="reviewer">
          <span>{hub.review} <strong>{who("trainController")}</strong></span>
          <span>{t.vision.reviewAction}</span>
          <span className="decision">{hub.decisionSupport}</span>
        </p>
        <p className="review-status" role="status" data-status={closedAt || contactedAt ? "reviewed" : "pending"}>
          {status}
        </p>
        {sheet.presets && (
          <div className="review-actions">
            <button type="button" onClick={() => focusSection(sections.closure)}>{t.vision.toClosure}</button>
          </div>
        )}
      </div>
      {trace.length > 0 && vision && (
        <details className="trace">
          <summary>{t.vision.trace}</summary>
          <ol>
            {trace.map((step, index) => (
              <li key={index}>
                <span>{t.vision.traceSteps[step.step]}</span>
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

function Evidence({ id, title, meta, onSite, selected, onSelect }: {
  id: string; title: string; meta: (string | null)[]; onSite: string | undefined;
  selected: boolean; onSelect: (id: string) => void;
}) {
  return (
    <li>
      <button type="button" className="evidence" aria-pressed={selected} onClick={() => onSelect(id)}>
        <span className="evidence-id">{id}</span>
        <span className="evidence-copy">
          <span className="evidence-title">{title}</span>
          <span className="meta">{meta.filter(Boolean).join(" · ")}</span>
          {onSite && <span className="chip ok"><Icon name="check" />{onSite}</span>}
        </span>
      </button>
    </li>
  );
}

function ReviewerNote({ who, action }: { who: string; action: string }) {
  return (
    <p className="reviewer-note"><Icon name="info" /><span><strong>{who}</strong> · {action}</span></p>
  );
}

function ActionButton({ action, shared, children, compact }: {
  action: Action; shared: Shared; children: ReactNode; compact?: boolean;
}) {
  const key = actionKey(action);
  return (
    <button type="button" className={compact ? "act compact" : "act"} disabled={shared.busy !== null}
      aria-busy={shared.busy === key} onClick={() => shared.onAction(action)}>
      {children}
    </button>
  );
}

function Crews({ shared }: { shared: Shared }) {
  const { t, state, sheet, entries, who, allowed } = shared;
  const heading = useId();
  const crews = state.crews;
  const sources = (from: string[]) => from.map((f) => t.alarm.fields[f] ?? f).join(", ");
  if (!crews) return null;
  const required = new Map(crews.requiredSkills.map((s) => [s.skill, s.from]));
  return (
    <section className="panel" tabIndex={-1} aria-labelledby={heading}>
      <div className="panel-head">
        <h2 id={heading}>{t.crews.heading}</h2>
        <p className="meta">{t.crews.meta(crews.accessPoint)} · {t.crews.rule}</p>
      </div>
      {crews.requiredSkills.length > 0 ? (
        <p>
          <span className="meta">{t.crews.needed}: </span>
          {crews.requiredSkills.map((s) => `${t.skills[s.skill]} (${t.crews.from(sources(s.from))})`).join(" · ")}
        </p>
      ) : <p>{t.crews.noneNeeded}</p>}
      {crews.uncoveredSkills.length > 0 && (
        <p className="notice"><Icon name="alert" />
          {t.crews.uncovered(crews.uncoveredSkills.map((s) => t.skills[s]).join(", "))}
        </p>
      )}
      {crews.rows.length > 0 && (
        <div className="table-scroll">
          <table className="crew-table">
            <thead>
              <tr>
                <th scope="col">{t.crews.columns.crew}</th>
                <th scope="col">{t.crews.columns.skills}</th>
                <th scope="col">{t.crews.columns.available}</th>
                <th scope="col">{t.crews.columns.travel}</th>
                <th scope="col">{t.crews.columns.result}</th>
              </tr>
            </thead>
            <tbody>
              {crews.rows.map((row) => {
                const crew = sheet.crews.find((c) => c.id === row.crew);
                const contact = allowed("markContacted", row.crew);
                const contactedAt = state.contacted.includes(row.crew)
                  ? actedAt(entries, "markContacted", row.crew) : undefined;
                return (
                  <tr key={row.crew} data-result={row.result}>
                    <th scope="row">
                      <span className="code">{row.crew}</span>
                      {crew && <span className="meta">{crew.base}</span>}
                    </th>
                    <td>{crew?.skills.map((s) => t.skills[s]).join(", ")}</td>
                    <td>
                      {row.unavailableReason === null ? t.crews.yes
                        : row.unavailableReason === "restAfterNightJob" ? t.crews.rest
                          : t.crews.away(crew?.awayPlace ?? "", crew?.awayUntil ? minuteTime(crew.awayUntil) : "")}
                    </td>
                    <td>{row.travelMinutes === null ? "–" : `${row.travelMinutes} min`}</td>
                    <td className="crew-result">
                      <span className="result-label">
                        {row.result === "suggested" ? t.crews.suggested(String(row.rank))
                          : row.result === "excluded" ? t.crews.excluded : t.crews.notNeeded}
                      </span>
                      {row.covers.length > 0 && (
                        <span className="meta">
                          {t.crews.covers(row.covers.map((s) =>
                            `${t.skills[s]} (${sources(required.get(s) ?? [])})`).join(", "))}
                        </span>
                      )}
                      {contactedAt && (
                        <span className="chip ok"><Icon name="check" />{t.crews.contacted(minuteTime(contactedAt))}</span>
                      )}
                      {contact && <ActionButton action={contact} shared={shared} compact>{t.crews.contact}</ActionButton>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <ReviewerNote who={who("onCallCoordinator")} action={t.crews.reviewAction} />
    </section>
  );
}

function ClosurePanel({ shared }: { shared: Shared }) {
  const { t, state, sheet, who, allowed } = shared;
  const closure = state.closure;
  const preset = sheet.presets?.closure;
  const decide = preset && allowed("closeSegment", preset.id);
  const person = (role: RoleId) => sheet.roles.find((r) => r.id === role)?.person ?? role;
  return (
    <section id={sections.closure} className="panel" tabIndex={-1} aria-labelledby={`${sections.closure}-h`}>
      <h2 id={`${sections.closure}-h`}>{t.closure.heading}</h2>
      {closure ? (
        <dl className="facts">
          <dt>{t.closure.segment}</dt><dd>{segmentName(sheet, closure.segment)}</dd>
          <dt>{t.closure.from}</dt><dd>{minuteTime(closure.from)}</dd>
          <dt>{t.closure.until}</dt><dd>{t.closure.untilFurther}</dd>
          <dt>{t.closure.decidedBy}</dt><dd>{who(closure.decidedBy)}</dd>
          <dt>{t.closure.id}</dt><dd className="code">{closure.id}</dd>
        </dl>
      ) : preset ? (
        <>
          <ReviewerNote who={who(preset.decidedBy)} action={t.closure.noAi} />
          {decide && (
            <div><ActionButton action={decide} shared={shared}>
              {t.closure.decide(segmentName(sheet, preset.segment))}
            </ActionButton></div>
          )}
        </>
      ) : (
        <p>{t.closure.none(person("trainController"), person("onCallCoordinator"))}</p>
      )}
    </section>
  );
}

function FieldReportPanel({ shared }: { shared: Shared }) {
  const { t, state, sheet, who, allowed } = shared;
  const preset = sheet.presets?.fieldReport;
  if (!preset) return null;
  const report = state.fieldReport;
  if (!report && !state.vision) return null;
  const enter = allowed("enterFieldReport", preset.id);
  return (
    <section id={sections.report} className="panel" tabIndex={-1} aria-labelledby={`${sections.report}-h`}>
      <div className="panel-head">
        <h2 id={`${sections.report}-h`}>{t.report.heading}</h2>
        {report && <p className="meta"><span className="code">{report.id}</span> · {report.crew} · {minuteTime(report.at)}</p>}
      </div>
      {report ? (
        <>
          <blockquote lang={report.language}>{report.text}</blockquote>
          <p className="meta"><span className="chip">{t.report.original}</span> {t.report.entered(who("onCallCoordinator"))}</p>
          <ul className="plain">
            {report.confirmations.map((c) => (
              <li key={c.target}>
                <span className="evidence-id">{c.target}</span>
                {itemTitle(t, state, c.target)}{t.report.colon}<strong>{t.report.status[c.status]}</strong>
              </li>
            ))}
          </ul>
        </>
      ) : enter ? (
        <>
          <p>{t.report.expected(preset.crew, minuteTime(preset.at))}</p>
          <div><ActionButton action={enter} shared={shared}>{t.report.enter(preset.id)}</ActionButton></div>
        </>
      ) : (
        <p className="meta">{t.report.waiting}</p>
      )}
    </section>
  );
}

function needCard(state: State, bundle: Bundle, need: string): Card | undefined {
  return state.cards.find((card) => bundle.cards.includes(card.id) && card.train
    && (card.train.path === need || card.train.extraTrain?.id === need));
}

function Confirmations({ shared }: { shared: Shared }) {
  const { t, state, sheet, entries, who, allowed } = shared;
  const heading = useId();
  const rows = state.bundles.flatMap((bundle) => bundle.needs.map((need) => ({ bundle, need })));
  if (rows.length === 0 && state.confirmations.length === 0) return null;
  const station = (id: string) => stationName(sheet, id);
  return (
    <section className="panel" tabIndex={-1} aria-labelledby={heading}>
      <h2 id={heading}>{t.confirm.heading}</h2>
      <ReviewerNote who={who("trainController")} action={t.confirm.intro(who("trainController"))} />
      <ul className="rows">
        {rows.map(({ bundle, need }) => {
          const train = needCard(state, bundle, need)?.train;
          const extra = train?.extraTrain?.id === need ? train.extraTrain : null;
          const route = extra
            ? `${station(extra.from)} ${minuteTime(extra.departure)} → ${station(extra.to)} ${minuteTime(extra.arrival)}`
            : train?.departure && train.arrival
              ? `${station(train.departure.station)} ${minuteTime(train.departure.time)} (${swissDelay(train.departure.delayMinutes)}) → ${station(train.arrival.station)} ${minuteTime(train.arrival.time)}`
              : null;
          const confirmed = state.confirmations.includes(need);
          const at = confirmed ? actedAt(entries, "confirm", need) : undefined;
          const confirm = allowed("confirm", need);
          return (
            <li key={`${bundle.id}-${need}`}>
              <span>
                <span className="row-title">{extra ? t.confirm.extra(need) : t.confirm.path(need, train?.train ?? "")}</span>
                {route && <span className="meta">{route}</span>}
                <span className="meta">{t.confirm.bundle(bundle.id, who(bundle.owner))}</span>
              </span>
              <span className="row-status">
                {confirmed ? (
                  <span className="chip ok"><Icon name="check" />{t.confirm.confirmed(at ? minuteTime(at) : "")}</span>
                ) : confirm ? (
                  <ActionButton action={confirm} shared={shared} compact>{t.confirm.confirm}</ActionButton>
                ) : (
                  <span className="meta">{t.confirm.waiting(who(bundle.owner))}</span>
                )}
              </span>
            </li>
          );
        })}
      </ul>
      {state.releasedHolds.length > 0 && (
        <p className="meta">{state.releasedHolds.map((path) => t.confirm.released(path)).join(" · ")}</p>
      )}
    </section>
  );
}

function sourceTarget(source: string): { section: string } | { observation: string } | null {
  if (source.startsWith("closure ")) return { section: sections.closure };
  if (source.startsWith("field report ")) return { section: sections.report };
  if (source.startsWith("alert ")) return { section: sections.record };
  const observation = /^observation (O\d+)/.exec(source);
  return observation?.[1] ? { observation: observation[1] } : null;
}

function References({ items, onSelect }: { items: string[]; onSelect: (id: string) => void }) {
  return (
    <span className="refs">
      {items.map((item) => {
        const target = sourceTarget(item);
        if (!target) return <span key={item} className="ref" lang="en">{item}</span>;
        return (
          <button key={item} type="button" className="ref" lang="en" onClick={() => {
            if ("section" in target) focusSection(target.section);
            else onSelect(target.observation);
          }}>{item}</button>
        );
      })}
    </span>
  );
}

function PackageFacts({ facts, changed, t, onSelect }: {
  facts: Facts; changed: PackageField[]; t: Uc001Text; onSelect: (id: string) => void;
}) {
  const row = (field: PackageField | "sources", value: ReactNode) => (
    <div key={field} data-changed={field !== "sources" && changed.includes(field) ? "true" : undefined}>
      <dt>
        {field === "sources" ? t.packages.sources : t.packages.fields[field]}
        {field !== "sources" && changed.includes(field) && <span className="chip">{t.packages.changed}</span>}
      </dt>
      <dd>{value}</dd>
    </div>
  );
  const [from, to] = facts.serviceSegment.noTrainsBetween;
  return (
    <dl className="package-facts">
      {row("cause", facts.cause ? <span lang="en">{facts.cause}</span> : t.packages.noCause)}
      {row("causeStatus", t.packages.status[facts.causeStatus])}
      {row("causeBasis", <References items={facts.causeBasis} onSelect={onSelect} />)}
      {row("closedTrackSection", <span lang="en">{facts.closedTrackSection}</span>)}
      {row("serviceSegment", (
        <>
          {from && to && <span>{t.packages.noTrains(from, to)}</span>}
          {facts.serviceSegment.through && <span lang="en"> · {facts.serviceSegment.through}</span>}
        </>
      ))}
      {row("reopeningForecast", t.packages.noForecast)}
      {row("replacement", facts.replacement.length === 0 ? t.packages.noReplacement : facts.replacement.map((r) =>
        [t.packages.bay(r.stop, r.bay, r.from), r.until ? t.packages.bayUntil(r.until) : null].filter(Boolean).join(" ")).join("; "))}
      {row("sources", <References items={facts.sources} onSelect={onSelect} />)}
    </dl>
  );
}

function Packages({ shared, onSelect }: { shared: Shared; onSelect: (id: string) => void }) {
  const { t, state, sheet, who, allowed } = shared;
  if (!sheet.presets) return null;
  const { draft, approved } = state.packages;
  if (!draft && approved.length === 0) return null;
  return (
    <section id={sections.packages} className="panel" tabIndex={-1} aria-labelledby={`${sections.packages}-h`}>
      <div className="panel-head">
        <h2 id={`${sections.packages}-h`}>{t.packages.heading}</h2>
        <p className="meta">{t.packages.note}</p>
      </div>
      {draft && (
        <article className="package" aria-label={t.packages.draft(draft.packageId, String(draft.revision))}>
          <h3>{t.packages.draft(draft.packageId, String(draft.revision))}</h3>
          <PackageFacts facts={draft.facts} changed={draft.changedFields} t={t} onSelect={onSelect} />
          <div className="approvers">
            <h3>{t.packages.approvers}</h3>
            <ul className="rows">
              {draft.required.map((role) => {
                const at = draft.approvals[role];
                const approve = allowed("approvePackage", draft.packageId, role);
                const own = sheet.roles.find((r) => r.id === role)?.perspective === "infrastructure";
                return (
                  <li key={role}>
                    <span className="row-title">{who(role)}</span>
                    <span className="row-status">
                      {at ? <span className="chip ok"><Icon name="check" />{t.packages.approvedAt(at)}</span>
                        : approve && own ? <ActionButton action={approve} shared={shared} compact>{t.packages.approve}</ActionButton>
                          : <span className="meta">{t.packages.otherView}</span>}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        </article>
      )}
      {approved.length > 0 && (
        <div className="approved">
          <h3>{t.packages.approvedList}</h3>
          <ul className="plain">
            {[...approved].reverse().map((p) => (
              <li key={p.packageId}>
                <details>
                  <summary>
                    <span className="code">{p.packageId}</span> · {t.packages.approvedAt(p.approvedAt)}
                  </summary>
                  <PackageFacts facts={p} changed={[]} t={t} onSelect={onSelect} />
                  <p className="meta">{t.packages.approvers}: <span lang="en">{p.approvedBy.join("; ")}</span></p>
                </details>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

export function Infrastructure(props: InfrastructureProps) {
  const { language, sheet, state, entries, busy, onAction, selected, onSelect } = props;
  const t = text[language];
  const who = (role: RoleId) => {
    const person = sheet.roles.find((r) => r.id === role)?.person;
    return person ? `${person}, ${t.roles[role]}` : t.roles[role];
  };
  const allowed: Shared["allowed"] = (kind, target, role) => state.actions.find((a) =>
    a.kind === kind
    && (target === undefined || a.target === target)
    && (role === undefined || a.role === role));
  const shared: Shared = { t, language, sheet, state, entries, busy, onAction, who, allowed };
  return (
    <div className="split infra">
      <div className="stack">
        <Alarm sheet={sheet} state={state} selected={selected} t={t} />
        <Crews shared={shared} />
        <ClosurePanel shared={shared} />
        <FieldReportPanel shared={shared} />
        <Confirmations shared={shared} />
        <Packages shared={shared} onSelect={onSelect} />
      </div>
      <VisionPanel props={props} shared={shared} />
    </div>
  );
}
