import type { ReactNode } from "react";
import type { Perspective } from "../catalog";
import { Icon } from "../components";
import type { Language } from "../messages";
import type { Entry } from "./log";
import { text, type Uc001Text } from "./text";
import type { Action, Facts, PackageField, RoleId, Sheet, State } from "./types";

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
  who: (role: RoleId) => string;
  allowed: (kind: Action["kind"], target?: string | null, role?: RoleId) => Action | undefined;
};

export function makeShared(
  props: Pick<Shared, "language" | "sheet" | "state" | "entries" | "busy" | "onAction">,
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
