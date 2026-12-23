import { useId, type ReactNode } from "react";
import type { Demo, DemoProps, Perspective } from "./catalog";
import { swissDateTime } from "./format";
import { languages, messages, themes, type Language, type Theme } from "./messages";

const symbols = {
  infrastructure: "M12 21v-7M12 14c0-5-6-6-6-11M12 14c0-5 6-6 6-11M9 18h6",
  transport: "M8 3h8a4 4 0 0 1 4 4v8a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a4 4 0 0 1 4-4ZM4 11h16M8 14.5h.01M16 14.5h.01M8 18l-2 3M16 18l2 3",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 11v5M12 7.5v.2",
  alert: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 7v6M12 16.5v.2",
  arrow: "M4 12h16m-7-7 7 7-7 7",
  down: "M12 4v16m-7-7 7 7 7-7",
  refresh: "M20 10a8 8 0 1 0-.4 5M20 4v6h-6",
  board: "M3 5h18v14H3zM7 9h10M7 13h6",
  check: "M5 12.5 10 17 19 7",
  image: "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6M15 9.5h.01",
};

export function Icon({ name }: { name: keyof typeof symbols }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={symbols[name]} />
    </svg>
  );
}

export function HubMark() {
  return (
    <svg className="mark" viewBox="0 0 28 28" aria-hidden="true">
      <rect width="28" height="28" rx="7" fill="var(--signature)" />
      <path d="M5 14h18M9 21 19 7" stroke="var(--on-signature)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="14" cy="14" r="3.5" fill="var(--signature)" stroke="var(--on-signature)" strokeWidth="2" />
    </svg>
  );
}

export function LanguageSwitch({ language, onChange }: {
  language: Language; onChange: (language: Language) => void;
}) {
  return (
    <div className="segments" role="group" aria-label={messages[language].language}>
      {(Object.keys(languages) as Language[]).map((code) => (
        <button key={code} type="button" lang={code}
          aria-label={`${code.toUpperCase()} · ${languages[code]}`}
          aria-pressed={language === code} onClick={() => onChange(code)}>
          {code.toUpperCase()}
        </button>
      ))}
    </div>
  );
}

export function ThemeSwitch({ language, theme, onChange }: {
  language: Language; theme: Theme; onChange: (theme: Theme) => void;
}) {
  const t = messages[language];
  const note = useId();
  return (
    <div className="theme-switch">
      <div className="segments" role="group" aria-label={t.theme} aria-describedby={note}>
        {themes.map((option) => (
          <button key={option} type="button" aria-pressed={theme === option}
            onClick={() => onChange(option)}>
            <span className={`swatch ${option}`} aria-hidden="true" />
            {t.themes[option]}
          </button>
        ))}
      </div>
      <span id={note} className="independent">{t.independent}</span>
    </div>
  );
}

function PerspectiveLabel({ language, perspective }: DemoProps) {
  const t = messages[language];
  return (
    <>
      <Icon name={perspective} />
      <span className="long">{t[perspective]}</span>
      <span className="short">{t.short[perspective]}</span>
    </>
  );
}

export function PerspectiveControl({ language, perspective, options, onChange }: DemoProps & {
  options: Demo["perspectives"]; onChange: (next: Perspective) => void;
}) {
  const t = messages[language];
  if (options.length === 1) {
    return (
      <span className="indicator" data-perspective={perspective}>
        <span className="visually-hidden">{t.perspective}: </span>
        <PerspectiveLabel language={language} perspective={perspective} />
      </span>
    );
  }
  return (
    <div className="segments perspectives" role="group" aria-label={t.perspective}>
      {options.map((option) => (
        <button key={option} type="button" data-perspective={option}
          aria-pressed={perspective === option} onClick={() => onChange(option)}>
          <PerspectiveLabel language={language} perspective={option} />
        </button>
      ))}
    </div>
  );
}

export type ReviewAction = "accept" | "edit" | "reject";
type Source = { label: string; open: () => void };
type ReviewProps = {
  language: Language;
  reviewer: string;
  created: Date;
  sources: readonly [Source, ...Source[]];
  status?: ReviewAction;
  onReview: (action: ReviewAction) => void;
  children: ReactNode;
};

/** Shared AI-output panel: provisional until the named role takes an explicit review action. */
export function ReviewPanel({ language, reviewer, created, sources, status, children, onReview }: ReviewProps) {
  const t = messages[language];
  const heading = useId();
  return (
    <section className="review" aria-labelledby={heading}>
      <div className="review-head">
        <h2 id={heading} className="ai-label">{t.draft}</h2>
        <time dateTime={created.toISOString()}>{swissDateTime(created)}</time>
      </div>
      <div className="review-body">{children}</div>
      <div className="sources">
        <span>{t.sources}</span>
        {sources.map(({ label, open }) => (
          <button type="button" key={label} onClick={open}>{label}</button>
        ))}
      </div>
      <div className="review-foot">
        <p className="reviewer">
          <span>{t.review} <strong>{reviewer}</strong></span>
          <span className="decision">{t.decisionSupport}</span>
        </p>
        <p className="review-status" role="status" data-status={status ?? "pending"}>
          {t.status[status ?? "pending"]}
        </p>
        <div className="review-actions">
          {(["accept", "edit", "reject"] as const).map((action) => (
            <button type="button" key={action} aria-pressed={status === action}
              onClick={() => onReview(action)}>{t[action]}</button>
          ))}
        </div>
      </div>
    </section>
  );
}
