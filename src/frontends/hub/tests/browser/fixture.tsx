import { useState } from "react";
import { createRoot } from "react-dom/client";
import { Hub } from "../../src/Hub";
import type { DemoProps, Registration } from "../../src/catalog";
import { ReviewPanel, type ReviewAction } from "../../src/components";
import { swissDateTime, swissDelay, swissFrancs } from "../../src/format";
import { uc001 } from "../../src/uc-001";

// Test-only registrations (uc-9NN): never imported by src/main.tsx, so they are not in the production build.
// Real demos are registered too; the mocked /api/demos decides which ones a test lists.
const text = {
  de: {
    infrastructure: "Fahrdienstleiterin", transport: "Redaktorin Kundeninformation",
    case: "Fall", report: "Meldung", reported: "Gemeldet", delay: "Verspätung", cost: "Kostenschätzung",
    note: "Notiz", source: "Störungsmeldung, Seite 1",
    draft: {
      infrastructure: "Weiche 12 in Talberg meldet keine Endlage. Gleis 2 bleibt gesperrt; die Umleitung über Gleis 3 ist zu prüfen.",
      transport: "Wegen einer Weichenstörung in Talberg verkehren die Züge mit Verspätung. Bitte rechnen Sie mit mehr Reisezeit.",
    },
    quote: "Weiche 12: Endlage fehlt, Gleis 2 gesperrt.",
  },
  fr: {
    infrastructure: "Cheffe-circulation", transport: "Rédactrice information clientèle",
    case: "Cas", report: "Avis", reported: "Signalé", delay: "Retard", cost: "Coût estimé",
    note: "Note", source: "Avis de dérangement, page 1",
    draft: {
      infrastructure: "L’aiguillage 12 à Talberg ne signale pas sa position finale. La voie 2 reste fermée ; vérifier la déviation par la voie 3.",
      transport: "En raison d’un dérangement d’aiguillage à Talberg, les trains circulent avec du retard. Prévoyez plus de temps de trajet.",
    },
    quote: "Aiguillage 12 : position finale absente, voie 2 fermée.",
  },
  it: {
    infrastructure: "Capo movimento", transport: "Redattrice informazione clientela",
    case: "Caso", report: "Avviso", reported: "Segnalato", delay: "Ritardo", cost: "Costo stimato",
    note: "Nota", source: "Avviso di guasto, pagina 1",
    draft: {
      infrastructure: "Il deviatoio 12 a Talberg non segnala la posizione finale. Il binario 2 resta chiuso; verificare la deviazione sul binario 3.",
      transport: "A causa di un guasto al deviatoio a Talberg, i treni circolano in ritardo. Prevedete più tempo di viaggio.",
    },
    quote: "Deviatoio 12: posizione finale assente, binario 2 chiuso.",
  },
  en: {
    infrastructure: "Train controller", transport: "Customer information editor",
    case: "Case", report: "Report", reported: "Reported", delay: "Delay", cost: "Estimated cost",
    note: "Note", source: "Fault report, page 1",
    draft: {
      infrastructure: "Points 12 at Talberg report no end position. Track 2 stays closed; check the diversion via track 3.",
      transport: "Due to a points failure at Talberg, trains are running late. Please allow extra travel time.",
    },
    quote: "Points 12: end position missing, track 2 closed.",
  },
};

const reported = new Date("2026-12-22T13:05:00Z");

function Fixture({ language, perspective }: DemoProps) {
  const [caseId, setCaseId] = useState("A");
  const [note, setNote] = useState("");
  const [review, setReview] = useState<ReviewAction>();
  const [source, showSource] = useState(false);
  const t = text[language];
  return (
    <div className="split">
      <section className="panel" aria-labelledby="report">
        <h2 id="report">{t.report}</h2>
        <label className="field">{t.case}
          <select value={caseId} onChange={(event) => setCaseId(event.target.value)}>
            <option>A</option><option>B</option>
          </select>
        </label>
        <dl className="facts">
          <dt>{t.reported}</dt><dd>{swissDateTime(reported)}</dd>
          <dt>{t.delay}</dt><dd>{swissDelay(7)}</dd>
          <dt>{t.cost}</dt><dd>{swissFrancs(1250.5)}</dd>
        </dl>
        <label className="field">{t.note}
          <textarea rows={3} value={note} onChange={(event) => setNote(event.target.value)} />
        </label>
      </section>
      <ReviewPanel language={language} reviewer={t[perspective]} created={reported}
        status={review} onReview={setReview}
        sources={[{ label: t.source, open: () => showSource(true) }]}>
        <p>{t.draft[perspective]}</p>
        {source && <blockquote>{t.quote}</blockquote>}
      </ReviewPanel>
    </div>
  );
}

const registry: Registration[] = [
  {
    id: "uc-901", view: Fixture, unreviewedContent: true,
    copy: {
      de: { title: "Testfall Weichenstörung Talberg", summary: "Eine Störungsmeldung zusammenfassen und die Kundeninformation vorbereiten." },
      fr: { title: "Cas de test dérangement d’aiguillage à Talberg", summary: "Résumer un avis de dérangement et préparer l’information clientèle." },
      it: { title: "Caso di test guasto al deviatoio a Talberg", summary: "Riassumere un avviso di guasto e preparare l’informazione alla clientela." },
      en: { title: "Test case points failure at Talberg", summary: "Summarise a fault report and prepare customer information." },
    },
  },
  {
    id: "uc-902", view: Fixture, unreviewedContent: false,
    copy: {
      de: { title: "Testfall Ersatzverkehr", summary: "Eine Kundeninformation für den Bahnersatz entwerfen." },
      fr: { title: "Cas de test service de remplacement", summary: "Rédiger une information clientèle pour le service de remplacement." },
      it: { title: "Caso di test servizio sostitutivo", summary: "Redigere un’informazione alla clientela per il servizio sostitutivo." },
      en: { title: "Test case replacement service", summary: "Draft customer information for the rail replacement service." },
    },
  },
  uc001,
];

window.history.replaceState(null, "", "/");
const root = document.getElementById("root");
if (!root) throw new Error("Missing test mount point");
createRoot(root).render(<Hub registry={registry} />);
