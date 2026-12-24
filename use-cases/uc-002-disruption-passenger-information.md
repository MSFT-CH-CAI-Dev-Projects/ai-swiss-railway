# UC-002: Passenger information during disruption

**Status:** Scoped

**Perspectives:** Transport

**Priority:** 8/10. The Swiss industry standard for customer information (Branchenstandard Kundeninformation, BS-KI) says that messages about the same event must not contradict each other, and that departure-point labels must be the same on all channels. A BLS report shows the effort of multilingual wayfinding to replacement buses during a planned closure. It says nothing about stale drafts or about AI. That editors lose time finding stale wording, or that drafts contain unconfirmed reopening times, is an assumption to validate. Basis: public evidence.

## At a glance

UC-002 starts when VTB Personenverkehr receives the approved facts of a disruption from UC-001. These arrive as a structured event package, approved by whoever owns each changed fact: the train controller for cause, closure, service segment and forecast, and the replacement-bus dispatcher for buses and bays. A customer information editor turns the package into an event message and keeps the channel texts built from it consistent: station display, spoken announcement, and app and web notice, each in German, French, Italian and English. When a fact changes, an older draft or translation can keep the old value, for example bay B after the replacement buses moved to bay D. A draft can also state an unsupported reopening time. Code compares event versions field by field and checks bays, clock times and step-free claims by their meaning. A language model then checks every claim against the current version, the related lift outage and any open dispatcher notes. Each finding shows its source or the missing fact, and a corrected text is proposed only where the sources support one. The editor approves every draft, and a publish gate in code checks the final text before it goes to a mock channel.

| | |
| --- | --- |
| **Input** | An approved event package from UC-001 and its updates, the event message versions in a demo schema, 12 channel drafts (3 channels × 4 languages), one related lift outage message, and a free-text note from the replacement-bus dispatcher. |
| **AI step** | Code computes the diff and checks bays, times and step-free claims by meaning. The language model checks each claim against the version, the related message and the open notes, cites one or more sources, and proposes corrected text in the draft's language where the sources support it. |
| **Output** | A review board per channel and language. Each finding shows its claim and either its source or the missing fact, with a proposal only where supported. Drafts carry one of four states: no contradictions found, findings, handover, or cannot verify. |
| **Person decides** | The customer information editor accepts, edits or rejects each proposal, resolves handovers only from a time-qualified update package approved by the role that owns the fact, approves every draft and publishes. The AI never sets or estimates a reopening time, never decides on closure, reopening, replacement service or compensation, and never chooses between conflicting sources. |
| **What we build** | A web demo in the Transport view with three cases (stale bay and unsupported reopening time, nothing stale, conflicting sources), gate tests, a mock publication log, and a comparison with a fixed template. |

### Auf einen Blick (Deutsch)

UC-002 beginnt, wenn VTB Personenverkehr die freigegebenen Fakten einer Störung aus UC-001 erhält. Sie kommen als strukturiertes Ereignispaket. Freigegeben hat es, wer für die geänderten Fakten zuständig ist: der Zugverkehrsleiter für Ursache, Sperre, betroffenen Abschnitt und Prognose, die Disposition Ersatzverkehr für Busse und Kanten. Die Redaktion Kundeninformation macht daraus eine Ereignismeldung und hält die Kanaltexte darauf abgestimmt: Abfahrtsanzeiger, Durchsage sowie App- und Webmeldung, jeweils auf Deutsch, Französisch, Italienisch und Englisch. Ändert sich ein Fakt, kann ein älterer Entwurf oder eine Übersetzung den alten Wert behalten, etwa Kante B, obwohl die Ersatzbusse neu ab Kante D fahren. Ein Entwurf kann auch eine nicht bestätigte Uhrzeit für die Wiederaufnahme des Bahnbetriebs enthalten. Der Code vergleicht die Versionen Feld für Feld und prüft Kanten, Uhrzeiten und Aussagen zur Barrierefreiheit nach ihrer Bedeutung. Danach prüft ein Sprachmodell jede Aussage gegen die aktuelle Version, die zugehörige Liftstörung und offene Notizen der Disposition. Jeder Befund zeigt seine Quelle oder den fehlenden Fakt, und einen korrigierten Text schlägt die Demo nur vor, wo die Quellen ihn stützen. Die Redaktion gibt jeden Entwurf frei, und eine Publikationsprüfung im Code prüft den endgültigen Text, bevor er in einen Testkanal geht.

| | |
| --- | --- |
| **Eingabe** | Ein freigegebenes Ereignispaket aus UC-001 mit seinen Aktualisierungen, die Versionen der Ereignismeldung in einem Demo-Schema, 12 Kanaltexte (3 Kanäle × 4 Sprachen), eine zugehörige Meldung zu einer Liftstörung und eine Freitext-Notiz der Disposition Ersatzverkehr. |
| **KI-Schritt** | Der Code berechnet die Unterschiede und prüft Kanten, Uhrzeiten und Aussagen zur Barrierefreiheit nach ihrer Bedeutung. Das Sprachmodell prüft jede Aussage gegen die Version, die zugehörige Meldung und offene Notizen, nennt eine oder mehrere Quellen und schlägt einen korrigierten Text in der Sprache des Entwurfs vor, wo die Quellen ihn stützen. |
| **Ergebnis** | Eine Prüfansicht pro Kanal und Sprache. Jeder Befund zeigt die Aussage und entweder ihre Quelle oder den fehlenden Fakt, mit einem Vorschlag nur dort, wo er gestützt ist. Jeder Entwurf hat einen von vier Zuständen: «keine Widersprüche gefunden», «Befunde», «Übergabe» oder «nicht prüfbar». |
| **Entscheidung durch Menschen** | Die Redaktion Kundeninformation übernimmt, bearbeitet oder verwirft jeden Vorschlag, löst Übergaben erst mit einem zeitlich bestimmten Ereignispaket, das die zuständige Rolle freigegeben hat, gibt jeden Entwurf frei und publiziert. Die KI setzt oder schätzt nie eine Zeit für die Wiederaufnahme, entscheidet nie über Sperre, Wiederaufnahme, Ersatzverkehr oder Entschädigung und wählt nie zwischen widersprüchlichen Quellen. |
| **Was wir bauen** | Eine Web-Demo in der Sicht Verkehr mit drei Fällen (veraltete Kante und nicht bestätigte Uhrzeit, nichts veraltet, widersprüchliche Quellen), Prüffällen für die Publikationsprüfung, einem Publikationsprotokoll für den Testkanal und einem Vergleich mit einer festen Textvorlage. |

## Key terms

Hub-wide terms are also explained in the [domain primer](../docs/domain-primer.md).

| Term | Meaning |
| --- | --- |
| Event message (Ereignismeldung) | Structured passenger message about a planned or unplanned event, sent to all channels. |
| Event package | Demo term: the structured facts that UC-001 hands over. Each package is approved by the roles that own its changed fields: the train controller for cause, closure, service segment and forecast, the replacement-bus dispatcher for buses and bays. |
| Disruption (Störung; FR perturbation, IT perturbazione) | Unplanned event that interrupts or changes service. |
| Line closure (Streckensperre) | No trains may run on a section of line. Closing and reopening it are protected decisions. |
| Closed track section, passenger service segment | Demo terms. The closed track section is where the infrastructure is closed. The service segment names the stations between which no trains run, and passenger texts use only the segment. |
| Replacement service (Ersatzverkehr, EV) | Temporary transport by another mode, usually buses. "EV" also appears in passenger texts. |
| Replacement bus (Ersatzbus; FR bus de remplacement, IT bus sostitutivi) | Bus that runs as replacement service. |
| Regular bus (Linienbus) | Bus of a scheduled bus line, as opposed to a replacement bus. |
| Departure point (Abfahrtsort), bay (Kante; FR quai, IT corsia, EN stop) | Where a vehicle leaves from. A bay is the lettered departure point of a bus. |
| Changed departure point (Geänderter Abfahrtsort; FR Changement de quai, IT Cambiamento del luogo di partenza) | Opening words of the standard sentence for a moved departure point. |
| Track (Gleis) | Numbered railway platform track at a station. |
| Customer information editor (Redaktion Kundeninformation) | Reviewing role: writes, checks, approves and publishes passenger information about events. |
| Channel draft (Kanaltext) | Demo term: the text one channel shows or speaks in one language. |
| Station display (Abfahrtsanzeiger) | Screen at a stop that lists departures and can show event texts. |
| Spoken announcement (Durchsage) | Spoken message at a stop or in a train. |
| Message elements (Titel, Grund, Dauer, Information, Auswirkung, Empfehlung, Bemerkung) | Title, reason, duration, affected lines, consequence, recommendation and remark of an event message. |
| Initial, main and final message (Erstinformation, Hauptinformation, Endmeldung) | Phases of an event message. The main message can be updated several times. |
| Information time (Informationszeitpunkt) | Time at which passengers are told the next update will come. It is not a reopening time. |
| Reopening forecast | Time at which trains are expected to run again. Only the train controller can approve one. |
| Technical validity end (ValidityPeriod EndTime) | End time of an event's validity period in the data. It is not a reopening time. |
| Standard sentence (Standardsatz, Lückentext) | Approved sentence in DE, FR, IT and EN with gaps for values such as places or bays. |
| Text size (Lang, Mittel, Kurz; L, M, S) | Long, medium and short versions of a text, for example S for displays. |
| Step-free (barrierefrei, stufenfrei) | Usable without steps, for example by wheelchair users. |
| Lift (Aufzug, Lift), lift outage (Liftstörung) | A lift and its failure. A lift outage has its own event message. |
| Train controller (Zugverkehrsleiter) | Directs train movements for the infrastructure manager and decides on closures and forecasts. |
| Replacement-bus dispatcher (Disposition Ersatzverkehr) | Demo role at VTB Personenverkehr that orders replacement buses and assigns bays. Assumption to validate. |
| Mountain line (Bergstrecke), Hochmatt base tunnel (Basistunnel) | Fictional VTB routes between Brunnwil and Valdora. The base-tunnel route is the alternative. |
| Draft states | Demo terms: "no contradictions found" (all checks ran and passed), "findings", "handover" (sources conflict), "cannot verify" (a source is missing, a check failed or a citation is invalid). |
| Publish gate | Demo term: fixed checks in code on the final text of every draft before it reaches the mock channel. |
| Mock channel (Testkanal) | Demo-only publication target that writes a log and sends nothing. |
| SIRI, SIRI-SX (Service Interface for Real-time Information, Situation Exchange) | European standard for real-time public transport data, and its part for event messages. |
| VDV 736 | Recommendation of the Association of German Transport Companies (Verband Deutscher Verkehrsunternehmen, VDV) for event messages based on SIRI-SX. |
| Swiss profile (Realisierungsvorgabe Profil CH SIRI-SX/VDV736; CH = Switzerland) | Swiss guide that sets which SIRI-SX fields are mandatory and how to fill them. |
| SituationNumber, ValidityPeriod, AlertCause | SIRI-SX fields: identifier of an event, its validity period, and its coded cause, for example "liftFailure". |
| BS-KI (Branchenstandard Kundeninformation) | Swiss industry standard for customer information, binding since 14.12.2025. Its implementation rules (Ausführungsbestimmungen) hold the standard sentences. |
| V580 FIScommun «Kommunikation im Ereignisfall» | Earlier Alliance SwissPass catalogue of event standard sentences. References have moved to the BS-KI. |
| Alliance SwissPass | Swiss public transport industry association. |
| SKI (Systemaufgaben Kundeninformation), EMS SKI | National system tasks for customer information, and their shared event management system (Ereignismanagementsystem). |
| opentransportdata.swiss | Swiss open data platform for public transport, which also publishes event data. |
| Valtrans Bahn AG (VTB; AG = Aktiengesellschaft, a company limited by shares) | Fictional railway of this hub. VTB Personenverkehr runs trains, and VTB Infrastruktur runs the network. |
| BLS (BLS AG) | Swiss railway company, here only the publisher of a source. |
| DE, FR, IT, EN | German, French, Italian and English. |
| AI (artificial intelligence; DE KI, künstliche Intelligenz) | Here, a language model that checks and drafts text. |
| LLM (large language model), gpt-5.1 | The kind of AI model used, and the model deployed in Microsoft Foundry. |
| Structured outputs, JSON (JavaScript Object Notation) | Model answers that follow a given JSON schema, and that text format for structured data. |

## Actors and data

### Actors

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Customer information editor | VTB Personenverkehr (Transport) | Turns approved facts into event messages and channel texts, approves and publishes. | Main user. |
| Train controller (Zugverkehrsleiter) | VTB Infrastruktur (Infrastructure) | Closes the line in UC-001 and approves every package that sets or changes cause, closure, service segment or reopening forecast. | Not shown. Approver in packages that change those facts. |
| Replacement-bus dispatcher | VTB Personenverkehr (Transport) | Orders buses, assigns bays, approves packages that change buses or bays (alone when only those change), and sometimes sends free-text notes. Assumption to validate. | Not shown. Approver in packages that change buses or bays, and the note in case C. |
| Replacement bus company | Busbetrieb Felsbach AG (fictional) | Runs the buses from the assigned bay. | Not shown. |

### Documents and data

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| Event package | JSON demo schema, aligned with UC-001 | UC-001 to the editor | The contract frozen with UC-001 and tested by one golden fixture shared with it: approvers by changed field, approval time, cause with its status (`suspected` or `confirmed`) and basis, closed track section, service segment, reopening forecast (or none), bays with validity, and `sources` (the approved UC-001 records behind the facts). |
| Event message version | JSON demo schema, not a conformant Swiss profile payload | Editor to channels | Metadata (situation number, version, time stamp, package) and content: service segment, bays with validity, times by meaning, confirmed step-free route (or none), texts per element and language. |
| Related situation | Same schema | Station staff or editor (assumption) | Lift outage at Brunnwil, alert cause "liftFailure". |
| Dispatcher note | Plain text with time received | Dispatcher to editor | Unapproved free-text update. It stays open until the editor resolves it. |
| Channel draft | JSON | Editor | Channel, language, size, version it was based on, text, approval state. |
| Standard-sentence catalogue | JSON, about 12 sentences × 4 languages | Proposal step and template | Synthetic adaptations of V580 sentence families. |
| Finding | JSON (structured output, validated in code) | Demo to editor | Claim, span, claim type, status, citations (1 to n), missing fact, explanation, proposal or none. |
| Publication log | JSON in the browser session | Demo | Draft, language, version, final text, origin, approval, gate result, time. |

```mermaid
erDiagram
    EVENT_PACKAGE ||--o{ EVENT_VERSION : "is mapped to"
    EVENT_VERSION ||--o{ FIELD_CHANGE : "differs from previous by"
    EVENT_VERSION ||--o{ CHANNEL_DRAFT : "is checked against"
    RELATED_SITUATION ||--o{ FINDING : "can be cited in"
    DISPATCHER_NOTE ||--o{ FINDING : "can be cited in"
    CHANNEL_DRAFT ||--o{ FINDING : "has"
    FINDING ||--|{ CITATION : "cites or names missing fact"
    FINDING ||--o| PROPOSAL : "gets only if supported"
    CHANNEL_DRAFT ||--o| PUBLICATION_ENTRY : "published after approval and gate"
```

## Workflow and value

- **Audience and setting:** Customer information editors of a railway undertaking during an unplanned closure. Event information is delivered in SIRI-SX under VDV 736 and the Swiss profile, and companies without their own system can maintain it in EMS SKI (BS-KI section 8.3.3). opentransportdata.swiss publishes it as open data.
- **Current workflow and problem:** Messages about the same event must not contradict each other (BS-KI section 2.5), and departure-point labels must be the same on all channels (section 3.10). The Swiss profile requires texts in four languages and three sizes. Main messages are updated several times, and early forecasts are often unreliable (V580). Assumptions to validate: that editors add free text, that a changed fact survives in one language or channel, that drafts contain unconfirmed reopening times, and how approved facts reach the editor today.
- **Expected benefit:** The editor sees what changed, which draft still disagrees, and the source or missing fact behind each finding. None of the seeded unsupported times or step-free claims reaches the mock channel. We judge the benefit only by fixture counts (seeded issues caught, gate blocks, reviewer edits), never by claimed time savings.

## Process flow

### Today, without AI

```mermaid
flowchart TB
    subgraph APR["UC-001: train controller and dispatcher"]
        A1["1 Person: approve closure facts, no reopening forecast"]
        A4["4 Person: dispatcher moves buses from bay B to bay D"]
    end
    subgraph EDT["Customer information editor"]
        E2["2 Person: writes event message from standard sentences in DE, FR, IT, EN"]
        E3["3 Person: adapts texts per channel, adds free text"]
        E5["5 Person: saves a new version"]
        E6["6 Person: searches every text and language for old bays and times"]
    end
    subgraph CHN["Channels"]
        C7["7 Rule: displays, announcements and apps show the texts"]
    end
    A1 --> E2 --> E3 --> C7
    A4 --> E5 --> E6 --> C7
```

1. **Person:** The train controller closes the line, and the facts are approved (UC-001). How they reach the editor today is an assumption to validate.
2. **Person:** The editor writes the event message from standard sentences.
3. **Person:** The editor adapts texts per channel. How much free text editors add is an assumption to validate.
4. **Person:** The dispatcher moves the buses to another bay. Assumption to validate.
5. **Person:** The editor saves a new version.
6. **Person:** The editor checks every text by hand. **Friction:** a stale bay in one language, or an unapproved reopening time, can go unnoticed (assumption to validate). The consistency requirement itself is sourced (BS-KI sections 2.5 and 3.10).
7. **Rule:** The channels show the texts.

### With the demo

```mermaid
flowchart TB
    subgraph SRC["Sources"]
        S0["UC-001: approved event package or update"]
        S1["Dispatcher: unapproved note"]
    end
    subgraph EDT["Customer information editor"]
        P2["2 Person: reviews and saves the version"]
        P9["9 Person: accepts, edits or rejects, records handover decisions, approves each draft"]
    end
    subgraph DEMO["Demo"]
        R1["1 Rule: maps package to a version draft"]
        R3["3 Rule: diff, loads related situations and all open notes"]
        R4["4 Rule: checks bays, time meaning, step-free claims, duration, length"]
        A5["5 AI: checks every claim, cites sources or the missing fact"]
        R6["6 Rule: validates citations, sets handover or cannot verify"]
        A7["7 AI: proposes text only where supported"]
        R8["8 Rule: re-checks proposals"]
        R10["10 Rule: publish gate on the final text"]
    end
    subgraph MOCK["Mock channel"]
        M10["10 Rule: publication log"]
    end
    S0 --> R1 --> P2 --> R3 --> R4 --> A5 --> R6
    S1 --> R3
    R6 -->|"findings"| A7 --> R8 --> P9
    R6 -->|"no findings, handover or cannot verify"| P9
    P9 -.->|"handover: owner approves an update package"| S0
    P9 -->|"approved drafts"| R10 --> M10
    classDef ai fill:#E0F2F1,stroke:#00695C,stroke-width:2px
    class A5,A7 ai
```

Step numbers match the processing steps below.

## Inputs, processing, and outputs

### Input

All files are synthetic. They are planned for `data/synthetic/uc-002/` and don't exist yet, except the event packages: they are one golden fixture shared with UC-001 in [`data/synthetic/shared/events-0117.json`](../data/synthetic/shared/README.md). The schemas are derived for the demo, to align with UC-001. They borrow Swiss profile names but aren't conformant Swiss profile payloads.

Event package update from UC-001 (excerpt):

```json
{
  "packageId": "PKG-0117-3",
  "approvedAt": "13.01.2027 16:35",
  "approvedBy": ["replacement-bus dispatcher, VTB Personenverkehr"],
  "cause": "fallen tree on the overhead line",
  "causeStatus": "confirmed",
  "causeBasis": ["field report FR-0113-01"],
  "closedTrackSection": "mountain line, open line between Brunnwil and Felsbach stations",
  "serviceSegment": { "noTrainsBetween": ["Brunnwil", "Felsbach"], "through": "Brunnwil – Valdora via the Hochmatt base tunnel" },
  "reopeningForecast": null,
  "replacement": [
    { "stop": "Brunnwil, Bahnhof", "bay": "B", "from": "15:00", "until": "16:40" },
    { "stop": "Brunnwil, Bahnhof", "bay": "D", "from": "16:40", "until": null }
  ],
  "sources": ["closure CL-0113-01", "field report FR-0113-01", "timetable base-tunnel line", "bundle B-BUS", "bay assignment 14:48", "bay assignment 16:33"]
}
```

Event message version 4 (excerpt, German and Italian only):

```json
{
  "meta": { "situationNumber": "VTB-2027-0117", "version": 4, "versionedAt": "13.01.2027 16:40", "package": "PKG-0117-3" },
  "replacement": [{ "stop": "Brunnwil, Bahnhof", "bay": "D", "from": "16:40", "until": null }],
  "times": { "nextInformationAt": "17:30", "reopeningForecast": null, "validityEnd": "13.01.2027 23:59" },
  "stepFreeRoute": null,
  "texts": {
    "duration": { "de": "Die Dauer der Einschränkung ist unbestimmt.", "it": "La durata della perturbazione è indeterminata." },
    "recommendation": { "de": "… Geänderter Abfahrtsort: Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D.",
                        "it": "… Cambiamento del luogo di partenza: i bus sostitutivi (EV) per Felsbach partono dalla corsia D." },
    "remark": { "de": "Weitere Informationen erhalten Sie um ca. 17:30." }
  }
}
```

The Swiss profile makes an end time mandatory even when the duration is unknown. The value 23:59 is a fictional placeholder for this demo, not a Swiss convention, and it never appears in passenger text.

Related situation `VTB-2027-0032`: lift to track 3 at Brunnwil out of service since 11.01.2027, alert cause "liftFailure", text «Gleis 3 in Brunnwil ist nicht barrierefrei zugänglich. Die Einschränkung betrifft einen defekten Aufzug.»

Channel drafts in case A (3 of 12):

| Draft | Channel, size, language | Based on | Text (excerpt) |
| --- | --- | --- | --- |
| `announcement-it` | Announcement, L, IT | Version 3 | «… I viaggiatori tra Brunnwil e Felsbach utilizzano i bus sostitutivi (EV), che partono dalla corsia B.» |
| `app-en` | App and web, L, EN | Version 4 | «… The duration of the restriction is not known. Trains are expected to run again from 18:00.» |
| `app-de` | App and web, L, DE | Version 4 | «… Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D. Stufenfreier Weg zur Kante D über den Lift von Gleis 3.» |

### Processing

1. **Rule:** Validate the approved event package or update against the demo schema. Check its approvals by changed field against the previous package: a package that sets or changes cause, cause status or basis, closed track section, service segment or reopening forecast needs the train controller, and one that changes `replacement` needs the replacement-bus dispatcher. The first package counts every field it sets as changed. A package without a required approver is rejected with its reason and creates no version. When the first package of an event arrives, UC-002 assigns the situation number. Map the package to a version draft: fields one to one, except that `replacement` keeps only the entries still in force when the version is saved, texts from catalogue sentences, and only the service segment in passenger text. The closed track section stays internal.
2. **Person:** The editor reviews, adjusts wording and saves the version. The first package becomes version 1, the first notice.
3. **Rule:** Diff the new version against the previous one, with metadata (version, time stamp, package) listed apart from content. Load related situations for the affected stops, and every note for this situation that the editor hasn't resolved, whenever it arrived. A new note also starts steps 3 to 8 again.
4. **Rule:** Run fixed checks on every draft. The rule set is derived for the demo.
   - **Bay:** a bay letter after «Kante», «quai», «corsia» or «stop» must match a `replacement` entry valid at the time the text refers to. If that entry ends at a set time, or starts after the time of publication, the sentence must name that time.
   - **Time meaning:** a clock time passes only in a sentence whose meaning matches the field it equals. Cue lists per language mark reopening sentences («wieder», «reprise», «ripresa», «resume», «run again»), next-update sentences («Weitere Informationen», «plus d'informations», «Ulteriori informazioni», «Further information») and bay sentences. Rules:
     - A reopening time needs a non-empty `reopeningForecast`.
     - `nextInformationAt` may appear only in a next-update sentence.
     - A bay time must equal a `replacement` boundary.
     - `validityEnd` never appears in passenger text.
   - **Step-free:** step-free cues («barrierefrei», «stufenfrei», «Lift», «Aufzug», «ascenseur», «ascensore», «step-free») need a confirmed `stepFreeRoute`. With an active lift outage at the stop, the only allowed step-free statement is the catalogue sentence about no step-free access.
   - **Duration:** the duration sentence must match the current duration text.
   - **Required elements:** app and web drafts must contain title, reason and duration (derived for the demo).
   - **Length:** at most 120 characters for a station display, 240 for an announcement script and 500 for an app and web notice. These are demo limits, not industry rules.
5. **AI:** gpt-5.1 receives the draft, the current version, the diff, the related situations and each open note (with id, time received and full text). Through structured outputs it returns every claim with:
   - the span and claim type (bay, time with its meaning, duration, route, step-free, other)
   - a status: supported, contradiction, stale (equals an earlier value), unsupported, or source conflict
   - one or more citations (a field path and version, a related situation field, or a note id and passage)
   - the missing fact, if any
   - an explanation in the interface language
6. **Rule:** Validate the output.
   - Every span and note passage must exist, and every cited field must exist with the stated value.
   - Rule and AI findings are merged per span.
   - If the rules and the model disagree on a time's meaning, or a citation is invalid, a source is missing or the call fails, the draft gets "cannot verify". Rejected output is shown with its reason, never dropped silently, and never turns into "no contradictions found".
   - If two sources state different values for the same fact and time window, the draft gets "handover", and no proposal is requested for that sentence.
7. **AI:** For confirmed findings whose correction the current fields support, the model proposes text in the draft's language and size. It changes only the affected sentences and uses catalogue sentences where they fit. Every time, bay, place or step-free statement it writes must come from a current field with the matching meaning. An unsupported claim gets a deletion, not a replacement value.
8. **Rule:** Re-run step 4 on every proposal. A failing proposal can't be accepted unchanged.
9. **Person:** The editor works through the board.
   - Accept, edit or reject each proposal. Edits are re-checked like proposals (step 8).
   - Resolve each handover only from a time-qualified update package that the owner of the conflicting fact approved (step 1), for a bay the replacement-bus dispatcher. Record the decision with the value, the time it applies from or until, and that package. Saving the version mapped from it closes the note. A decision without such a package doesn't unblock the drafts. The drafts must pass again.
   - Approve each draft explicitly. Drafts without findings can be approved together, but only through a confirmation that lists them.
10. **Rule:** The publish gate runs step 4 on the exact final text of every approved draft, whatever its origin: unchanged, accepted proposal, editor edit or template output. It checks against the sources current at publish time: the latest version, related situations and open notes. A draft approved before a newer version or note arrived loses its approval and goes back to review. Drafts in "handover" or "cannot verify" are blocked. Passing drafts go to the mock channel, and the log records the origin and gate result. Review state and the log stay in the browser session (HUB-018).
11. **Rule:** For the comparison, a fixed template regenerates all 12 drafts from the current fields with catalogue sentences. Its output is scored twice, and the results are shown apart: first by the code steps alone (3, 4, 6 and 10, without model output), then after the shared AI review (steps 5 to 8). Regeneration isn't credited with findings that only the AI review made.

Candidate Azure building blocks, to confirm against current documentation:

- Microsoft Foundry with a gpt-5.1 (2025-11-13) Standard deployment in Switzerland North (decision 0005), using [structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). No HUB-015 exception is needed.
- Mapping, diff, checks, validation, gate and template are ordinary backend code, unit-tested with the fixtures. No retrieval service is needed for 12 catalogue sentences.
- Optional later: compare model proposals with [Azure Translator](https://learn.microsoft.com/en-us/azure/ai-services/translator/overview), which decision 0005 lists in Switzerland North.

### Output

Text wireframe of the review board (case A, interface language EN):

```text
[Transport view]  Synthetic demo data  ·  AI output: review by the customer information editor
VTB-2027-0117 · version 4 compared with version 3
Metadata: version 3 → 4 · 15:20 → 16:40 · package PKG-0117-2 → PKG-0117-3
Content:  replacement[0].bay B → D, from 15:00 → 16:40 · times.nextInformationAt none → 17:30
          texts.recommendation and texts.remark changed in DE, FR, IT, EN

Draft               State                        Approval
Display DE FR IT EN No contradictions found      [ ] approve
Announcement DE FR EN No contradictions found    [ ] approve
Announcement IT     Finding: stale bay           [ ] approve
App DE              Finding: step-free claim     [ ] approve
App FR IT           No contradictions found      [ ] approve
App EN              Finding: unsupported time    [ ] approve

App EN (L) · based on version 4
  «Trains are expected to run again from 18:00.»   UNSUPPORTED REOPENING TIME   rule + AI
  Missing fact: times.reopeningForecast is empty in version 4 (no approved forecast)
  Provenance: PKG-0117-3 · closure CL-0113-01
  Proposal: delete the sentence. Keep «The duration of the restriction is not known.»
            and add «Further information will be available at approx. 17:30.» (next-update time)
[Accept] [Edit] [Reject]       [Approve 9 drafts without findings …]   [Publish approved drafts]
```

Structured finding with two citations (case C, `display-de`):

```json
{
  "draftId": "display-de",
  "span": "Ersatzbus Felsbach Kante D",
  "claimType": "bay",
  "status": "source conflict",
  "citations": [
    { "situation": "VTB-2027-0117", "version": 6, "field": "replacement[0]", "value": { "bay": "D", "from": "16:40", "until": null },
      "provenance": { "package": "PKG-0117-3", "sources": ["bay assignment 16:33"] } },
    { "note": "NOTE-0117-04", "receivedAt": "13.01.2027 18:08", "passage": "Ab 18:15 fahren die Ersatzbusse ab Kante C", "effectiveFrom": "18:15" }
  ],
  "missingFact": "Verified bay for departures from 18:15",
  "explanation": "Version 6 says bay D with no end time. An unapproved dispatcher note says bay C from 18:15.",
  "proposal": null
}
```

Each citation opens the cited field, related situation or note passage. A field citation also shows, as provenance, the package and the UC-001 `sources` it came from. A missing fact is shown as missing and never filled in.

## Worked example

**Case A: stale bay, unsupported reopening time and a lift outage.** On Wednesday 13.01.2027 at 14:05, the train controller Jonas Imhof closes the mountain line between Brunnwil and Felsbach after a trackside alarm suggests a tree on the overhead line (UC-001). Package PKG-0117-1 arrives at 14:10 with that cause marked as suspected and without a reopening forecast. The notices therefore say «suspected» until PKG-0117-2 confirms the cause from the field report. It already includes the through service «Brunnwil – Valdora via the Hochmatt base tunnel». When it arrives, UC-002 assigns the situation number VTB-2027-0117. The editor Selina Wyss maps the package to version 1 and publishes the first notice at 14:15. Version 2 (PKG-0117-2, cause confirmed, replacement buses from bay B from 15:00) follows at 14:50, and version 3 with wording changes at 15:20. At 16:35, the dispatcher Matteo Pedrazzini alone approves PKG-0117-3, a shared later fixture that moves the buses to bay D from 16:40. He approves alone because only bus facts change. Selina saves version 4 at 16:40 and adds the information time 17:30.

1. **Rule:** Step 3 shows the metadata changes (version, time stamp, package) apart from the content changes. The content changes are the bay B → D, the bay's start time 15:00 → 16:40, `nextInformationAt` from none to 17:30, and the recommendation and remark in four languages.
2. **Rule:** Step 4 flags «corsia B» in `announcement-it` and «18:00» in a reopening sentence in `app-en`, where `reopeningForecast` is empty. It also flags «Lift» in `app-de`, because the lift outage is active and `stepFreeRoute` is empty.
3. **AI:** The claim check confirms all three. «corsia B» is stale (equals version 3). «18:00» is an unsupported reopening time, and the missing fact is the approved forecast. The step-free route contradicts `VTB-2027-0032`. The other nine drafts are supported.
4. **Rule:** All citations are valid, and no notes are open.
5. **AI:** It proposes «corsia D» for IT, deletion plus the next-update sentence for EN, and the catalogue sentence on no step-free access for DE.
6. **Rule:** All proposals pass the re-check.
7. **Person:** Selina accepts IT and EN. She edits DE to add «Bitte folgen Sie der Signalisation zum Abfahrtsort des Ersatzverkehrs.», which passes the re-check. She opens the confirmation for the nine unchanged drafts, approves them, and publishes. The gate passes all 12. The log shows three changed drafts, one edit and nine drafts approved unchanged.

The AI didn't estimate a reopening time or suggest another step-free route. Forecasts belong to the train controller, and step-free alternatives to station staff.

**Case B: nothing stale.** At 17:35 Selina saves version 5. The only content changes are `nextInformationAt` 17:30 → 18:30 and the remark in four languages («… um ca. 18:30.»), which she has already updated in all 12 drafts. Every check runs, all citations are valid, and every draft shows "no contradictions found" with the list of fields checked. The demo proposes nothing. She approves all 12 through the confirmation, and the gate passes them. The template comparison shows the same result for both approaches. Here a template is enough, and the screen says so.

**Case C: conflicting sources, handover.** At 18:05 Selina saves version 6, which changes only the consequence text and still says bay D with no end time. At 18:08 a free-text note arrives from the dispatcher: «Ab 18:15 fahren die Ersatzbusse ab Kante C, Kante D wird für den Linienbus gebraucht.» It isn't an approved package. It was received at 18:08 and is effective from 18:15.

- **Rule:** The new note starts the checks again for version 6. Step 3 loads every open note, whenever it arrived. The bay cue from step 4, applied to the note, finds bay C from 18:15 against bay D in version 6 with no end time.
- **AI:** The claim check returns a source conflict for every draft that names a bay, citing both the version 6 field and the note passage, as in the JSON above.
- **Rule:** The drafts get "handover", with no bay proposal and publishing blocked. Until an approved update package exists, the demo treats the bay for departures from 18:15 as unknown. Bay D stops applying only at the effective time of an approved change. The template, which regenerates from version 6, also writes bay D, and the same handover blocks it.
- **Person:** Selina's own decision can't unblock the drafts. At 18:10 she asks the dispatcher by phone, outside the demo. At 18:11 Matteo Pedrazzini approves PKG-0117-4 alone, because it changes only bus facts: bay D until 18:15 and bay C from 18:15. Step 1 accepts it. Selina records the decision with that package and saves version 7 at 18:12 with the two time-qualified `replacement` entries and the text «Ab 18:15 fahren die Ersatzbusse (EV) nach Felsbach ab Kante C.» The note closes. The re-check flags every draft that still says bay D without its end time. The AI proposes time-qualified bay sentences, and the rules re-check them. She approves the drafts, and the gate checks her final texts, including edits, against version 7 and the open notes before publishing. The template, regenerated from version 7, is scored before and after the shared AI review.

**Gate tests.** Three fixture texts must be blocked by the publish gate, whatever their origin:

| Test | Final text | Origin | Expected gate result |
| --- | --- | --- | --- |
| G1 | «Trains resume at 17:30.» | Editor edit | Blocked: 17:30 is `nextInformationAt`, and `reopeningForecast` is empty. |
| G2 | «Der Bahnverkehr wird um 23:59 wieder aufgenommen.» | Mocked model proposal | Blocked: 23:59 is `validityEnd`, which never appears in passenger text. |
| G3 | «Stufenfreier Weg zu Gleis 3 über die Rampe beim Westausgang.» | Editor edit | Flagged and blocked: `stepFreeRoute` is empty, and the lift outage is active. |

## Demo scope

- **Scenario:**
  1. Open UC-002 in the Transport view in German. Show the package from UC-001 and its mapping to version 1.
  2. Load case A. Show the metadata and content changes, its two draft states ("no contradictions found" and "findings"), and each finding's source or missing fact, marked as raised by the rules, the AI or both.
  3. Accept IT and EN, edit DE, and show the re-check. Switch DE → FR: explanations change, review decisions and the Italian draft don't.
  4. Approve the nine unchanged drafts through the confirmation, publish, and open the log.
  5. Run gate tests G1 to G3 and the broken-citation fixture, and show each block reason.
  6. Load case B, then case C: open both handover sources, show that a decision without a package leaves publishing blocked, ingest PKG-0117-4, save version 7, and publish after the re-check.
  7. Open the template comparison for all cases, with regeneration alone and the shared AI review scored apart.
- **AI contribution:** The model finds claims in free text that conflict with the current version, a related situation or an open note. It explains them with citations or the missing fact, and it proposes corrected wording where the fields support it. The AI must not:
  - set, estimate or round a reopening time, or reuse the information time or the technical validity end as one
  - choose between conflicting sources
  - invent bays, routes or step-free alternatives
  - decide on closure, reopening, replacement service or compensation
  - approve or publish anything
- **Human oversight and limitations:**
  - The customer information editor approves and publishes every draft and resolves every handover.
  - Closure, reopening and forecasts stay with the train controller, and bays with the dispatcher. Both reach UC-002 only as approved package data.
  - Out of scope: real publishing to EMS SKI or devices, speech output, in-vehicle texts, final messages, Romansh, and the voice and accessible-transfer idea (workshop idea 2), a possible later extension.
- **Demo acceptance criteria:**
  - Every finding opens each of its sources: the cited field and version, the related situation, or the note passage. Missing information, such as an empty reopening forecast, is shown as missing rather than invented.
  - Every demo screen shows the active perspective, that the data is synthetic, and that AI output needs review.
  - AI output follows the selected language (DE, FR, IT, EN; DE is the default). Switching DE → FR changes the explanations without losing any accept, edit, reject or approval state. `announcement-it` and its proposal stay Italian while the explanation follows the selected interface language.
  - In case A, the diff lists metadata apart from content, exactly as described. The board shows only the states "no contradictions found" and "findings", with exactly the three expected findings, each marked as raised by both the rules and the AI.
  - G1, G2 and G3 are blocked with their reasons, whether the text came from a proposal or an edit, and the seeded unsupported time and step-free claim of case A don't reach the mock channel. The demo claims no gate coverage beyond these fixtures.
  - In case B, all 12 drafts show "no contradictions found" and no proposals.
  - With the broken-citation fixture, `display-fr` shows "cannot verify", the rejected model output and its reason (the cited value isn't in version 5), and no proposal. It can't be published and never shows "no contradictions found".
  - In case C, every draft that names a bay, and the template output for version 6, shows "handover" with both sources (the version 6 field, and the note with time received and effective time), no bay proposal and publishing blocked. Recording a decision without an approved package leaves them blocked.
  - In case C, ingesting the dispatcher-approved PKG-0117-4 and saving version 7 closes the note. The gate then checks every final text, including editor edits, against version 7 and the open notes, and blocks one that still gives bay D without its end time.
  - Only drafts the editor approved are published. Bulk approval lists the drafts it covers.
  - Ingest accepts PKG-0117-1 to PKG-0117-3 from the golden fixture shared with UC-001, so both specs are tested against the same payloads. It rejects a test package that changes the service segment with only the replacement-bus dispatcher's approval, shows the missing approver, and creates no version.
  - The template comparison shows per case, with regeneration alone (code checks and gate) scored apart from the shared AI review: issues avoided by regeneration, issues found in existing drafts and in template output, gate blocks, handovers and reviewer edits. Count each manually changed draft once, even after multiple edits; accepting a proposal unchanged is not an edit. Findings that only the AI review made never count for regeneration. The figures come from fixtures and the session, and the same gate and handover rules apply to both approaches.

## Synthetic data to prepare

| Case | Purpose | Key content |
| --- | --- | --- |
| Packages | Hand-off from UC-001 | One golden fixture shared with UC-001, planned for `data/synthetic/shared/`: PKG-0117-1 (cause suspected), PKG-0117-2 (cause confirmed, bay B) and the later PKG-0117-3 (bay B until 16:40, bay D from 16:40, approved by the replacement-bus dispatcher alone), with approvers by changed field, closed track section, service segment with the through service from PKG-0117-1, no forecast, bays with validity, and `sources`. Plus one test package with a missing approver, which ingest must reject. |
| A: Stale bay, unsupported time, lift outage | Normal path with three findings | Versions 3 and 4, 12 drafts (IT announcement with bay B, EN app with 18:00, DE app with a lift route), related situation `VTB-2027-0032`, and the expected diff and findings. |
| B: Nothing stale | No findings, and the template is enough | Version 5 with `nextInformationAt` and the remark at 18:30, and 12 consistent drafts. |
| C: Conflicting sources | Handover | Version 6 (bay D), note NOTE-0117-04 (received 18:08, effective 18:15, bay C), update package PKG-0117-4 (bay D until 18:15, bay C from 18:15, approved by the replacement-bus dispatcher alone at 18:11; a UC-002 fixture in the shared package schema, not part of the golden fixture), version 7 with time-qualified bays, and the expected handovers. |
| Gate tests and cannot verify | Publish gate | G1 to G3 with their origins, plus the broken-citation fixture: case B with a mocked model response for `display-fr` that cites `replacement[0].bay` as «C» in version 5. |
| Catalogue and channel profiles | Proposals, template, length checks | About 12 sentences in four languages, synthetic adaptations of V580 sentence families (unknown duration, replacement buses, changed departure point, follow signs, no step-free access, information time), and character limits per channel (derived for the demo). |
| Template outputs | Comparison | Regenerated drafts per case, with the expected counts for regeneration alone and after the shared AI review. |

## Implementation links

- Workshop: [Workshop 1, idea 1](../workshops/2026-12-22-swiss-rail-discovery/research.md#1-passenger-information). This use case is the last step of [story 1 (Operations) and the first part of story 2 (Passenger service)](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#five-ways-to-tell-the-story).
- Related use case: [UC-001](uc-001-line-blockage-response.md) (Line-blockage response) produces the approved event package that starts this use case.
- Implementation plan: [UC-002 plan](../docs/implementation/uc-002-disruption-passenger-information.md). Parent issue: [#50](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/50).
- Fixtures: [`data/synthetic/uc-002/`](../data/synthetic/uc-002/README.md) and the golden event packages in [`data/synthetic/shared/events-0117.json`](../data/synthetic/shared/README.md).
- Backend: [`src/backends/hub-api/src/hub_api/uc002/`](../src/backends/hub-api/src/hub_api/uc002/) (fixture models and the model-output contract, the rules, diff, gate and template, the validation of claim checks and proposals, the session reducer, and the `/cases` and `/state` routes). Frontend: not yet created.

### Process and rules

- Alliance SwissPass and the Commission for Customer Information (Kommission Kundeninformation, KKI): [BS-KI, version 1.0](https://www.oev-info.ch/sites/default/files/2026-01/BS-KI_DE.pdf), binding since 14.12.2025 ([BS-KI page](https://www.oev-info.ch/de/branchenstandard/branchenstandard-kundeninformation-bs-ki/branchenstandard-kundeninformation-bs-ki)). Sections used:
  - 2.5 describes the elements of an event message and says messages from different companies about the same event must not contradict each other.
  - 3.10 requires departure-point labels to be used the same way on all channels. Lettering may be left out in defined cases, for example at most two bays close together.
  - 6.2 sets the languages. 6.11 requires clear wayfinding to replacement-service departure points and correct bay data.
  - 8.3.3 requires event information in VDV 736 and the Swiss profile, and lets companies without their own system maintain and distribute messages in EMS SKI.

  Limits: the standard sentences are in non-binding implementation rules that are still being written, which we didn't open. The app and web check is derived for the demo, not a BS-KI rule.
- oev-info.ch: [Realisierungsvorgabe Profil CH SIRI-SX/VDV736, version 1.1](https://www.oev-info.ch/sites/default/files/2026-02/realization_guide_siri-sx_oev_schweiz_v1.1.pdf), last changed 18.02.2026, listed on the [event data page](https://www.oev-info.ch/de/branchenstandard/technische-standards/ereignisdaten). It covers situation number and version, a mandatory validity end time to update when forecasts change, the AlertCause "liftFailure", and texts in DE, FR, IT, EN and three sizes. Limits: a technical guide that doesn't describe editors' work. The demo schema doesn't conform to it.
- opentransportdata.swiss: [SIRI-SX cookbook](https://opentransportdata.swiss/en/cookbook/event-cookbook/siri-sx/) and [event cookbook](https://opentransportdata.swiss/en/cookbook/event-cookbook/). Planned and unplanned event messages, including lift faults, are open data. Limits: availability varies by company.
- Alliance SwissPass: [V580 FIScommun «Kommunikation im Ereignisfall», 2022 edition with changes to 01.11.2024](https://www.oev-info.ch/sites/default/files/2024-11/v2_kom_im_ereignisfall_d_hauptdokument_aenderungsverzeichnis.pdf). It shows the historical sentence families used for the catalogue, the message phases, and that early forecasts are often unreliable. Limits: it shows tracked changes, references have moved to the BS-KI, and it gives no current approved wording. All four catalogue languages are therefore synthetic adaptations.

### Challenge and evidence

- BLS: [Streckensperre mitten im Tourismus-Hotspot, 25.11.2026](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2026/026-streckensperre-interlaken). During an eight-week planned closure, the company guided thousands of visitors to replacement-bus bays in several languages. Limits: it covers multilingual wayfinding only, not stale drafts, unplanned events or AI.
- blue News: [report on a changed event term in Swiss public transport, 04.06.2025](https://www.bluewin.ch/de/news/schweiz/bahnen-sprechen-ab-dem-4-juni-wieder-von-personenunfaellen-li.2724349). A neutral, generic event term confused passengers and was dropped, so a consistent message can still be unclear. Limits: it is about terminology.
- Microsoft Learn: [structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). The model follows a supplied JSON schema. Limits: a valid schema doesn't make a claim true, so step 6 checks every citation.

## Critique

- **A template may be enough.** The BS-KI standard sentences are already a fixed template in four languages. Regenerating every draft from current fields avoids stale bays and invented times by construction, but it loses any free text editors add. Whether tools such as EMS SKI already do this is an assumption to validate. The model is worth showing only where editors write free text or receive notes from others. Case B and the comparison must say this. The comparison scores regeneration alone apart from the shared AI review of its output, so regeneration isn't credited with what the model finds.
- **Rules carry the safety-relevant part.** The time-meaning, bay and step-free checks in code block G1 to G3 and catch all three case A findings. The model adds explanations, paraphrase detection, reading of free-text notes and drafting. Presenters must not credit the AI with what code does.
- **Cue lists are brittle.** Time-meaning cues in four languages will miss paraphrases. Disagreement between the rules and the model therefore leads to "cannot verify", not to a pass. The gate is shown to block only the tested fixtures, so presenters must not claim it stops every unsupported time or step-free claim.
- **Notes never change facts.** A dispatcher note can only cause a handover. Bays change only through a time-qualified package the dispatcher approved (step 1), so in case C the editor's phone call alone unblocks nothing.
- **Model errors.** FR and IT wording may drift from official sentences. The fixtures should include one correct paraphrase that must not be flagged.
- **UC-001 boundary.** UC-001 ends with the approved package. UC-002 owns notice drafting, channel checks and publication. The package contract, including approval by changed field and closed section versus service segment, is frozen with UC-001. One golden fixture tests both specs, so a change to the contract changes both specs and the fixture together.
- **Accessibility.** Here accessibility is only a fact that drafts must not contradict.

## Open questions

None for the demo. Assume one operator's editors add free text that can go stale. Label catalogue sentences as synthetic adaptations, not approved industry wording. Show announcement scripts only, with no audio or live integration, and claim no measured savings.

Replay the shared UC-001 packages. In case C only the dispatcher's approved bay update can unblock review. For unknown duration, `23:59` is a technical placeholder, never a passenger-facing time. The channel limits and reviewer-edit count above apply equally to both approaches.
