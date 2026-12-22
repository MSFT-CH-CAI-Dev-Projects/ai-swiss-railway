import { useEffect, useLayoutEffect, useRef, useState, type MouseEvent } from "react";
import hero from "../../../../docs/assets/readme-hero.jpg";
import {
  loadCatalog, perspectiveIds, type CatalogState, type Demo, type Perspective, type Registration,
} from "./catalog";
import { HubMark, Icon, LanguageSwitch, PerspectiveControl, ThemeSwitch } from "./components";
import { messages, type Language, type Theme } from "./messages";
import { storedLanguage, storedTheme, storeLanguage, storeTheme } from "./preferences";
import "./styles.css";

function useCatalog(registry: readonly Registration[]) {
  const [state, setState] = useState<CatalogState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    loadCatalog(registry, signal).then(
      (result) => { if (!signal.aborted) setState(result); },
      () => { if (!signal.aborted) setState({ status: "error" }); },
    );
    return () => controller.abort();
  }, [registry, attempt]);
  function refresh() {
    setState({ status: "loading" });
    setAttempt((value) => value + 1);
  }
  return { state, refresh };
}

function Catalog({ demos, language, open }: {
  demos: Demo[]; language: Language; open: (path: string) => void;
}) {
  const t = messages[language];
  return (
    <ul className="catalog-list">
      {demos.map(({ id, copy, perspectives }) => (
        <li key={id}>
          <button type="button" className="entry" onClick={() => open(`/demos/${id}`)}>
            <span className="entry-copy">
              <span className="entry-title">{copy[language].title}</span>
              <span>{copy[language].summary}</span>
            </span>
            <span className="entry-perspectives">
              <span className="visually-hidden">{t.perspectives}:</span>
              {perspectives.map((id) => (
                <span key={id} data-perspective={id}><Icon name={id} />{t.short[id]}</span>
              ))}
            </span>
            <Icon name="arrow" />
          </button>
        </li>
      ))}
    </ul>
  );
}

function CatalogNotice({ state, language, refresh }: {
  state: CatalogState; language: Language; refresh: () => void;
}) {
  const t = messages[language];
  if (state.status === "error") {
    return (
      <div className="state" data-state="error" role="alert">
        <span className="state-icon"><Icon name="alert" /></span>
        <div>
          <p className="state-title">{t.error}</p>
          <p>{t.errorHint}</p>
        </div>
        <button type="button" className="button primary" onClick={refresh}>
          <Icon name="refresh" />{t.retry}
        </button>
      </div>
    );
  }
  const empty = state.status === "ready";
  return (
    <div className="state" data-state={state.status} role="status">
      <span className="state-icon"><Icon name={empty ? "board" : "info"} /></span>
      <div>
        <p className="state-title">{empty ? t.empty : t[state.status]}</p>
        {empty && <p>{t.emptyHint}</p>}
      </div>
      {empty && (
        <button type="button" className="button" onClick={refresh}>
          <Icon name="refresh" />{t.refresh}
        </button>
      )}
    </div>
  );
}

function Landing({ state, language, refresh, open }: {
  state: CatalogState; language: Language; refresh: () => void; open: (path: string) => void;
}) {
  const t = messages[language];
  return (
    <>
      <section className="frame hero">
        <div className="hero-copy">
          <p className="eyebrow">{t.eyebrow}</p>
          <h1>{t.heading} <span>{t.continuation}</span></h1>
          <p className="lead">{t.intro}</p>
          <ul className="perspective-list" aria-label={t.perspectives}>
            {perspectiveIds.map((id) => (
              <li key={id} data-perspective={id}>
                <Icon name={id} />
                <span><strong>{t[id]}</strong> {t.scope[id]}</span>
              </li>
            ))}
          </ul>
          <a className="cta" href="#catalog">{t.cta}<Icon name="down" /></a>
        </div>
        <img src={hero} width="1280" height="853" alt="" />
      </section>
      <section id="catalog" className="catalog" aria-labelledby="catalog-title">
        <div className="frame">
          <h2 id="catalog-title">{t.catalog}</h2>
          {state.status === "ready" && state.demos.length > 0 ? (
            <Catalog demos={state.demos} language={language} open={open} />
          ) : (
            <CatalogNotice state={state} language={language} refresh={refresh} />
          )}
        </div>
      </section>
    </>
  );
}

export function Hub({ registry }: { registry: readonly Registration[] }) {
  const [language, setLanguage] = useState<Language>(storedLanguage);
  const [theme, setTheme] = useState<Theme>(storedTheme);
  const [selected, setSelected] = useState<Perspective>("infrastructure");
  const [path, setPath] = useState(window.location.pathname);
  const previousPath = useRef(path);
  const main = useRef<HTMLElement>(null);
  const { state, refresh } = useCatalog(registry);
  const t = messages[language];
  const demo = state.status === "ready"
    ? state.demos.find(({ id }) => path === `/demos/${id}`)
    : undefined;
  const perspective = demo?.perspectives.includes(selected) ? selected : demo?.perspectives[0];
  const home = path === "/" || path === "/index.html";
  const title = demo?.copy[language].title;

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
    // Replace obsolete preferences with the validated mode even on first load.
    storeTheme(theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.lang = language;
    document.title = title ? `${title} · ${t.brand}` : t.brand;
  }, [language, title, t]);

  useEffect(() => {
    const onBack = () => setPath(window.location.pathname);
    window.addEventListener("popstate", onBack);
    return () => window.removeEventListener("popstate", onBack);
  }, []);

  useEffect(() => {
    if (previousPath.current === path) return;
    previousPath.current = path;
    main.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [path]);

  function navigate(next: string) {
    if (next !== window.location.pathname) window.history.pushState(null, "", next);
    setPath(next);
  }

  function goHome(event: MouseEvent) {
    event.preventDefault();
    navigate("/");
  }

  function skip(event: MouseEvent) {
    event.preventDefault();
    main.current?.focus();
  }

  function chooseLanguage(next: Language) {
    setLanguage(next);
    storeLanguage(next);
  }

  return (
    <>
      <a className="skip" href="#main" onClick={skip}>{t.skip}</a>
      <header className="masthead" data-perspective={perspective}>
        <div className="frame bar">
          <a className="brand" href="/" onClick={goHome} aria-current={home ? "page" : undefined}>
            <HubMark />{t.brand}
          </a>
          <span className="synthetic"><Icon name="info" />{t.synthetic}</span>
          <div className="preferences">
            <ThemeSwitch language={language} theme={theme} onChange={setTheme} />
            <LanguageSwitch language={language} onChange={chooseLanguage} />
          </div>
        </div>
        {!home && (
          <div className="context-row">
            <div className="frame context">
              <button className="back" type="button" onClick={() => navigate("/")}>
                <Icon name="arrow" />{t.home}
              </button>
              {demo && perspective && (
                <PerspectiveControl language={language} perspective={perspective}
                  options={demo.perspectives} onChange={setSelected} />
              )}
            </div>
          </div>
        )}
      </header>
      <main id="main" ref={main} className={home ? "landing" : "canvas"} tabIndex={-1}>
        {home ? (
          <Landing state={state} language={language} refresh={refresh} open={navigate} />
        ) : (
          <div className="frame workspace">
            {demo && perspective ? (
              <>
                <div className="page-head">
                  <h1>{title}</h1>
                  {demo.unreviewedContent && (
                    <p className="disclosure"><Icon name="info" />{t.unreviewed}</p>
                  )}
                </div>
                <demo.view key={demo.id} language={language} perspective={perspective} />
              </>
            ) : (
              <div className="page-head" role={state.status === "error" ? "alert" : "status"}>
                <h1>{state.status === "ready" ? t.unavailable : t[state.status]}</h1>
                {state.status === "error" && (
                  <button className="button primary" type="button" onClick={refresh}>
                    <Icon name="refresh" />{t.retry}
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </main>
      <footer>
        <p className="frame">{t.disclaimer}</p>
      </footer>
    </>
  );
}
