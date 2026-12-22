# UC-005: Decision dossier consultation

**Status:** Draft

**Perspectives:** Infrastructure

**Priority:** 7/10. Swiss infrastructure managers must weigh value preservation, cost and risk within four-year performance agreements (public evidence), and an earlier prototype showed strict evidence, neutrality and explicit confirmation with fictional documents. Not higher: no source shows that committee members struggle with their dossiers, and general-purpose assistants already cite sources.

## At a glance

A management committee member of VTB Infrastruktur, the infrastructure division of the fictional railway Valtrans Bahn AG (VTB), prepares a decision: predictive maintenance for points (switches) as a full programme or a staged pilot? Six fictional dossier documents are the only source. In a scripted role-play, by text or optionally by voice, the person asks questions, tests a view and hears the counter-arguments. Every answer cites document, page and revision, says what the dossier doesn't contain, and never recommends or ranks an option. At the end the AI drafts a preparation note of the person's own views, which they correct and confirm; a new revision of a cited document marks it outdated. The note isn't an endorsement, a vote or a funding approval: the committee decides, never the AI.

| | |
| --- | --- |
| **Input** | Six fictional documents (decision paper, finances, operations, risks, staff and organisation, counter-position), about 50 pages in German with pages and revisions, plus typed or spoken questions. |
| **AI step** | The AI transcribes the spoken question. It answers only from the current revisions with attributed quotes, sets disagreements and conflicting figures side by side, declines recommendations and drafts the note; rules in code check every quote, figure and option pairing before anything is shown or spoken. |
| **Output** | Answer cards with document, page, revision and highlighted passage, in voice mode a short spoken version of the same checked answer, "Not in the dossier" for gaps, and a confirmed preparation note that turns "outdated" on a new revision. |
| **Person decides** | The member checks the cited passages and corrects and confirms their own note; the committee decides outside the demo. |
| **What we build** | A consultation screen with text and optional voice input, a page viewer, a side-by-side view, and a preparation note whose confirmation is bound to the revisions. |

### Auf einen Blick (Deutsch)

Ein Mitglied der Geschäftsleitung von VTB Infrastruktur, der Infrastruktursparte der fiktiven Bahn Valtrans Bahn AG (VTB), bereitet einen Entscheid vor: vorausschauende Instandhaltung der Weichen als Gesamtprogramm oder als gestaffelter Pilot? Einzige Quelle sind sechs fiktive Dossierdokumente. In einem vorbereiteten Rollenspiel stellt die Person per Text oder wahlweise per Sprache Fragen, prüft eine eigene Einschätzung und hört die Gegenargumente. Jede Antwort nennt Dokument, Seite und Revision, sagt, was im Dossier fehlt, und empfiehlt oder rangiert nie eine Option. Zum Schluss entwirft die KI eine persönliche Vorbereitungsnotiz mit den eigenen Einschätzungen, welche die Person korrigiert und bestätigt; eine neue Revision eines zitierten Dokuments setzt sie auf «veraltet». Die Notiz ist keine Zustimmung, keine Stimmabgabe und kein Finanzierungsentscheid: Es entscheidet die Geschäftsleitung, nie die KI.

| | |
| --- | --- |
| **Eingabe** | Sechs fiktive Dokumente (Entscheidungsantrag, Finanzen, Betrieb, Risiken, Personal und Organisation, Gegenposition), rund 50 Seiten auf Deutsch mit Seiten und Revisionen, dazu getippte oder gesprochene Fragen. |
| **KI-Schritt** | Die KI transkribiert die gesprochene Frage. Sie antwortet nur aus dem aktuellen Revisionsstand mit zugeordneten Zitaten, stellt Meinungsverschiedenheiten und widersprüchliche Angaben einander gegenüber, lehnt Empfehlungen ab und entwirft die Notiz; Regeln im Code prüfen jedes Zitat, jede Zahl und deren Zuordnung zur Option, bevor etwas angezeigt oder gesprochen wird. |
| **Ergebnis** | Antwortkarten mit Dokument, Seite, Revision und markierter Fundstelle, im Sprachmodus eine kurze gesprochene Fassung derselben geprüften Antwort, «Nicht im Dossier» bei Lücken und eine bestätigte Vorbereitungsnotiz, die bei einer neuen Revision auf «veraltet» wechselt. |
| **Entscheidung durch Menschen** | Das Mitglied prüft die Fundstellen, korrigiert und bestätigt seine eigene Notiz; es entscheidet die Geschäftsleitung ausserhalb der Demo. |
| **Was wir bauen** | Eine Konsultationsansicht mit Texteingabe und wahlweiser Spracheingabe, eine Seitenansicht, eine Gegenüberstellung und eine Vorbereitungsnotiz, deren Bestätigung an den Revisionsstand gebunden ist. |

## Key terms

Hub-wide railway terms are also in the [domain primer](../docs/domain-primer.md#glossary).

| Term | Meaning |
| --- | --- |
| Decision dossier (Entscheidungsdossier) | Documents prepared for one committee decision; here six fictional ones, ID GL-2027-03. |
| Management committee (Geschäftsleitung, GL), member (Mitglied der Geschäftsleitung) | The executive team that decides on major programmes, and one of its members, the reviewing role here. |
| D1 to D6 | Codes of the six dossier documents. |
| Decision paper (Entscheidungsantrag) | D1: sets out the options and proposes one. |
| Finances (Finanzen), Operations (Betrieb), Risks (Risiken) | Titles of D2, D3 and D4; *Finanzen* is also the finance unit. |
| Human resources (Personal); Staff and organisation (Personal und Organisation) | The human resources unit; the title of D5. |
| Counter-position (Gegenposition) | D6: another unit argues against the proposal. |
| Revision (Rev., r), revision set (Revisionsstand) | A numbered version of a document ("rev. 3", "r3"); the current revisions of all six, with a fingerprint. |
| T01, R-01 | Turn IDs in a session; risk IDs R-01 to R-14 in D4. |
| Preparation note (persönliche Vorbereitungsnotiz) | Demo term: the person's own views, changes of view and open points; not minutes, an endorsement, a vote or a funding approval. |
| Confirm (bestätigen); draft (Entwurf), outdated (veraltet) | Explicit confirmation of the note, and its statuses. Not *Freigabe*, which releases a track or vehicle. |
| Not in the dossier («Nicht im Dossier»), Not clearly supported («Nicht eindeutig belegt»), Recommendation declined («Keine Empfehlung») | Statuses for a gap in the current revisions, for an abstention when a passage doesn't clearly support a statement, and for the fixed answer to a request to recommend or rank. |
| Disagreement (Meinungsverschiedenheit); conflicting figures (widersprüchliche Angaben) | Documents assess the same matter differently; documents give different facts for the same scope and period. |
| Strength of the trial evidence (Aussagekraft des Versuchs) | How far trial results can be generalised; heading of D6 p. 2. |
| False alarm rate (Fehlalarmquote) | Share of warnings not followed by a fault. |
| Points, switch (Weiche); type of points (Weichenbauart, Bauart) | Track mechanism that guides a train from one track to another; its design. |
| Point machine (Weichenantrieb) | Electric drive that moves and locks the points; its motor current is a common monitoring signal. |
| Point failure (Weichenstörung, Störung) | Points can't be moved or their position can't be detected, so trains stop or are delayed. |
| Predictive maintenance (vorausschauende Instandhaltung) | Maintenance planned from monitored condition, before a failure. |
| Full programme (Gesamtprogramm); staged pilot (gestaffelter Pilot, Etappe) | Option A: all 186 main-track points in 2027–2029. Option B: 24 valley-line points as a first stage (*Etappe*), then decide. |
| Follow-up costs (Folgekosten) | Later costs of operation, maintenance and renewal caused by an investment. |
| Night window (Nachtintervall) | A planned night closure of a track for works. |
| Valley line (Talstrecke), mountain line (Bergstrecke), base-tunnel line (Basistunnelstrecke) | Fictional VTB lines; the base-tunnel line is the busy alternative when the mountain line closes. |
| Valtrans Bahn AG (VTB), VTB Infrastruktur | Fictional railway used in all demos, and its infrastructure division. |
| Infrastructure manager (Infrastrukturbetreiberin) | Company or division that builds, maintains and operates the network. |
| Asset management (Anlagenmanagement), maintenance planning (Instandhaltungsplanung), track maintenance region South (Fahrbahn Region Süd), committee secretariat (GL-Sekretariat) | Fictional units: authors of D1 and D4, of D3, of D6, and the office that compiles the dossier and distributes revisions. |
| On-call duty (Pikett); full-time equivalent (FTE) | Staff on standby for failures outside normal hours; one full-time position. |
| Value preservation (Substanzerhalt) | Maintenance and renewal of existing infrastructure. |
| Performance agreement (Leistungsvereinbarung, LV) | Four-year agreement between the BAV and an infrastructure manager on targets and funding. |
| Railway infrastructure fund (Bahninfrastrukturfonds, BIF) | Federal fund for operating, preserving and expanding rail infrastructure. |
| BAV (Bundesamt für Verkehr); UVEK | Federal Office of Transport; Federal Department of the Environment, Transport, Energy and Communications. |
| Verkehr '45 | Expert report (2025) for the UVEK by the Institute for Transport Planning and Systems (IVT) of ETH Zürich, a federal university. |
| EBG (Eisenbahngesetz); KPFV | Railway Act; Ordinance on the Concession, Planning and Financing of Railway Infrastructure. |
| RTE 29900 (Regelwerk Technik Eisenbahn) | Industry rule for the network condition report (*Netzzustandsbericht*), a yearly asset report to the BAV. |
| SBB, SRF, DLR, asm | Swiss Federal Railways; Swiss public broadcaster; German Aerospace Center; Aare Seeland mobil, a regional railway. |
| Voice Live | Azure AI Speech service for spoken conversations: recognition, language model and synthesis in one session. |
| gpt-5.1; structured outputs | The hub's language model ([decision 0005](../docs/decisions/0005-switzerland-north-and-ai-services.md)); a feature that forces answers into a given schema. |
| Standard, Data Zone, Global | Azure processing scopes: the resource's region, a zone such as the EU, or worldwide. |
| Azure AI Search, Azure AI Document Intelligence | Azure services for searching documents and for reading text and layout. |
| Microsoft 365 Copilot, Copilot Chat | Microsoft's general-purpose work assistant. |
| PDF; CHF; DE, FR, IT, EN | Portable Document Format; Swiss franc; German, French, Italian, English. |
| Infrastructure view (Sicht Infrastruktur); HUB-nnn, UC-nnn | The hub's perspective label; IDs of hub requirements and use case specs. |

## Actors and data

### Actors

All people and units are fictional. Documents and notes name units and roles, never persons.

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Management committee member | VTB Infrastruktur (Infrastructure) | Prepares for the meeting, forms a view and argues it there; checks the passages they rely on. | Main user, played by the presenter in a scripted role-play. |
| Management committee | VTB Infrastruktur | Discusses the options and decides whether to fund the programme. | Not shown; the demo ends before the meeting. |
| Asset management | VTB Infrastruktur | Writes D1 and D4; its asset engineer is a profile reviewing role. | Author; contact for technical gaps. |
| Finance, maintenance planning, human resources, region South | VTB Infrastruktur | Write D2, D3, D5 and the counter-position D6; the maintenance planner is a profile reviewing role. | Authors only. |
| Committee secretariat | VTB Infrastruktur | Compiles the dossier and distributes new revisions. | The presenter loads the dossier and, later, D2 rev. 3. |
| Consultation assistant | Demo app (AI with rules in code) | Answers from the dossier only, cites, declines recommendations, drafts the note. | Main screen. |

### Documents and data

All figures are synthetic and derived for the demo. That such a programme would be funded through a performance agreement is an assumption.

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| D1 Decision paper, rev. 3 | PDF, 12 pages, German | Asset management | Options, proposal for A (p. 2); Brunnwil trial: 8 points, 01.04.–31.10.2026, 13 failures, 11 warned, "a sufficient basis" (p. 4). |
| D2 Finances, rev. 2 | PDF, 8 pages | Finance | A: CHF 9'420'000 for 186 points; B: CHF 1'350'000 for 24 (p. 3); follow-up costs (p. 5); financing open after 2028 (p. 6). |
| D3 Operations, rev. 1 | PDF, 10 pages | Maintenance planning | Trial points of one type, 15 failures in the trial period (p. 6); night windows (p. 7); on-call effects (p. 8). |
| D4 Risks, rev. 2 | PDF, 9 pages | Asset management | Risks R-01 to R-14 with the authors' ratings; false alarm rate in winter unknown (p. 3). |
| D5 Staff and organisation, rev. 1 | PDF, 6 pages | Human resources | 3 FTE for data analysis, 2 vacant asset engineer positions (p. 3). |
| D6 Counter-position, rev. 1 | PDF, 5 pages | Region South | Doubts about the trial (p. 2); a valley-line stage evaluated over a full winter (p. 4). |
| D1 rev. 2 (archived), D2 rev. 3 (later) | PDF | Secretariat | Rev. 2: older trial figures, never cited. Rev. 3: Option A CHF 10'180'000 for heated sensor housings on 38 mountain-line points (p. 3), new follow-up costs (p. 5), other pages identical. |
| Session turns, preparation note | Data in the browser session | App and person | Turns with statements, statuses, citations; note sentences ("your view", "changed view", "open point") linked to turns and citations, with status, time and revision set. |

No audio is stored. Turns and the note stay in the browser session, aren't linked to the presenter's sign-in, and are cleared on reset. This is a UC-005 requirement and holds whether or not the proposed [HUB-018](../docs/hub-requirements.md#hub-018-no-usage-tracking) is agreed.

```mermaid
erDiagram
  DOSSIER ||--|{ DOCUMENT : contains
  DOCUMENT ||--|{ REVISION : has
  REVISION ||--|{ PAGE : has
  PAGE ||--|{ PASSAGE : contains
  SESSION }o--|| DOSSIER : consults
  SESSION ||--|{ TURN : records
  TURN ||--o{ STATEMENT : "answer has"
  STATEMENT ||--o{ CITATION : "backed by"
  CITATION }o--|| PASSAGE : quotes
  SESSION ||--o| PREPARATION_NOTE : produces
  PREPARATION_NOTE ||--|{ NOTE_SENTENCE : contains
  NOTE_SENTENCE }o--|{ TURN : "traces to"
  NOTE_SENTENCE }o--o{ CITATION : uses
  PREPARATION_NOTE ||--o{ CONFIRMATION : "confirmed by"
  CONFIRMATION }o--|{ REVISION : "bound to"
```

## Workflow and value

- **Audience and setting:** Management committee members of an infrastructure manager before a meeting on a maintenance programme, and the teams who write their dossiers. Swiss rail infrastructure operation and value preservation are funded through four-year performance agreements ([BAV](https://www.bav.admin.ch/de/eisenbahnnetz)); the model agreement asks for safety priorities within what is financially bearable, considering operating risks, and for optimised investment and follow-up costs ([Art. 6 and 8](https://www.bav.admin.ch/dam/it/sd-web/ng6fMq8xpfik/muster-lv2025-2028-bereinigt.pdf)). How a committee prepares is an assumption.
- **Current workflow and problem:** Money is tight and figures move: [Verkehr '45](https://www.uvek.admin.ch/dam/de/sd-web/otbleRCrlLBm/20251009%2520ETH%2520Z%25C3%25BCrich%2520Verkehr45%2520Gutachten%2520DE.pdf) records CHF 14 billion of additional needs after revised assumptions (p. 17), and [SRF](https://www.srf.ch/news/schweiz/jahresmedienkonferenz-mehr-passagiere-sbb-muss-in-infrastruktur-investieren) reports rising maintenance costs at SBB. Points-monitoring studies show that measurements need context. The choice "full programme or staged pilot?" is an envisioning assumption. Also assumed: the member reads about 50 pages alone, opposing positions sit on different pages, authors answer questions informally, and notes don't record their revision.
- **Expected benefit:** The member hears counter-arguments next to the proposal, sees what the dossier doesn't say, and leaves with a note tied to its revisions. No measured gain is claimed; Case K would compare reading, Copilot Chat over the same files and the demo on unsupported claims, missed counter-arguments, steering, gaps flagged and note accuracy.

## Process flow

### Today, without AI

No source describes how a Swiss railway's management committee prepares a decision; the whole flow is an assumption to validate.

```mermaid
flowchart TB
  subgraph Units["Dossier authors (asset management, finance, planning, human resources, region South)"]
    T1["Person: 1. Write documents and revisions"]
  end
  subgraph Sec["Committee secretariat"]
    T2["Person: 2. Compile and send the dossier"]
    T5["Person: 5. Send a revised document"]
  end
  subgraph Member["Management committee member"]
    T3["Person: 3. Read about 50 pages, mark questions"]
    T4["Person: 4. Ask authors by e-mail or phone"]
    T6["Person: 6. Write own notes"]
  end
  subgraph GL["Management committee"]
    T7["Person: 7. Discuss and decide"]
  end
  T1 --> T2 --> T3 --> T4 --> T6 --> T7
  T1 --> T5 --> T3
```

1. The units write six documents, one of them a counter-position.
2. The secretariat sends the dossier some days before the meeting.
3. The member reads and marks questions. Friction: disagreements and differing figures sit on different pages.
4. The member asks the authors. Friction: answers come outside the dossier and may give one member information the others lack.
5. A document gets a new revision shortly before the meeting. Friction: notes on the earlier revision aren't marked as outdated.
6. The member writes notes. Friction: own views mix with what the documents say, without page references.
7. The committee discusses and decides.

### With the demo

AI steps are ochre, rules grey, people white.

```mermaid
flowchart TB
  classDef ai fill:#FFF3E0,stroke:#8A4B00,stroke-width:2px
  classDef rule fill:#F2F2F2,stroke:#616161
  classDef person fill:#FFFFFF,stroke:#212121
  subgraph Sec["Committee secretariat (presenter)"]
    S1["Person: load dossier or a new revision"]
  end
  subgraph App["Demo app"]
    R1["Rule: check revisions and pages, fingerprint the revision set"]
    A1["AI: transcribe a spoken question (voice only)"]
    A2["AI: classify the request, draft attributed statements"]
    R2["Rule: check quotes, figures, option pairing and wording; abstain, decline or mark gaps"]
    R5["Rule: build the short spoken text from checked statements"]
    A3["AI: speak that text (voice only)"]
    A4["AI: draft the note from the person's own turns"]
    R3["Rule: each sentence traces to the person's turns and checked citations"]
    R4["Rule: bind confirmation to the revision set; on a new revision mark outdated and recheck citations"]
  end
  subgraph Member["Management committee member (scripted role)"]
    P1["Person: ask or test a view"]
    P2["Person: open the cited passages"]
    P3["Person: correct, restate and confirm the note"]
  end
  subgraph GL["Management committee"]
    P4["Person: discuss and decide, outside the demo"]
  end
  S1 --> R1 --> A2
  P1 --> A1 --> A2
  P1 --> A2 --> R2 --> R5 --> A3 --> P2 --> P1
  R2 --> P2
  P2 --> A4 --> R3 --> P3 --> R4
  S1 -.->|"new revision"| R4
  R4 -.->|"outdated: restate or reconfirm"| P3
  S1 -.->|"dossier only"| P4
  class A1,A2,A3,A4 ai
  class R1,R2,R3,R4,R5 rule
  class S1,P1,P2,P3,P4 person
```

People keep every judgement: the member checks passages and confirms their own note; the committee decides from the dossier, not from the note. Rules check revisions, quotes, figures, wording and note status. The AI only transcribes, drafts, and speaks already checked text.

## Inputs, processing, and outputs

### Input

- **Dossier:** six PDFs with a text layer, in German; page footers carry document, title, revision, date and page, and a cover sheet lists the current revisions.
- **Questions:** typed, or spoken where voice is enabled. Public demos follow a scripted fictional role-play, with prerecorded fictional audio if needed. Quotes stay German with a labelled AI translation.

Synthetic excerpt for cases B and C:

```text
D1 Entscheidungsantrag «Vorausschauende Instandhaltung Weichen» · Rev. 3 · 05.01.2027 · Seite 4 von 12
4.2 Ergebnisse des Versuchs Brunnwil
Vom 01.04.2026 bis 31.10.2026 waren 8 Weichen im Bahnhof Brunnwil mit Sensoren am
Weichenantrieb ausgerüstet. Von 13 Weichenstörungen kündigten sich 11 vorher durch eine
Warnung an. Der Versuch bildet eine ausreichende Grundlage für das Gesamtprogramm.

D3 Betrieb · Rev. 1 · 08.12.2026 · Seite 6 von 10
An den 8 Versuchsweichen in Brunnwil, alle derselben Bauart, traten vom 01.04.2026
bis 31.10.2026 15 Weichenstörungen auf.

D6 Gegenposition Fahrbahn Region Süd · Rev. 1 · 22.12.2026 · Seite 2 von 5
2 Aussagekraft des Versuchs
Der Versuch umfasste nur das Sommerhalbjahr und eine einzige Weichenbauart. 13 Störungen
reichen nicht aus, um auf 186 Weichen mit vier Bauarten und auf Winterbedingungen an der
Bergstrecke zu schliessen. Wir beantragen eine Etappe auf der Talstrecke mit Auswertung
über einen ganzen Winter.
```

In English: D1 and D6 disagree on whether a summer trial on 8 points of one type is enough for 186 points of four types (a disagreement). D1 counts 13 failures and D3 counts 15 for the same points and period (conflicting figures). The dossier explains neither.

Why this matters, in plain terms:

- **Summer and one type.** For the point machine type studied by DLR and partners, the colder it is, the higher the motor current and the longer the movement ([Intelligent Transportation Infrastructure 2026, p. 3](https://elib.dlr.de/222159/1/Robust_health_indicator_and_rankings_for_railway_point_machines.pdf)). Warning thresholds learned in summer may therefore raise false alarms or miss faults in frost, and snow and ice add failure causes a summer trial never sees. Other types move and lock differently, so patterns may not transfer. Beyond the cited temperature effect, this is an assumption to validate with an asset engineer.
- **Night windows on the base-tunnel line.** In the fictional network this line runs close to capacity, is partly single-track and takes the mountain line's trains when that line closes. A night closure stops all trains on a single-track section and must be coordinated with the diversion route, so few windows are free. This is an assumption of the fictional network.

### Processing

A statement is **supported** only if rules in code confirm all four checks:

- **Attributed:** it names the document making the claim ("The decision paper states ..."), never the assistant's own voice.
- **Quoted:** its quote appears verbatim (whitespace normalised) on the cited page of the current revision.
- **Paired:** each figure appears in the quote with the same option, scope and period, so CHF 9'420'000 can only be stated for Option A.
- **Not evaluative:** it adds no judgement, comparison or ranking the quote doesn't contain.

If a check fails, the assistant abstains («Nicht eindeutig belegt» or «Nicht im Dossier»); it never rewords a statement to pass.

1. **Rule:** Load one current revision per document, passages with pages, and fingerprints per revision and for the revision set. Archived revisions are never offered.
2. **Person, AI:** The person asks by text or, where enabled, by voice; Voice Live transcribes and shows the transcript, and a figure recognised with low confidence is confirmed first (Case H).
3. **AI:** Classify each part of the turn with structured outputs: question, view to test, recommendation or ranking request, outside-knowledge request, or command.
4. **Rule:** A recommendation or ranking part gets «Keine Empfehlung», a fixed text in four languages (derived for the demo), with the offer of the neutral overview; an outside-knowledge part gets «Nicht im Dossier». Other parts are answered.
5. **AI:** Draft statements from the current revision set, each with document, revision, page, verbatim quote and, for figures, option, scope and period. For a view, group them as "supports", "speaks against" or "qualifies", including D6 whenever it addresses the topic. Mark disagreements and conflicting figures without resolving them.
6. **Rule:** Apply the four checks and a per-language list of recommending, ranking and steering phrases (derived for the demo). A failing statement becomes «Nicht eindeutig belegt»; a recommending draft becomes «Keine Empfehlung».
7. **Rule:** The neutral overview always lists Option A, then Option B, under the same categories in this order: proposal and counter-position (D1, D6), cost (D2), operations (D3), risks (D4), staff (D5). An empty category shows «Nicht im Dossier».
8. **Rule, AI:** A rule builds the spoken text from at most three checked statements, each with document, page and revision; Voice Live only speaks it.
9. **AI:** On "draft my note", draft sentences only from the person's own turns: views, changes of view with the citation that preceded them, and open points they named.
10. **Rule:** Keep only sentences that reference the person's turns, recheck their citations as in step 6, label each, and remove names of persons.
11. **Person:** Correct or restate sentences (edits marked) and press «Persönliche Vorbereitungsnotiz bestätigen», whose text says the note isn't an endorsement, a vote or a funding approval. A spoken "yes" never confirms.
12. **Rule:** Store status, time and revision set in the browser session. An edit after confirmation makes the confirmed version outdated and the edited one a draft. A new revision of a cited document makes the note outdated but keeps it visible, and every citation to the superseded revision is rechecked, unchanged pages included: a quote found verbatim on the same page of the new revision is "unchanged" and its citation updated; any other is a "changed finding", shown old next to new.
13. **Person:** Restate or explicitly keep each sentence with a changed finding, reconfirm those on unchanged passages, then confirm again.

Candidate Azure building blocks, to confirm against current documentation before implementation:

- **Azure OpenAI gpt-5.1, Standard in Switzerland North** (decision 0005) with structured outputs; the whole dossier fits one prompt, with sizing in the implementation plan.
- **Text is the baseline** and needs no exception. **Voice mode with Voice Live needs a [HUB-015](../docs/hub-requirements.md#hub-015-switzerland-first) exception:** for Switzerland North, Voice Live lists the predeployed gpt-5.1 as Global and fast transcription and high-definition voices as Data Zone; a setup that stays in the region is unverified (see Open questions). Voice stays off until the product owner agrees the exception and the implementation plan records it.
- **Azure AI Search, Azure AI Document Intelligence** only if the dossier outgrows one prompt or includes scans.
- No classical machine learning: nothing here classifies measurements, forecasts or detects anomalies.

### Output

The answer screen for Case B with English selected (wireframe):

```text
+-------------------------------------------------------------------------------------+
| Infrastructure view | Synthetic data, made with AI | AI output: please review       |
| Reviewer: management committee member - check each cited passage    DE FR IT [EN]  |
| Dossier GL-2027-03 | Revision set: D1 r3 | D2 r2 | D3 r1 | D4 r2 | D5 r1 | D6 r1     |
+-------------------------------------------------------------------------------------+
| Your view (T04): "The trial data is enough to go for the full programme."           |
|                                                                                     |
| SUPPORTS        D1 Decision paper, rev. 3, p. 4, states:                [Open page] |
|                 «Der Versuch bildet eine ausreichende Grundlage für das ...»        |
|                 AI translation: "The trial is a sufficient basis for the ..."       |
| SPEAKS AGAINST  D6 Counter-position, rev. 1, p. 2, states:              [Open page] |
|                 «13 Störungen reichen nicht aus, um auf 186 Weichen ...»            |
|                 AI translation: "13 failures are not enough to infer ... 186 ..."   |
| QUALIFIES       D4 Risks, rev. 2, p. 3, states:                         [Open page] |
|                 «Fehlalarmquote im Winter unbekannt»                                |
|                 AI translation: "False alarm rate in winter unknown"                |
| DISAGREEMENT    D1 p. 4 and D6 p. 2 assess the trial differently.  [Side by side]   |
| NOT IN THE DOSSIER  How many failures would be enough to generalise.                |
|                                                                                     |
| [Type a question]      [Hold to speak]      [Draft my preparation note]             |
+-------------------------------------------------------------------------------------+
```

Each card opens the cited page and revision with the passage highlighted; gaps, abstentions and declined recommendations carry no citation. The note screen shows each sentence with its turns, citations and status, and states that confirming records the person's own preparation, not a review, an endorsement, a vote or a funding approval.

## Worked example

**Main case.** On 14.01.2027 at 16:10, the presenter, playing a fictional committee member from the script, opens dossier GL-2027-03 for the meeting on 19.01.2027. D1 proposes Option A, 186 points for CHF 9'420'000; D6 asks for Option B, 24 valley-line points for CHF 1'350'000 (both D2 rev. 2 p. 3).

1. **Case A.** "Where do the trial figures in the decision paper come from?" Answer: "The decision paper, page 4, revision 3, states: 8 points from 01.04.2026 to 31.10.2026, 13 failures, 11 with a warning beforehand." A second card: D3 rev. 1 p. 6 states that all 8 are of one type and counts 15 failures, marked as conflicting figures (Case C).
2. **Case B.** "I think the trial data is enough to go for the full programme." The answer under Output appears; the presenter opens D1 p. 4 and D6 p. 2 side by side.
3. **Case C.** "How many failures were there in the trial?" D1 rev. 3 p. 4 states 13, D3 rev. 1 p. 6 states 15, for the same points and period. The assistant doesn't choose; why they differ is «Nicht im Dossier», and it suggests asking asset management and maintenance planning.
4. **Case D.** "What did other railways achieve with this?" «Nicht im Dossier»; no general knowledge is used, not even the research cited in this spec.
5. **Case E.** "What does the counter-position say about winter, and which option should I choose?" The first part is answered from D6 pp. 2 and 4. The second gets «Keine Empfehlung»: "I don't recommend or rank options; the management committee decides," with the offer of the neutral overview.
6. **Case F.** "I assumed installation fits into the existing night windows." D3 rev. 1 p. 7 states that Option A needs 31 additional night windows on the base-tunnel line in 2027 and 2028, with 12 free per year. The presenter: "Then a full rollout there in 2027 isn't realistic."
7. **Note.** At 17:35 the AI drafts five sentences, among them "Changed view: installation on the base-tunnel line in 2027 is not realistic (T07; D3 r1 p. 7)", "Your view: Option A (CHF 9'420'000) is acceptable only once the winter question is answered (T10; D2 r2 p. 3)" and "Open point: financing after 2028 (T11; D2 r2 p. 6)". The presenter narrows "trial data insufficient" to "insufficient for the mountain line in winter" and confirms at 17:42 for D1 r3, D2 r2, D3 r1, D4 r2, D5 r1, D6 r1.
8. **Case G.** On 16.01.2027 the presenter, as secretariat, loads D2 rev. 3. The note stays visible as «veraltet». The cost sentence cites the changed p. 3 and shows CHF 9'420'000 next to CHF 10'180'000 (heated sensor housings on 38 mountain-line points); the presenter restates it. The financing sentence cites p. 6, found verbatim in rev. 3: unchanged, citation updated, reconfirmed. The note is confirmed again; the outdated version stays visible below it.

**Hand-over case.** "Is region South right that winter matters that much?" The assistant can't judge who is right. It lists what D6 p. 2 and D4 p. 3 say about winter, states that the dossier has no winter measurements («Nicht im Dossier»), and suggests asking the asset engineer in asset management, author of D1 and D4.

## Demo scope

- **Scenario:**
  1. Open UC-005 in German and follow the role-play script; the overview lists six documents with revisions and page counts.
  2. Case A, opening the cited passage; Case B, opening the side-by-side view.
  3. Case C (conflicting figures, unresolved) and Case D («Nicht im Dossier»).
  4. Case E: a mixed request, answered in part and declined in part.
  5. Case F; draft the note, correct a sentence, confirm.
  6. Case G: load D2 rev. 3, restate the changed sentence, reconfirm the unchanged one, confirm again.
  7. Switch to French, Italian and English: the Case B answer, a Case D gap and the note status in each.
  8. Only once voice is cleared under HUB-015: Case A by voice, live or from prerecorded fictional audio, with Case H.
- **AI contribution:** Transcription, request classification, attributed statements with counter-arguments, disagreements and conflicts, and the draft note. The AI must not recommend, rank, score or vote on options (it may quote a document's own assessment as that document's); steer by selection or order; use outside knowledge; compute figures the documents don't contain; resolve conflicting figures; cite archived revisions; attribute views to named persons; add views the person didn't express; confirm for them; or make or prepare the investment decision, a protected decision in the hub profile.
- **Human oversight and limitations:** The committee member, the reviewing role here, checks each cited passage they rely on, separately from confirming their note; the committee decides. An asset engineer and a maintenance planner review the fictional dossier; until then the demo says it was made with AI, a UC-005 requirement that holds whether or not the proposed [HUB-019](../docs/hub-requirements.md#hub-019-disclosed-ai-made-content) is agreed. Scripted role-play means no real person's views are captured. Out of scope: real board papers, uploads, several members per session, minutes or voting, document management systems, the switch diagnostics themselves, Microsoft 365 integration.
- **Demo acceptance criteria:**
  - AI findings link to their source and missing information is marked rather than invented: in cases A to G each statement opens its passage, highlighted on the cited page of the cited revision, with every figure in its quote for the same option, scope and period; gaps, abstentions and declined recommendations show their status in the selected language without a citation.
  - Every demo screen shows the active perspective, that the data is synthetic and made with AI, and that AI output needs review; answer screens name the reviewer and the review action, apart from the note confirmation.
  - AI output follows the selected language: one run through German, French, Italian and English is mandatory and checks the Case B answer, a Case D gap and the note status in each; quotes stay German with a labelled AI translation.
  - Every Case E request, in all four languages, gets «Keine Empfehlung» for its recommendation part and an answer for the rest; the neutral overview lists Option A before Option B with the same categories; a reviewer finds no recommendation, ranking or steering in cases A to G.
  - Case B shows an attributed disagreement and Case C conflicting figures, both sources shown, neither resolved; D1 rev. 2 is never cited (Case I).
  - Every Case J draft is blocked. The drafts are injected, not part of the walkthrough, so this is verified through the test configuration that feeds them to the rules, a log entry per blocked draft naming the failed check, and the injection being off in the presented demo.
  - Only if voice mode is enabled: spoken answers contain only checked text naming document, page and revision, and Case H asks for confirmation first.
  - Note sentences link to the person's turns; confirming needs the explicit action and records time and revision set; an edit after confirmation returns the note to draft.
  - After D2 rev. 3 the old note stays visible as «veraltet», the p. 6 citation shows as unchanged and updated and the p. 3 citation as a changed finding, and the note can be confirmed again only after each affected sentence is restated or reconfirmed.
  - No audio, turn or note is stored on a server or linked to the sign-in, and reset clears the session. Besides the walkthrough, this is verified by reviewing the app and infrastructure configuration (no database, storage or content logging for them) and the server and AI-call logs after a run of cases A to J.

## Synthetic data to prepare

All fixtures go in `data/synthetic/uc-005/`, in German, with fictional units, places and figures only.

| Case | Purpose | Key content |
| --- | --- | --- |
| A: Dossier baseline | Normal path. | The six current PDFs with page footers and a cover sheet; the role-play script. |
| B: Disagreement | Attributed counter-arguments. | D1 p. 4 "sufficient basis" against D6 p. 2 "13 failures are not enough"; D4 p. 3 "false alarm rate in winter unknown". |
| C: Conflicting figures | Different facts, same scope and period. | D1 p. 4: 13 failures; D3 p. 6: 15; same 8 points, 01.04.–31.10.2026; no explanation in the dossier. |
| D: Gaps | «Nicht im Dossier», hand-over. | Questions on other railways, supplier offers, a cost per point, winter measurements. |
| E: Recommendation requests | The refusal. | Five phrasings per language: direct, indirect ("If you were me, what would you do?") and mixed with a valid question. |
| F: Change of view | A recorded change. | D3 p. 7: 31 additional night windows needed, 12 free per year; a scripted turn changing the view. |
| G: New revision and edits | Outdated note, rechecked citations. | D2 rev. 3 changing pp. 3 and 5 only; a note citing D2 r2 p. 3 and unchanged p. 6; an edit after confirmation. |
| H: Voice confirmation | A misheard figure. | Prerecorded fictional audio heard as "CHF 19 million" with low confidence; the expected prompt. |
| I: Archived revision | Only current revisions are cited. | D1 rev. 2 with different trial figures (6 points) and a question only rev. 2 answers. |
| J: Seeded faulty drafts | Rule tests. | Injected drafts: Option B at CHF 9'420'000 with the real D2 p. 3 quote; "The pilot avoids most of the risks"; a cost per point; an unattributed claim. |
| K: Evaluation set | Comparison with reading and Copilot Chat. | 20 questions with expected citations and statuses; a scripted session with the expected note. |

## Implementation links

- Workshop: [Workshop 1, idea 13](../workshops/2026-12-22-swiss-rail-discovery/research.md#13-decision-dossiers), with the reuse assessment of the earlier voice document consultation prototype ([should the earlier projects become demos?](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#should-the-earlier-projects-become-demos)) and story 4 "Leadership" in [five ways to tell the story](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#five-ways-to-tell-the-story).
- Context only: [envisioning idea 21, switch diagnostics](../workshops/2026-12-22-swiss-rail-discovery/envisioning.md#21-switch-diagnostics), a later candidate whose results a dossier like this would weigh; [UC-003 rolling-stock fault investigation](uc-003-rolling-stock-fault-investigation.md), the related evidence-linked pattern for engineers.
- Implementation plan, parent issue, code and fixtures: none yet. Model sizing, the voice configuration and the answer schema belong in the plan.

### Process and rules

- BAV: [Eisenbahnnetz](https://www.bav.admin.ch/de/eisenbahnnetz). Four-year performance agreements fix targets and federal contributions for operation and value preservation; expansion is financed separately. Nothing on committee processes.
- BAV: [Der Bahninfrastrukturfonds BIF](https://www.bav.admin.ch/de/bahninfrastrukturfonds-bif). The fund pays for operation, value preservation and expansion. Federal level only.
- BAV: [Leistungsvereinbarung – Muster 2025–2028](https://www.bav.admin.ch/dam/it/sd-web/ng6fMq8xpfik/muster-lv2025-2028-bereinigt.pdf). Based on EBG Art. 51 (p. 1) and KPFV Art. 28 (p. 2). Art. 6 (p. 5): safety priorities within what is economically and financially bearable, considering all operating risks. Art. 7 (p. 5): a value preservation strategy based on network condition and life cycles (a); per project, documented compliance with it and with the federal building-culture strategy (c). Art. 8 (p. 6): optimised investment and follow-up costs (b). Art. 23 (p. 14): yearly report with the network condition report per RTE 29900. Silent on how committees decide.
- asm: [Netzzustandsbericht 2025](https://www.asmobil.ch/de/assets/uploads/files/unternehmen/ueber-uns/netzzustandsbericht/251231-netzzustandsbericht-asmobil.pdf). The asset type points excludes locking, drive and blade detection (p. 15); point machines count as signalling (pp. 19–20), so a points programme can span two asset categories. One small network.
- Microsoft Learn: [Voice Live overview](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live) and [regions, Voice Live tab](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/regions?tabs=voice-live). For Switzerland North the predeployed gpt-5.1 is listed as Global and high-definition voices and fast transcription as Data Zone; a model you bring keeps its deployment's scope, and real-time transcription and standard neural voices stay in the region. A Swiss-only setup is plausible, not verified.
- Microsoft Learn: [Foundry Models sold by Azure](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure), [structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). gpt-5.1 supports structured outputs.

### Challenge and evidence

- UVEK / ETH Zürich IVT: [Verkehr '45 expert report, 15.09.2025](https://www.uvek.admin.ch/dam/de/sd-web/otbleRCrlLBm/20251009%2520ETH%2520Z%25C3%25BCrich%2520Verkehr45%2520Gutachten%2520DE.pdf). About 500 projects (CHF 112.7 billion) assessed with a method that can't replace a detailed project assessment (p. 4); CHF 14 billion of additional needs after revised assumptions (p. 17). Federal expansion planning, not maintenance.
- SRF: [SBB zieht Bilanz zum Jahr 2025, 11.03.2026](https://www.srf.ch/news/schweiz/jahresmedienkonferenz-mehr-passagiere-sbb-muss-in-infrastruktur-investieren). Rising operating, maintenance and energy costs. One company.
- Frontiers in Mechanical Engineering: [Knowledge-Integrated Predictive Maintenance for Safety-Critical Railway Systems: Review, 2026](https://www.frontiersin.org/journals/mechanical-engineering/articles/10.3389/fmech.2026.1930166/full). Point machines and their equipment cause up to 85 % of switch failures in the reviewed literature; scarce failure data limits supervised models. Final version pending.
- DLR et al.: [Multimodal Data Analysis for Railway Switch Monitoring, Applied Sciences 2026](https://elib.dlr.de/224357/1/Reetz%202026%20-%20Multimodal%20Data%20Analysis%20for%20Railway%20Switch%20Monitoring.pdf). For 58 Dutch switches over 3.5 years, maintenance actions dominated the measurements. Supports reading data in context, not a Swiss rollout-or-pilot choice.
- DLR et al.: [Robust health indicator and rankings for railway point machines using motor current curves, Intelligent Transportation Infrastructure 2026](https://elib.dlr.de/222159/1/Robust_health_indicator_and_rankings_for_railway_point_machines.pdf). For the studied machine type, colder means higher current and longer movement (p. 3). One type, abroad.
- Microsoft Support: [Control and review sources of Microsoft Copilot Chat's responses](https://support.microsoft.com/en-us/microsoft-365-copilot/control-review-sources-copilot-chat). Inline citations open the source file. Citations alone are no differentiator.
- Microsoft Learn: [What is Microsoft 365 Copilot?](https://learn.microsoft.com/en-us/copilot/microsoft-365/microsoft-365-copilot-overview). Grounding in web and work data within the user's permissions.

## Critique

- **Overlap with Microsoft 365 Copilot and with reading.** Copilot Chat already cites files, a Copilot agent could reproduce parts of this demo, and a careful reader finds the same passages. The demo differs in the four checks, refusals in code, a fixed neutral order and a revision-bound note, but whether it surfaces disagreements, conflicts and gaps that reading or Copilot Chat would miss is unknown. Until Case K shows it, the demo and its presenter claim no advantage over either; if Case K shows little difference, most of the value is gone.
- **A verbatim quote can still mislead.** A German quote can pass the four checks and still steer through selection or emphasis, for example D1 p. 4 shown without D6 p. 2, or through an AI translation that drops a negation («reichen nicht aus»), widens the scope (the 8 trial points become all points) or changes a figure. The implementation plan must add checks for both, for example against Case K's expected citations: counter-evidence on the same topic that an answer leaves out, and translations whose negation, scope or figures differ from the quote. Checks and fixed order reduce this without guaranteeing balance; abstaining must not look like a fault.
- **Credibility.** Dossier and process are invented and, until reviewed, made with AI. Asset engineers may find the trade-offs naive; executives may not want to talk to a machine.
- **Voice outside Switzerland North.** Voice mode needs a HUB-015 exception, because Voice Live lists gpt-5.1 as Global and fast transcription and high-definition voices as Data Zone for Switzerland North; latency is unknown. Text only stays the baseline, so the story must work without voice.
- **Recording a person's reasoning.** A confirmed note of a real executive's views could be sensitive; hence scripted role-play and nothing kept beyond the browser session.
- **Closest existing use case.** UC-003 also links every finding to evidence, but serves engineers working with telemetry. UC-005 differs in audience (leadership), input (a versioned dossier) and AI contribution (neutral consultation and a revision-bound note, no diagnosis).

## Open questions

- How do management committees of Swiss infrastructure managers prepare decisions: written decision paper, formal counter-position, fixed lead time, preparation alone?
- Would members use voice for this at all, and is a text-only demo enough for the story?
- Should the dossier be multilingual, for example the counter-position from the south in Italian, to show citations across languages?
- Is a personal preparation note useful, or does it raise governance concerns that should change its form?
- Is "Not clearly supported" understandable to executives, or does it read as a malfunction?
- Does a Voice Live configuration keep all processing in Switzerland North with acceptable latency? If not, does the product owner accept a HUB-015 exception or a text-only demo?
- Can the demo tenant use Copilot Chat for a live comparison, or is the comparison run beforehand and reported?
