import type { ReactNode } from "react";
import type { Perspective } from "../catalog";
import { Icon } from "../components";
import type { Language } from "../messages";
import type { Entry } from "./log";
import { text, type Uc001Text } from "./text";
import { checkIds, type Action, type Card, type Explaining, type Explanations, type Facts, type PackageField, type RoleId, type Sheet, type State } from "./types";

/** Focus targets that source links and focus restoration use. */
export const sections = {
  record: "uc001-record",
  closure: "uc001-closure",
  report: "uc001-report",
  packages: "uc001-packages",
  plan: "uc001-plan",
  bays: "uc001-bays",
  bundle: (id: string) => `uc001-bundle-${id.replace(/[^A-Za-z0-9-]/g, "")}`,
} as const;

/** What every panel of a view needs: the incident, the text and the allowed person actions. */
export type Shared = {
  t: Uc001Text;
  language: Language;
  sheet: Sheet;
  state: State;
  entries: Entry[];
  busy: string | null;
  onAction: (action: Action) => void;
  /** The explanations for the current language, perspective and cards, if asked for. */
  explaining: Explaining | undefined;
  onExplainRetry: () => void;
  who: (role: RoleId) => string;
  allowed: (kind: Action["kind"], target?: string | null, role?: RoleId) => Action | undefined;
};

export function makeShared(
  props: Pick<Shared, "language" | "sheet" | "state" | "entries" | "busy" | "onAction" | "explaining" | "onExplainRetry">,
): Shared {
  const t = text[props.language];
  const who = (role: RoleId) => {
    const person = props.sheet.roles.find((r) => r.id === role)?.person;
    return person ? `${person}, ${t.roles[role]}` : t.roles[role];
  };
  const allowed: Shared["allowed"] = (kind, target, role) => props.state.actions.find((a) =>
    a.kind === kind
    && (target === undefined || a.target === target)
    && (role === undefined || a.role === role));
  return { ...props, t, who, allowed };
}

export const actionKey = (action: Action) => `${action.kind}:${action.target ?? ""}:${action.role ?? ""}`;

export function focusSection(id: string) {
  document.getElementById(id)?.focus();
}

export function stationName(sheet: Sheet, id: string) {
  return sheet.stations.find((station) => station.id === id)?.name ?? id;
}

export function segmentName(sheet: Sheet, id: string) {
  const segment = sheet.segments.find((s) => s.id === id);
  return segment ? `${segment.from} – ${segment.to}` : id;
}

/** A card's ID with the option it shows, as the backend keys its explanation. */
export const contentKey = (card: Pick<Card, "id" | "option" | "duty">) =>
  `${card.id} ${card.duty?.option || card.option || "none"}`;

/** The cards /explain writes for: under review, and in Infrastructure only those that change a train. */
export function inScope(state: State, perspective: Perspective): Card[] {
  const current = new Set(state.bundles.flatMap((b) => b.cards));
  return state.cards.filter((c) => current.has(c.id) && (c.status === "proposed" || c.status === "accepted")
    && (perspective === "transport" || c.train !== null));
}

/** The text /explain wrote for a card's current content, if any. */
export const textOf = (explanations: Explanations, card: Card) =>
  explanations.cards.find((c) => c.card === card.id && c.key === contentKey(card));

/** What the rules say about a card, shown until its explanation arrives or when it has none. */
export function templateText(t: Uc001Text, state: State, card: Card): string {
  const te = t.explain.template;
  if (card.train) {
    const option = state.options.find((o) => o.id === card.option);
    if (!option) return te.noRank;
    return te.train(String(option.solverRank), String(state.options.filter((o) => o.conflict === option.conflict).length));
  }
  if (card.buses) return te.buses(String(card.buses.rotations.length), String(card.buses.headwayMinutes));
  const duty = card.duty;
  if (!duty || duty.status === "openNoValidRelief") return te.open;
  const failed = checkIds.filter((id) => duty.checks[id]?.result === "fail");
  const checks = failed.length > 0 ? te.failed(failed.join(", ")) : te.passed;
  const chosen = duty.valid.find((v) => v.driver === duty.driver);
  return chosen ? `${te.relief(String(chosen.solverRank), String(duty.valid.length))} ${checks}` : checks;
}

/** A card's explanation: the AI text for its content, else the template, marked as such. */
export function Explanation({ card, shared }: { card: Card; shared: Shared }) {
  const { t, state, explaining } = shared;
  const te = t.explain;
  if (card.status !== "proposed" && card.status !== "accepted") return null;
  const done = explaining?.status === "done" ? explaining.explanations : null;
  const found = done ? textOf(done, card) : undefined;
  if (done && found) {
    return (
      <div className="explanation" data-source="ai">
        <p className="explanation-head">
          <span className="ai-label">{te.ai}</span>
          <span className="meta">{found.run === "preAuthored" ? t.vision.preAuthored : t.vision.runLabel(found.run)}</span>
        </p>
        <p lang={done.language}>{found.text}</p>
      </div>
    );
  }
  return (
    <div className="explanation" data-source="template">
      <p className="explanation-head">
        <span className="chip">{te.templateLabel}</span>
        {explaining?.status === "loading" && <span className="meta">{te.loading}</span>}
      </p>
      <p>{templateText(t, state, card)}</p>
    </div>
  );
}

/** How the explanations of the current view stand, with a retry after a failure. */
export function ExplainStatus({ shared, perspective }: { shared: Shared; perspective: Perspective }) {
  const { t, state, explaining, busy, onExplainRetry } = shared;
  const te = t.explain;
  const scope = inScope(state, perspective);
  const total = scope.length;
  if (!explaining || total === 0) return null;
  if (explaining.status === "loading") return <p className="meta explain-status" role="status">{te.loadingAll}</p>;
  const failure = explaining.status === "done" ? explaining.explanations.failure : explaining.code;
  if (!failure) {
    const done = explaining.status === "done" ? explaining.explanations : null;
    const shown = done ? scope.filter((card) => textOf(done, card)).length : 0;
    return <p className="meta explain-status" role="status">{te.count(String(shown), String(total))}</p>;
  }
  return (
    <div className="explain-status">
      <p className="meta" role="status">{te.failure[failure] ?? te.failure.other}</p>
      {failure !== "notRecorded" && (
        <div>
          <button type="button" className="act compact" disabled={busy !== null} onClick={onExplainRetry}>
            <Icon name="refresh" />{te.retry}
          </button>
        </div>
      )}
    </div>
  );
}

export function ReviewerNote({ who, action }: { who: string; action: string }) {
  return (
    <p className="reviewer-note"><Icon name="info" /><span><strong>{who}</strong> · {action}</span></p>
  );
}

export function ActionButton({ action, shared, children, compact }: {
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

/** Opens what a package source refers to in the current view, or null when it has no target here. */
export type Resolve = (source: string) => (() => void) | null;

function References({ items, resolve }: { items: string[]; resolve: Resolve }) {
  return (
    <span className="refs">
      {items.map((item) => {
        const open = resolve(item);
        if (!open) return <span key={item} className="ref" lang="en">{item}</span>;
        return <button key={item} type="button" className="ref" lang="en" onClick={open}>{item}</button>;
      })}
    </span>
  );
}

function PackageFacts({ facts, changed, t, resolve }: {
  facts: Facts; changed: PackageField[]; t: Uc001Text; resolve: Resolve;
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
      {row("causeBasis", <References items={facts.causeBasis} resolve={resolve} />)}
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
      {row("sources", <References items={facts.sources} resolve={resolve} />)}
    </dl>
  );
}

/** Package drafts and approved packages; only roles of `perspective` approve here. */
export function Packages({ shared, perspective, resolve }: {
  shared: Shared; perspective: Perspective; resolve: Resolve;
}) {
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
          <PackageFacts facts={draft.facts} changed={draft.changedFields} t={t} resolve={resolve} />
          <div className="approvers">
            <h3>{t.packages.approvers}</h3>
            <ul className="rows">
              {draft.required.map((role) => {
                const at = draft.approvals[role];
                const approve = allowed("approvePackage", draft.packageId, role);
                const own = sheet.roles.find((r) => r.id === role)?.perspective === perspective;
                return (
                  <li key={role}>
                    <span className="row-title">{who(role)}</span>
                    <span className="row-status">
                      {at ? <span className="chip ok"><Icon name="check" />{t.packages.approvedAt(at)}</span>
                        : approve && own ? <ActionButton action={approve} shared={shared} compact>{t.packages.approve}</ActionButton>
                          : <span className="meta">{own ? t.packages.waiting : t.packages.otherView[perspective]}</span>}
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
                  <PackageFacts facts={p} changed={[]} t={t} resolve={resolve} />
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
