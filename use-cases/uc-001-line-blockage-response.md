# UC-001: Line-blockage response

**Status:** Scoped

**Perspectives:** Infrastructure, Transport

**Priority:** 9/10. Every railway in the audience knows the moment a line closes. A BLS article reports closures of up to six days on one mountain line and, for one rockfall-net alarm system, that most alarms come from small stones or short circuits. An earlier Microsoft Foundry prototype on line-blockage response showed the story end to end to a mixed audience. That today's alarm judgement, crew call-out and replanning are slow or error-prone is an assumption to validate, and dispatching systems may already propose much of the plan, so it isn't 10. Basis: earlier prototype and public evidence.

## At a glance

When a trackside detector on the fictional mountain line raises an alarm, the train controller of VTB Infrastruktur must judge what is on the line, the on-call coordinator must send crews with the right skills, and the passenger and freight dispatchers must replan trains, buses and drivers without breaking rest-time or qualification rules. In the demo, a vision model compares the detector's alert record with its single snapshot and reports typed observations the record lacks, how confident it is and what it can't see. After a person closes the segment, code finds the conflicting trains and generates options. A planning agent assembles them into before → after cards, and code checks every driver relief against demo rules. People decide on the closure, on every card, on the whole plan once every conflict is runnable and a final check passes, and on which crews to call, and the approved facts go to [UC-002](uc-002-disruption-passenger-information.md) as an event package.

| | |
| --- | --- |
| **Input** | One fictional alert record (JSON, about 15 fields) with one generated snapshot, a timetable and free-path excerpt for the mountain and base-tunnel lines, driver duties of VTB and NSC, a list of on-call crews with skills, and a replacement-bus availability list. |
| **AI step** | A vision model reports what the snapshot shows that the record doesn't, with confidence and a list of what it can't see, and may answer "cannot tell". A planning agent turns options from a rule-based solver into cards and explains them. It can't add trains, paths, drivers or other options the solver didn't return. |
| **Output** | Observations and unknowns linked to the record fields and image regions they cite, if any, a list of crews with reasons, before → after cards with rule results for every relief, open duties marked as open, and event packages for UC-002. |
| **Person decides** | The train controller decides on closure and confirms path changes and extra trains, and field staff confirm the cause on site. The on-call coordinator contacts crews. The resource, replacement-bus and freight dispatchers accept or reject each card, sign off bundles provisionally and approve the whole plan only when every conflict is runnable and the final check passes. The AI never closes or reopens a line, moves a train, assigns a driver or alerts a crew. |
| **What we build** | A web demo with an Infrastructure and a Transport view that walks one closure through five beats (normal, conflict, proposal, approval, after), with agent panels, a rule-only comparison and live, replay and offline modes. |

### Auf einen Blick (Deutsch)

Meldet ein Streckendetektor auf der fiktiven Bergstrecke einen Alarm, muss der Zugverkehrsleiter von VTB Infrastruktur beurteilen, was auf der Strecke liegt, die Pikett-Koordination Equipen mit den richtigen Fähigkeiten aufbieten und die Disposition von Personen- und Güterverkehr Züge, Busse und Lokpersonal neu planen, ohne Ruhezeit- oder Qualifikationsregeln zu verletzen. In der Demo vergleicht ein Bildmodell den Alarmdatensatz des Detektors mit seinem einzigen Standbild und meldet typisierte Beobachtungen, die im Datensatz fehlen, mit seiner Konfidenz und dem, was es nicht sehen kann. Nachdem ein Mensch die Strecke gesperrt hat, findet der Code die betroffenen Züge und erzeugt Varianten. Ein Planungsagent fasst sie zu Vorher-nachher-Karten zusammen, und der Code prüft jede Ablösung gegen Demo-Regeln. Menschen entscheiden über die Sperre, über jede Karte, über den Gesamtplan, sobald jeder Konflikt fahrbar gelöst ist und eine Schlussprüfung besteht, und über das Aufgebot, und die freigegebenen Fakten gehen als Ereignispakete an [UC-002](uc-002-disruption-passenger-information.md).

| | |
| --- | --- |
| **Eingabe** | Ein fiktiver Alarmdatensatz (JSON, rund 15 Felder) mit einem generierten Standbild, ein Auszug aus Fahrplan und freien Trassen für Berg- und Basisstrecke, Dienste des Lokpersonals von VTB und NSC, eine Liste der Pikett-Equipen mit Fähigkeiten und eine Liste verfügbarer Ersatzbusse. |
| **KI-Schritt** | Ein Bildmodell meldet, was das Standbild zeigt und der Datensatz nicht, mit Konfidenz und einer Liste dessen, was es nicht sehen kann, und darf «nicht beurteilbar» antworten. Ein Planungsagent macht aus den Varianten eines regelbasierten Lösers Karten und erklärt sie. Er kann keine Züge, Trassen, Lokführerinnen und Lokführer oder andere Varianten hinzufügen, die der Löser nicht geliefert hat. |
| **Ergebnis** | Beobachtungen und Unbekanntes mit Verweis auf die angegebenen Datenfelder und Bildausschnitte, falls vorhanden, eine Equipenliste mit Begründungen, Vorher-nachher-Karten mit Regelprüfung für jede Ablösung, offene Dienste als offen markiert und Ereignispakete für UC-002. |
| **Entscheidung durch Menschen** | Der Zugverkehrsleiter entscheidet über die Sperre und bestätigt Trassenänderungen und Extrazüge, das Personal vor Ort bestätigt die Ursache. Die Pikett-Koordination bietet die Equipen auf. Disposition Personal, Disposition Ersatzverkehr und Disposition Güterverkehr nehmen jede Karte an oder lehnen sie ab, geben Bündel vorläufig frei und genehmigen den Gesamtplan erst, wenn jeder Konflikt fahrbar gelöst ist und die Schlussprüfung besteht. Die KI sperrt keine Strecke, gibt keine frei, bewegt keinen Zug, teilt niemanden ein und bietet niemanden auf. |
| **Was wir bauen** | Eine Web-Demo mit Sicht Infrastruktur und Sicht Verkehr, die eine Streckensperre in fünf Takten zeigt (Normalbetrieb, Konflikt, Vorschlag, Freigabe, danach), mit Agentenpanels, einem Vergleich mit dem reinen Regellöser sowie Live-, Replay- und Offline-Modus. |

## Key terms

Hub-wide terms are also explained in the [domain primer](../docs/domain-primer.md). All companies, places, people, trains, paths and IDs here are fictional.

| Term | Meaning |
| --- | --- |
| Line closure (Streckensperre), disruption (Störung) | No train may use a segment; only the train controller decides it and lifts it. An unplanned event that stops or reduces operation. |
| Train controller (Zugverkehrsleiter, Zugverkehrsleitung) | The infrastructure manager's person who directs train movements and decides on closures. |
| Infrastructure manager, railway undertaking | The company that runs the tracks (VTB Infrastruktur), and one that runs trains on them (VTB Personenverkehr, NSC). |
| On-call duty (Pikett), on-call coordinator (Pikett-Koordination) | Staff ready to go out at short notice, and the person who decides which crews to call out. |
| On-call crew (Equipe), field staff, field report | A team at a base with given skills, its members on site, and their report. |
| Crew skills (Fahrleitung, Forst, Räumung, Fahrbahn und Sicherungsanlagen) | Overhead line, tree removal, track clearance, track and signalling. |
| Dispatching (Disposition) | Same-day replanning: resource dispatcher for drivers and trains (Disposition Personal), replacement-bus dispatcher (Disposition Ersatzverkehr), NSC freight dispatcher (Disposition Güterverkehr). |
| Train drivers (Lokpersonal) | The drivers of a railway undertaking. |
| Replacement buses (Ersatzverkehr, EV), bay (Kante), depot | Buses replacing trains on a closed segment; a lettered bus stop position, here bays A–D at Brunnwil station (Bahnhof); and the bus company's yard, where buses wait before their first trip. A bus may stage (wait) at a bay before its departure there. |
| Path (Trasse), path hold | The right to run a train on a line at a given time. A hold is a demo marker that reserves a free path for one proposal; it orders nothing. |
| Reroute (Umleitung), short-turn, extra train (Extrazug) | A train using another line, a train ending early and running back, a train outside the timetable. |
| Relief (Ablösung) | Another driver takes over a train at a given place and time. |
| Duty (Dienst), duty shift (Dienstschicht) | One driver's planned work for a day (ID like P-14), and its span from sign-on to sign-off. |
| Working time (Arbeitszeit), rest (Ruheschicht), break (Pause), standby (Reserve) | Duty shift minus breaks; time off between duties; a pause inside a duty; on duty without a fixed train. |
| Route knowledge (Streckenkenntnis), piloting (Pilotieren) | A driver's documented knowledge of a line, and being accompanied by someone who has it (not modelled). |
| Licence category B (Kategorie B), vehicle-type training | The licence class for all trains, and training on the VTB Lumo or the NSC locomotive. |
| Mountain line (Bergstrecke), base-tunnel line (Basisstrecke), valley line (Talstrecke) | Brunnwil – Felsbach – Hochmatt summit tunnel – Valdora; Brunnwil – Hochmatt base tunnel (Hochmatt-Basistunnel) – Valdora, faster, near capacity, with passenger trains Valdora → Brunnwil at :34 and :49 every hour; Seewil – Brunnwil – Talmatt. |
| Line kilometre (km), access point (Zufahrt), track (Gleis), clearance | Position from Brunnwil, a place where road vehicles reach the track, the rails, and the space trains need free. |
| Overhead line (Fahrleitung) | The wire above the track that supplies electric trains. |
| Trackside detector (Streckendetektor), alert record, snapshot (Standbild) | A fictional device beside the track, its structured alarm message, and the one still image it sends. |
| Observation, unknown, verdict | Demo terms: one typed statement about the snapshot; something the model reports it can't see, such as «clearance not visible»; and the summary: discrepancies, «no discrepancy visible in this snapshot» or «cannot tell». |
| RegioExpress (RE), VTB Lumo | A fast regional train type, and VTB's fictional four-car electric train. |
| Event package (Ereignispaket) | Demo term: approved facts for UC-002, with the cause marked suspected or confirmed. |
| Closed track section, service segment | Where the track is closed, and where passengers have no trains. |
| Situation number, SIRI-SX | ID of the UC-002 event message (VTB-2027-0117), and the European format for such messages (Service Interface for Real Time Information, Situation Exchange). |
| Five beats, bundle, plan check, final plan check, rule-only solver | Demo rhythm (normal, conflict, proposal, approval, after); cards that only work together; code revalidating the whole plan after each accepted bundle, and once more when every conflict is runnable; code ranking options without a language model. |
| Provisional sign-off (vorläufige Freigabe), runnable (fahrbar), plan approval (Freigabe des Gesamtplans) | Demo states: a dispatcher's sign-off of a checked bundle, which instructs nothing; a signed-off bundle whose path changes and extra trains the train controller confirmed, or that has none; the dispatchers' approval of the whole plan after the final plan check. |
| Live, Replay, Offline | Demo modes: fresh model calls; a recorded run without new calls; output written by people. |
| Valtrans Bahn AG (VTB), Nordsüd Cargo AG (NSC) | Fictional regional railway and freight railway (AG: Aktiengesellschaft, a company limited by shares). |
| Merci Valdora S.p.A., Terminal Valdora Sud, Busbetrieb Felsbach AG | Fictional Italian partner of NSC (S.p.A.: società per azioni, an Italian company limited by shares), the terminal where it takes trains over, and the bus company. |
| Hours of Work Act (Arbeitszeitgesetz, AZG), ordinance (AZGV) | Swiss law on working and rest time in public transport, and its ordinance. |
| Train Driver Ordinance (Triebfahrzeugführerverordnung, VTE) | Swiss ordinance on driver licences and route knowledge. |
| Swiss operating rules (Fahrdienstvorschriften, FDV) | Safety rules for all train movements in Switzerland. |
| Federal Office of Transport (BAV), path allocation body (TVS) | The regulator, and the body that allocates paths. |
| BLS, NEAT, ETH | A Swiss railway cited as a source only; the New Rail Link through the Alps (Neue Eisenbahn-Alpentransversale); the Swiss Federal Institute of Technology. |
| AI (artificial intelligence; DE KI, künstliche Intelligenz) | Here, a vision model that compares record and snapshot, and a planning agent built on a language model. |
| DE, FR, IT, EN | German, French, Italian and English, the demo languages; DE is the default. |
| JSON, JPEG | Text format for structured data, and an image format. |

Fixture IDs, all fictional and derived for the demo: TSD-FB-nn detectors; O… observations and unknowns of one alert; Z-… road access points; BT-P-hhmm and BT-G-hhmm free passenger and freight paths on the base-tunnel line, named after departure time; RE 34nn VTB trains and NSC 476nn freight trains; crews FO (forest and clearance), FL (overhead line), FS (track and signalling) at FB Felsbach, BR Brunnwil, VD Valdora; driver duties P-… (VTB train duty), R-… (VTB reserve duty, standby only), D-… (VTB duty mixing train work and standby), N-… (NSC duty); C1… cards (b for alternatives); B-… bundles; R1–R7 relief checks (not to be confused with R-… duties); CL closure, FR field report, PKG event package, OPT solver option.

## Actors and data

### Actors

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Trackside detector | VTB Infrastruktur (fictional device) | Raises an alert with one snapshot, keeps raw video. | Fixture only. |
| Train controller: Jonas Imhof | VTB Infrastruktur (Infrastructure) | Decides on closure, confirms path changes and extra trains, approves packages that state cause, closure or service. | Alarm and closure screens, confirmations, package approval. |
| On-call coordinator: Céline Rochat | VTB Infrastruktur (Infrastructure) | Chooses and contacts crews. | Crew screen. |
| Field staff of crews FO-FB-1 and FL-BR-1 | VTB Infrastruktur (Infrastructure) | Confirm the cause on site. | Field report FR-0113-01 is typed in. |
| Resource dispatcher: Sandro Gianella | VTB Personenverkehr (Transport) | Accepts or rejects train and driver cards, signs off VTB bundles provisionally, approves the plan for them. | Card board. |
| Replacement-bus dispatcher: Matteo Pedrazzini | VTB Personenverkehr (Transport) | Accepts the bus card, signs off the bus bundle, approves the plan for it, orders buses from Busbetrieb Felsbach AG, assigns bays, approves bus and bay facts. | Card board, package approval. |
| Freight dispatcher: Dario Pfister | NSC (Transport) | Accepts or rejects freight cards, signs off NSC bundles, approves the plan for them, informs Merci Valdora S.p.A. | Card board. |
| Drivers | VTB, NSC | Receive changed duties from their dispatcher, outside the demo. | Duty fixtures only. |
| Customer information editor: Selina Wyss | VTB Personenverkehr (Transport) | Turns packages into traveller notices in UC-002. | Not shown here. |

### Documents and data

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| Alert record and snapshot | JSON and JPEG, demo schema | Detector to train controller | Detector, km, time, classes, device confidence, conditions, snapshot reference. |
| Observations | JSON (structured output) | AI to train controller and coordinator | Verdict, typed observations with record field, image region and confidence, and unknowns (what it can't see) with record field and region where they apply. |
| Closure record, field report | JSON | Train controller, field staff to code | Segment, start, "until further notice", decided by; report text, time, crew. |
| Timetable, paths, duties | JSON fixtures | Shared data to code | Trains, free base-tunnel paths, duties with timed work, standby, breaks, travel, places, last and next duty, qualifications. |
| Cards, bundles, plan | JSON | Agent and code to dispatchers | Before, after, solver option ID, rule results, dependencies, status, sign-offs, confirmations, plan-check results, plan approval. |
| Crew list | JSON | Fixture and rules to coordinator | Crews, bases, skills, availability, travel times. |
| Event package | JSON, contract shared with UC-002 | Approvers to UC-002 | Cause with status and basis, closed track section, service segment, forecast or none, buses with bay and validity, sources. One golden fixture, shared with UC-002, tests both specs. |

```mermaid
erDiagram
    ALERT_RECORD ||--|| SNAPSHOT : "has one"
    ALERT_RECORD ||--o| OBSERVATIONS : "checked into"
    OBSERVATIONS ||--o{ REQUIRED_SKILL : "maps to"
    REQUIRED_SKILL }o--o{ ONCALL_CREW : "covered by"
    CLOSURE_RECORD ||--o{ CONFLICT : "causes"
    CONFLICT ||--o{ SOLVER_OPTION : "solved by"
    SOLVER_OPTION ||--o| CARD : "shown as"
    BUNDLE ||--|{ CARD : "groups dependent"
    CARD ||--o{ RULE_RESULT : "checked by R1 to R7"
    PLAN_CHECK }o--|{ BUNDLE : "revalidates"
    PLAN_APPROVAL ||--|{ BUNDLE : "covers only runnable"
    FIELD_REPORT }o--|| CLOSURE_RECORD : "confirms cause of"
    EVENT_PACKAGE }o--|| CLOSURE_RECORD : "states"
    EVENT_PACKAGE }o--o{ BUNDLE : "approved facts from"
```

## Workflow and value

### Infrastructure

- **Audience and setting:** Train controllers, on-call coordinators and natural-hazard specialists of an infrastructure manager with mountain lines. The demo starts at the alarm and ends when crews are on their way and the closure facts are approved.
- **Current workflow and problem:** For a rockfall net, BLS describes a wire that triggers an alarm, cuts traction power, and lets trains proceed with caution until the cause is clear; most such alarms there come from small stones or short circuits. Camera detectors are fictional here. That controllers lack context from the record alone and that coordinators match skills by phone list are assumptions to validate.
- **Expected benefit:** The controller sees what the snapshot adds and what stays unknown, and the coordinator sees which crew covers which skill. We would ask controllers whether the observations changed their first questions, and compare the crew list with one sorted by distance. We claim no faster decisions.

### Transport

- **Audience and setting:** Resource dispatchers and replacement-bus dispatchers of a passenger railway, and freight dispatchers. The demo starts when the closure is recorded.
- **Current workflow and problem:** The fictional base tunnel is inspired by the real Lötschberg base tunnel, which BLS calls used to its limit, with two operable tubes on only about a third of its length. Freight dispatchers coordinate locomotives and drivers in shifts (BLS Cargo article), and short-term path orders go directly to the infrastructure manager (TVS). That reliefs are checked by hand under time pressure is an assumption to validate; today's systems may do part of it.
- **Expected benefit:** A first plan where every relief passed explicit checks and every unsolved duty is visible. User tests would measure time to an approved plan, rejected cards and rule violations (target zero), against the rule-only solver and the manual approach. We claim no gains.

### Switching perspectives

The header shows "Infrastructure" or "Transport", switched with a toggle. Infrastructure shows alarm, crews, closure, confirmations and packages; Transport shows the cards, bundles and plan approval. Both views share one incident and one five-beat timeline, so switching keeps the incident, the beat and every approval.

## Process flow

### Today, without AI

```mermaid
flowchart TB
    subgraph DEV["Trackside detector (fictional)"]
        T1["1 Rule: alarm with record and snapshot"]
    end
    subgraph INF["VTB Infrastruktur"]
        T2["2 Person: train controller judges the alarm, decides on closure"]
        T3["3 Person: on-call coordinator calls crews"]
        T4["4 Person: field staff confirm on site"]
    end
    subgraph PV["VTB Personenverkehr"]
        T5["5 Person: resource dispatcher replans trains with the train controller"]
        T6["6 Person: resource dispatcher finds reliefs, checks rules by hand"]
        T7["7 Person: replacement-bus dispatcher orders buses, assigns a bay"]
    end
    subgraph NSC["Nordsüd Cargo AG"]
        T8["8 Person: freight dispatcher orders a new path, replans drivers"]
    end
    subgraph UC2["UC-002"]
        T9["9 Person: customer information editor writes notices"]
    end
    T1 --> T2 --> T3 --> T4
    T2 --> T5 --> T6
    T5 --> T7 --> T9
    T2 --> T8
    T2 --> T9
```

1. **Rule:** The detector raises an alarm with its record and snapshot. BLS documents net alarms that cut traction power; camera detectors are fictional.
2. **Person:** The train controller judges the alarm and decides on closure. **Friction:** the record alone leaves the controller guessing what is on the line (assumption to validate).
3. **Person:** The on-call coordinator calls crews. **Friction:** matching skills, availability and travel time by phone list is slow (assumption to validate).
4. **Person:** Field staff confirm the cause on site.
5. **Person:** The resource dispatcher replans trains with the train controller. Who decides what is an assumption to validate.
6. **Person:** The resource dispatcher finds reliefs and checks the rules. **Friction:** checking rest, break and qualification rules by hand under time pressure can miss a violation (assumption to validate; today's systems may do part of it).
7. **Person:** The replacement-bus dispatcher orders buses and assigns a bay. Who assigns bays is an assumption to validate.
8. **Person:** The freight dispatcher orders a new path and replans drivers. Short-term path orders go directly to the infrastructure manager (TVS).
9. **Person:** The customer information editor writes notices (UC-002). **Friction:** how facts reach the editor, and how reliably, is an assumption to validate.

### With the demo

```mermaid
flowchart TB
    subgraph DEV["Trackside detector (fictional)"]
        W1["1 Rule: release only record and approved still"]
    end
    subgraph INF["VTB Infrastruktur"]
        W2["2 AI: compare record and snapshot"]
        W3["3 Rule: validate observations or fall back to record"]
        W4["4 Rule: skills, available crews, travel times"]
        W5["5 Person: coordinator contacts crews, field report typed in"]
        W6["6 Person: train controller records closure"]
        W15["15 Person: train controller confirms path changes and extra trains"]
        W17["17 Rule and Person: build and approve event package"]
    end
    subgraph PLAN["Planning workflow"]
        W7["7 Rule: find conflicting trains"]
        W8["8 Rule: solver lists options, holds paths"]
        W9["9 AI: agent assembles cards in bundles"]
        W10["10 Rule: check reliefs R1 to R7"]
        W11["11 AI: rank and explain valid reliefs"]
        W12["12 Rule: validate cards and dependencies"]
        W14["14 Rule: plan check after each accepted bundle"]
        W16["16 Rule: final plan check once every conflict is runnable"]
    end
    subgraph TR["VTB Personenverkehr and NSC"]
        W13["13 Person: dispatchers accept, reject or ask for alternative"]
        W14p["14 Person: dispatcher signs off the bundle provisionally"]
        W16p["16 Person: dispatchers approve the whole plan"]
    end
    subgraph UC2["UC-002"]
        U2["Editor drafts notices"]
    end
    W1 --> W2 --> W3 --> W4 --> W5
    W3 --> W6 --> W7 --> W8 --> W9 --> W10 --> W11 --> W12 --> W13
    W13 -->|"alternative"| W8
    W13 --> W14 --> W14p --> W15 --> W16 --> W16p --> W17 --> U2
    W14p -->|"no path change or extra train"| W16
    W6 --> W17
    class W2,W9,W11 ai
    class W1,W3,W4,W7,W8,W10,W12,W14,W16 rule
    class W5,W6,W13,W14p,W15,W16p,W17 person
    classDef ai fill:#ffe9a8,stroke:#b8860b,stroke-width:2px
    classDef rule fill:#e3eefc,stroke:#3a6fb0
    classDef person fill:#e6f4e6,stroke:#2f7d32
```

Only steps 2, 9 and 11 use a model. Conflicts, options, rule checks, crew matching, plan checks and packages are code, and every decision stays with a person. Numbers match the processing steps.

## Inputs, processing, and outputs

### Input

All files are synthetic. They are in [`data/synthetic/uc-001/`](../data/synthetic/uc-001/README.md), except the golden event packages, which are shared with UC-002 in [`data/synthetic/shared/`](../data/synthetic/shared/README.md). The generated snapshots, the image set and the vision step's Replay recordings are in place; the planning agent's Replay and Offline output follow during the build. Schemas are derived for the demo.

Alert record (excerpt):

```json
{
  "alertId": "TSD-FB-07-20270113-1357",
  "detector": "TSD-FB-07",
  "location": { "line": "Bergstrecke Brunnwil – Valdora", "km": 11.4, "track": "single", "accessPoint": "Z-11" },
  "raisedAt": "13.01.2027 13:57:12",
  "eventClass": "obstruction",
  "objectClass": "vegetation",
  "deviceConfidence": 0.71,
  "gaugeIntrusion": "unknown",
  "overheadLineContact": "notEvaluated",
  "conditions": { "light": "day", "precipitation": "wet snow", "wind": "strong" },
  "snapshot": { "file": "tsd-fb-07-1357.jpg", "takenAt": "13.01.2027 13:57:10" },
  "videoRetainedOnDevice": true
}
```

Snapshot: a generated image, labelled as AI-made, with no people. A spruce's crown rests on the overhead line about 30 m ahead, the trunk ends beside the rails, and branches hide the far side.

How replanning works: a closure blocks every train planned through Brunnwil–Felsbach. The solver can reroute a train onto a free path on the base-tunnel line, short-turn it at Felsbach and send it back as an extra train, cancel it, or run buses. A reroute needs a driver with base-tunnel route knowledge; if the planned driver fails a check, another driver takes over (a relief). Conflict detection covers trains whose run through the segment starts 14:05–15:00. Recovery movements of trains and drivers may run until 24:00, and later trains are out of scope. R1–R7 still check every affected duty through its sign-off, even when that comes after midnight.

Timetable and free paths on 13.01.2027:

| Train | Planned | Unit, driver, duty |
| --- | --- | --- |
| RE 3412 northbound | Valdora 13:56 → Felsbach 14:30 → Brunnwil 14:48 | Lumo 07, Chiara Moretti, P-07 |
| RE 3415 southbound | Brunnwil 14:20 → Felsbach 14:38 → Valdora 15:14 | Lumo 11, Pascal Wenger, P-14 |
| NSC 47612 southbound freight | Brunnwil 14:40 → Valdora 15:55 (mountain line) | NSC locomotive, Fabio Locatelli, N-08 |

Free paths: BT-P-1432 (Brunnwil 14:32 → Valdora 15:04), BT-G-1638 (16:38 → 17:20), BT-G-1752 (17:52 → 18:34). Passenger trains Valdora → Brunnwil via the base tunnel leave at :34 and :49 and take 32 min. Buses: Busbetrieb Felsbach AG has 2 buses at its Felsbach depot from 14:35. A bus needs 3 min from the depot to the stop at Felsbach station and boards there before it departs; Felsbach – Brunnwil takes 24 min, with at least 6 min to turn. Bay validity refers to departure times.

Duties (all at Brunnwil unless noted; standby and passenger travel count as working time):

| Driver, duty | Timed parts on 13.01. | Last sign-off, next sign-on | Qualifications |
| --- | --- | --- | --- |
| Chiara Moretti, P-07 | 06:20–15:00: work 06:20–10:30, break 10:30–11:00 at Valdora, work 11:00–15:00 incl. RE 3412 | 12.01. 17:50, 14.01. 06:40 | B, Lumo, mountain line, base tunnel |
| Pascal Wenger, P-14 | 13:50–22:10, work incl. RE 3415, break 17:40–18:10 | 12.01. 23:00, 14.01. 13:50 | B, Lumo, mountain line, no base tunnel |
| Corina Item, R-03 | 12:00–20:30: standby, break 16:30–17:00 | 12.01. 23:40, 14.01. 09:00 | B, Lumo, mountain line, base tunnel |
| Lino Bärtschi, D-29 | 07:40–16:10: work 07:40–11:40, break 11:40–12:10, work 12:10–13:30, standby 13:30–16:10 | 12.01. 18:55, 14.01. 05:50 | B, Lumo, base tunnel |
| Daniel Frei | Off, at home in Seewil, 35 min away | 13.01. 06:20, 14.01. 13:00 | B, Lumo, base tunnel |
| Yannick Rey | 12:00–20:00: standby, break 16:00–16:30 | 12.01. 21:30, 14.01. 12:00 | B, base tunnel, no Lumo |
| Fabio Locatelli, N-08 | 07:05–17:00: work to 11:50, break 11:50–12:20, work 12:20–17:00 incl. NSC 47612 | 12.01. 18:30, 14.01. 07:05 | B, NSC locomotive, mountain line, base tunnel |
| Livia Rossi, N-12 | 17:30–02:30: standby 17:30–19:30, work 19:30–22:00 incl. NSC 47650 at 19:40, break 22:00–22:30 at Valdora, work 22:30–02:30 | 13.01. 05:25, 14.01. 17:30 | B, NSC locomotive, base tunnel |
| Thomas Kälin, N-10 | 10:00–19:00, break 14:00–14:30 | 12.01. 20:00, 14.01. 10:00 | B, NSC locomotive, mountain line, no base tunnel |

### Processing

1. **Rule:** The simulated device boundary releases only the alert record and the approved synthetic still; raw video stays in the device fixture. Validate detector, km and snapshot. Only these detector data reach vision requests and their traces.
2. **AI:** The vision model gets record, still and output schema. It returns typed observations from a fixed list (`objectOnOverheadLine`, `objectInClearance`, `objectBesideTrack`, `damageVisible`), each with record field, image region and confidence (`high`, `medium`, `low`). It lists unknowns from a fixed list (`clearanceNotVisible`, `wireBehindObject`, `overheadLineEnergised`, `overheadLineNotVisible`, `trackNotVisible`, `trackBeyond60m`), each with an ID and, where they apply, record field and image region. It adds a verdict (`discrepancies`, `noDiscrepancyVisible`, `cannotTell`). It writes no screen text.
3. **Rule:** Check that each observation and unknown cites an existing field and a region inside the image, where given. The screen renders observations and unknowns from templates in the selected language. If the output is invalid or `cannotTell`, code falls back to the record: it shows the record fields and maps `eventClass` and `objectClass` to skills.
4. **Rule:** Map observations and unknowns, or the record, to skills with a table derived for the demo (overhead-line contact → overhead line; tree → tree removal; object in the clearance, clearance not visible, clearance unknown in the record or unknown obstruction → track clearance). Exclude unavailable crews, rank by skills covered, then travel time from the fixed table, with template reasons.
5. **Person:** The coordinator phones crews outside the demo and marks them "contacted". The field report is typed in next to the observations.
6. **Person:** The train controller records the closure. The demo never suggests closure or reopening.
7. **Rule:** Find trains in the conflict window whose path uses the closed segment.
8. **Rule:** The solver lists options per conflict, costs them with fixed weights for delay, lost stops and vehicles, never uses a path twice, and holds proposed paths.
9. **AI:** The agent calls the solver tools, picks one option per conflict and writes a before → after card explaining the trade-off. It uses only returned option IDs, and picking a lower-ranked option needs a stated reason.
10. **Rule:** Check R1–R7 for every changed duty and relief candidate, through the duty's sign-off even after midnight. A relief appears only if all seven pass. Missing data, such as a duty without break data, gives «not verified», never a pass; a duty with complete data but no qualifying break fails R4. Otherwise the duty stays "open: no valid relief" with each candidate's failed checks.
11. **AI:** The agent ranks valid reliefs and explains the order. After a rejection, it turns the person's reason into a request for the next option, which goes back through steps 8–10.
12. **Rule:** Validate cards and group dependent ones into bundles, such as a reroute and its driver. Invalid cards are dropped with a visible note.
13. **Person:** The responsible dispatcher accepts or rejects each card, with an optional reason, or asks for a rule-checked alternative.
14. **Rule, then Person:** When all cards of a bundle are accepted, code runs the plan check on the whole plan (times, unique paths and drivers, R1–R7). If it passes, the dispatcher signs the bundle off provisionally. A provisional sign-off instructs nothing.
15. **Person:** The train controller confirms each path change and extra train of a signed-off bundle. A bundle becomes "runnable" when all of them are confirmed; a bundle with none, such as the bus bundle, is runnable at sign-off.
16. **Rule, then Person:** When every conflict has a runnable disposition and every bundle is runnable, code runs the final plan check on the whole plan. Only if it passes can the dispatchers approve the plan, each for their own bundles. The plan is approved when all have.
17. **Rule and Person:** Code builds event packages from closure, observations and field report, and takes replacement buses only from bundles of the approved plan. The people who own the changed fields approve them (see Output).

Bundle states: proposed (paths held) → accepted → checked → signed off (provisional) → runnable. The plan is open until it is approved. Rejecting or replacing a card returns the other cards of its bundle to proposed and withdraws the bundle's sign-off and the train controller's confirmations of it. If the plan was approved, that approval is withdrawn too, and the final plan check and approval must happen again; other bundles keep their sign-offs and confirmations unless the plan check fails for them. A failed plan check withdraws the sign-offs and confirmations of the bundles it affects. "Runnable" and "approved" are demo statuses. Instructions, movement orders and crew assignments happen outside the demo, and the story assumes they follow plan approval. Model output has no side effect.

R1–R7 are demo checks inspired by the cited rules, not a compliance determination. They ignore averaging, exceptions and company agreements, and R4 doesn't reproduce the AZGV, under which a meal break is normally at least 1 h.

| Check | Calculation in code | Inspired by |
| --- | --- | --- |
| R1 Rest | ≥ 12 h from last sign-off to sign-on, and from sign-off to next sign-on. If travel precedes sign-on, measured to the start of travel. | AZG Art. 8 |
| R2 Duty shift | Sign-on to sign-off ≤ 12 h. | AZG Art. 6 |
| R3 Working time | Duty shift minus breaks ≤ 10 h; standby and passenger travel count. | AZG Art. 4, AZGV Art. 5 |
| R4 Break | A break ≥ 30 min at position (break start − sign-on) ÷ working time between 40 % and 60 %. | AZG Art. 7 |
| R5 Qualification | Category B, vehicle-type training, route knowledge of every section driven. | VTE Art. 4 and 6 |
| R6 Availability | On duty or standby when the required travel starts; off-duty call-ins are out of scope. | Duty fixture |
| R7 Position | Reaches the relief point by the takeover time. | Duty and travel fixtures |

The rule-only view runs on the same fixtures, options, checks and gates, takes the solver's top valid option and explains it with a template. Cards show the solver rank next to the agent's choice, and the comparison counts reorders and their acceptance.

Candidate Azure building blocks, to confirm against current documentation:

- Microsoft Foundry, gpt-5.1 Standard in Switzerland North (decision 0005): image input and structured outputs for step 2, tool calling for steps 9 and 11.
- Microsoft Agent Framework workflows for human review pauses. Live agent panels show synthetic inputs, outputs and tool calls in memory for the session only. Replay uses a separate prerecorded synthetic fixture, never a saved presenter session.
- The fixed synthetic travel-time table replaces live routing. No Azure Maps requests or [HUB-015](../docs/hub-requirements.md#hub-015-switzerland-first) exception are needed.
- Solver and checks in plain code. No classical machine learning: detection runs on the fictional device.

Modes: Live makes fresh model calls on synthetic inputs. Replay plays a recorded Live run with its trace and run ID, without inference. Offline shows output written by people, labelled «pre-authored». Rules run in every mode.

### Output

Observations and unknowns (excerpt; the screen renders each type from a template in the selected language):

```json
{
  "alertId": "TSD-FB-07-20270113-1357",
  "verdict": "discrepancies",
  "observations": [
    { "id": "O1", "type": "objectOnOverheadLine", "object": "tree", "recordField": "overheadLineContact", "recordValue": "notEvaluated", "region": [612, 140, 980, 360], "confidence": "high" }
  ],
  "cannotSee": [
    { "id": "O2", "item": "clearanceNotVisible", "recordField": "gaugeIntrusion", "recordValue": "unknown", "region": [540, 380, 900, 620] },
    { "id": "O3", "item": "wireBehindObject", "region": [612, 140, 980, 360] },
    { "id": "O4", "item": "overheadLineEnergised" },
    { "id": "O5", "item": "trackBeyond60m" }
  ]
}
```

O2 is an unknown, not an observation: branches hide whether the tree reaches into the clearance. Code maps it to track clearance.

Card board (Transport view, language EN, after one alternative):

```text
Transport · Resource dispatch · 13.01.2027 14:13 · Beat 4 of 5: Approval · Mode: Live
Synthetic data · AI proposals need review · Closure Brunnwil–Felsbach since 14:05 (J. Imhof)
Plan: open, not approved · B-3412 runnable · B-3415, B-BUS, B-47612 not signed off
-----------------------------------------------------------------------------------------
Bundle B-3415 (RE 3415): C1 reroute BT-P-1432 [back to proposed] + C5b driver [proposed]
C5b  Relief for RE 3415, replaces C5, rejected 14:12 with the reason
     «Corina bleibt Reserve für die Talstrecke» (original input, not translated)
  Before  Pascal Wenger, P-14: R5 fails, no route knowledge of the base-tunnel line
          Lino Bärtschi, D-29: standby 13:30–16:10 at Brunnwil
  After   Lino Bärtschi: standby 13:30–14:22 · work 14:22–15:04: takes over at Brunnwil,
          drives 14:32 → Valdora 15:04 · standby at Valdora 15:04–15:34 · passenger
          15:34 → Brunnwil 16:06 · standby 16:06–16:10 · sign-off 16:10 as planned
  Checks  R1 12 h 45 / 13 h 40 ✓  R2 8 h 30 ✓  R3 8 h 00 ✓  R4 50 % ✓
          R5 B, Lumo, base tunnel ✓  R6 standby ✓  R7 at Brunnwil ✓
  Rank    solver 1 of 1 valid · agent 1
  Not proposed  Daniel Frei: R6 off duty · R1 7 h 52 to travel start 14:12 · R7 even
                leaving at 14:12 he reaches Brunnwil at 14:47, after the 14:22 takeover
                · Yannick Rey: R5 no Lumo training
  Source  OPT-3415-R2 · duty D-29 · trace ↗              [Accept] [Reject] [Alternative]
Bundle B-47612: C4 path BT-G-1638 [proposed] + C6 driver: OPEN, no valid relief
  Fabio Locatelli: R3 10 h 45 · Livia Rossi: R1 10 h 55 · Thomas Kälin: R5 no base tunnel
```

Crew list (Infrastructure view), access point Z-11:

| Crew | Base | Skills | Available | Travel | Result |
| --- | --- | --- | --- | --- | --- |
| FO-FB-1 | Felsbach | Tree removal, track clearance | Yes | 11 min | Suggested: covers O1 tree (tree removal) and unknown O2 clearance not visible (track clearance) |
| FL-BR-1 | Brunnwil | Overhead line | Yes | 19 min | Suggested: only available crew for overhead line |
| FO-FB-2 | Felsbach | Tree removal, track clearance | No: rest after a night job | – | Excluded |
| FL-BR-2 | Brunnwil | Overhead line | No: at Seewil until 17:00 | – | Excluded |
| FS-VD-1 | Valdora | Track and signalling | Yes | 47 min | Not needed by any observation |

Event package contract (frozen with UC-002): `packageId`, `approvedAt`, `approvedBy`, `cause`, `causeStatus` (`suspected` or `confirmed`), `causeBasis`, `closedTrackSection`, `serviceSegment`, `reopeningForecast`, `replacement` (stop, bay, from, until, with times referring to departures), `sources`. Approval follows the changed fields: the train controller approves any package that sets or changes cause, cause status or basis, closure, service segment or forecast. The replacement-bus dispatcher approves bus and bay facts, and alone approves a package that changes only those. One golden fixture with PKG-0117-1 to PKG-0117-3, planned for `data/synthetic/shared/`, tests both UC-001 and UC-002. Golden payloads:

```json
{
  "packageId": "PKG-0117-1",
  "approvedAt": "13.01.2027 14:10",
  "approvedBy": ["train controller, VTB Infrastruktur"],
  "cause": "tree on the overhead line",
  "causeStatus": "suspected",
  "causeBasis": ["alert TSD-FB-07-20270113-1357", "observation O1, snapshot tsd-fb-07-1357.jpg", "closure CL-0113-01"],
  "closedTrackSection": "mountain line, open line between Brunnwil and Felsbach stations",
  "serviceSegment": { "noTrainsBetween": ["Brunnwil", "Felsbach"], "through": "Brunnwil – Valdora via the Hochmatt base tunnel" },
  "reopeningForecast": null,
  "replacement": [],
  "sources": ["closure CL-0113-01", "timetable base-tunnel line"]
}
```

```json
{
  "packageId": "PKG-0117-2",
  "approvedAt": "13.01.2027 14:50",
  "approvedBy": ["train controller, VTB Infrastruktur", "replacement-bus dispatcher, VTB Personenverkehr"],
  "cause": "fallen tree on the overhead line",
  "causeStatus": "confirmed",
  "causeBasis": ["field report FR-0113-01"],
  "closedTrackSection": "mountain line, open line between Brunnwil and Felsbach stations",
  "serviceSegment": { "noTrainsBetween": ["Brunnwil", "Felsbach"], "through": "Brunnwil – Valdora via the Hochmatt base tunnel" },
  "reopeningForecast": null,
  "replacement": [{ "stop": "Brunnwil, Bahnhof", "bay": "B", "from": "15:00", "until": null }],
  "sources": ["closure CL-0113-01", "field report FR-0113-01", "timetable base-tunnel line", "bundle B-BUS", "bay assignment 14:48"]
}
```

The `through` service in PKG-0117-1 rests on the regular base-tunnel trains, not on a pending card, and later packages keep that timetable in `sources`. PKG-0117-3 is a shared later fixture that UC-002 uses after this walkthrough ends. Matteo Pedrazzini assigns bay D at 16:33 and approves PKG-0117-3 alone at 16:35, because it changes only bus facts: bay B for departures from 15:00 until 16:40 and bay D from 16:40. Bus 2, arriving at Brunnwil at 16:34, can stage at bay D for its 16:40 departure. Its `sources` keep the closure, the field report, the base-tunnel timetable, B-BUS and the 14:48 bay-B assignment, and add the 16:33 bay-D assignment.

## Worked example

**Case A: fallen tree on the overhead line, 13.01.2027.**

1. **13:57–14:02, Rule, AI and Person:** TSD-FB-07 reports "vegetation" with clearance "unknown". The verdict is `discrepancies`: O1 tree on the overhead line (high). Branches hide the clearance, so the model lists unknown O2 «clearance not visible», which code maps to track clearance. Céline Rochat sees FO-FB-1 and FL-BR-1 suggested (a distance sort would put the unavailable FO-FB-2 second) and phones both.
2. **14:05, Person:** Jonas Imhof records closure CL-0113-01 of Brunnwil–Felsbach, "until further notice".
3. **14:07, Rule and AI:** Four bundles appear in the Transport view; BT-P-1432 and BT-G-1638 are held.
   - B-3412: C2 short-turns RE 3412 at Felsbach 14:30 and runs it back as extra train RE 3490, Felsbach 14:44 → Valdora 15:18. Chiara Moretti returns as a passenger 15:34 → Brunnwil 16:06 and signs off at 16:15: R1 12 h 30 / 14 h 25, R2 9 h 55, R3 9 h 25, R4 44 %.
   - B-3415: C1 reroutes RE 3415 via BT-P-1432, Brunnwil 14:32 (+12 min) → Valdora 15:04, without the Felsbach stop. C5: Corina Item is on standby 12:00–14:22, works 14:22–15:04 (takes over at Brunnwil, drives 14:32 → Valdora 15:04), is on standby at Valdora 15:04–15:34, returns as a passenger 15:34 → Brunnwil 16:06 and is on standby again until her break 16:30–17:00, then until sign-off at 20:30 as planned: R1 12 h 20 / 12 h 30, R2 8 h 30, R3 8 h 00, R4 56 %. Pascal Wenger stays on standby with unchanged times.
   - B-BUS: C3 runs two buses every 30 min. Bus 1: depot 14:35 → Felsbach station 14:38, boards RE 3412's passengers, Felsbach 14:40 → Brunnwil 15:04, 15:10 → Felsbach 15:34, 15:40 → Brunnwil 16:04, 16:10 → … Bus 2: depot 15:05 → Felsbach station 15:08, boards, Felsbach 15:10 → Brunnwil 15:34, 15:40 → Felsbach 16:04, 16:10 → Brunnwil 16:34, 16:40 → …
   - B-47612: C4 moves NSC 47612 to BT-G-1638, Brunnwil 16:38 (+118 min) → Valdora 17:20 (+85 min); its driver card C6 is open (case B).
4. **14:08–14:09, Person and Rule:** Sandro Gianella accepts C2, the plan check passes and he signs B-3412 off provisionally. Jonas confirms extra train RE 3490, so B-3412 is runnable. Sandro accepts C1, which waits for C5.
5. **14:10, Person:** Jonas approves PKG-0117-1 with a suspected cause.
6. **14:12–14:14, Person, AI and Rule:** Sandro rejects C5 («Corina bleibt Reserve für die Talstrecke»), so C1 drops back to proposed. The agent asks the solver for the next option: C5b with Lino Bärtschi (see Output). At 14:13 Sandro accepts C5b and C1, the plan check passes and he signs B-3415 off; at 14:14 Jonas confirms BT-P-1432.
7. **14:15, Person and Rule:** Matteo Pedrazzini accepts C3 and signs B-BUS off after the plan check. It has no path change or extra train, so it is runnable without a confirmation.
8. **14:15–14:18:** Case B.
9. **14:19, Rule and Person:** Every conflict has a runnable disposition. The final plan check passes, and Sandro, Matteo and Dario Pfister approve the plan. Outside the demo, the drivers get their changed duties, Matteo orders the buses by phone and Dario informs Merci Valdora S.p.A.
10. **14:41, Person:** Field report FR-0113-01: «Fichte liegt auf der Fahrleitung, Gleis frei.» O1 shows confirmed, and unknown O2 resolved by field staff.
11. **14:48–14:50, Person:** Matteo assigns bay B from 15:00, before the first bus arrives at 15:04. Jonas (confirmed cause) and Matteo (buses) approve PKG-0117-2. Beat 5 shows the approved plan, no open duty and both packages; UC-002 takes over.

The AI didn't decide on the closure, pick crews or forecast a reopening; `reopeningForecast` stays `null`.

**Case B: no valid relief.** On BT-G-1638, Fabio Locatelli would sign off at 18:20 after returning 17:34 → 18:06: R2 11 h 15 passes, R3 10 h 45 fails. Livia Rossi would sign on at 16:20 after 10 h 55 of rest (R1), and Thomas Kälin lacks base-tunnel route knowledge (R5). C6 stays "open: no valid relief" in red. At 14:15 Dario Pfister asks for an alternative, and the solver offers BT-G-1752: Brunnwil 17:52 (+192 min) → Valdora 18:34 (+159 min). C6b: Livia is on standby 17:30–17:42, works 17:42–18:34 (takes over at Brunnwil, drives 17:52 → Valdora 18:34), is on standby at Valdora 18:34–18:49, returns as a passenger 18:49 → Brunnwil 19:21 and is on standby until 19:30. She still drives NSC 47650 at 19:40, so nothing is displaced. Her duty ends at 02:30 on 14.01., and the checks run through that sign-off: R1 12 h 05 / 15 h 00, R2 9 h 00, R3 8 h 30, R4 53 %. Fabio parks the train in the Brunnwil freight sidings within his unchanged duty. At 14:17 Dario accepts C4b and C6b and signs B-47612 off after the plan check; at 14:18 Jonas confirms BT-G-1752, releasing the hold on BT-G-1638. The rule-only view reaches the same paths; the agent explains why waiting for Livia works.

**Case C: the model can't judge.** On 18.01.2027 at 02:14, TSD-FB-03 at km 4.2 reports "unknown object", device confidence 0.38, at night in heavy snow, which covers a third of the dark snapshot. The model returns `cannotTell` and can't see the track or the overhead line. Code falls back to the record and maps "unknown obstruction" to track clearance. FO-FB-1 and FO-FB-2, the only crews with that skill, are resting after a night job, so the screen says "No available crew covers: track clearance". With no closure there are no cards; what to do is up to Jonas and Céline.

**Case D: no discrepancy visible.** On 20.01.2027, TSD-FB-05 reports a branch beside the track with no overhead-line contact, and the snapshot agrees. The screen says «no discrepancy visible in this snapshot», which says nothing about safety.

## Demo scope

- **Scenario (presenter cues):** (1) Normal: Infrastructure view. (2) Conflict: case A alarm, observations, crews, closure. (3) Proposal: switch to Transport; bundles, open C6, agent panel. (4) Approval: reject C5, accept C5b, ask for an alternative for B-47612 and sign bundles off; switch to Infrastructure for confirmations and PKG-0117-1; back in Transport, final plan check and plan approval. (5) After: approved plan, field report, PKG-0117-2, rule-only comparison. Then case C.
- **AI contribution:** The vision model reports what the record misses and its limits. The agent assembles and explains solver options and ranks valid reliefs. It must not decide or recommend closure or reopening, move trains, assign drivers, alert crews, estimate a reopening, create options outside the solver, write observation text, or fill unknown facts.
- **Human oversight and limitations:** The train controller reviews observations, decides on closure, confirms path changes and extra trains, and approves packages; the on-call coordinator chooses and contacts crews (Infrastructure). The resource, replacement-bus and freight dispatchers review every card, sign off every bundle provisionally and approve the plan (Transport). Out of scope: real detectors or images, FDV safety procedures, vehicle rotations, off-duty call-ins, bus drivers' and crews' working time, conflicts after 15:00, recovery movements after 24:00, real dispatch systems and traveller texts (UC-002).
- **Demo acceptance criteria:**
  - Clicking an observation or unknown opens the evidence it cites: O1 and O2 open their record field and highlight their region, O3 highlights its region and is labelled «no record field», and O4 and O5 are labelled «no record field or image region». Card values open the duty and solver option, package fields their closure, field report or bundle. Missing information shows as "unknown", `null` or «not verified».
  - Every screen shows the active perspective, the mode, that the data is synthetic and that AI output needs review.
  - Each AI result names its reviewer and review action for the active perspective. Infrastructure: observations name train controller Jonas Imhof, who decides on closure, and the crew suggestions name on-call coordinator Céline Rochat, who marks crews «contacted». Transport: each card names its dispatcher (Sandro Gianella, Matteo Pedrazzini or Dario Pfister) with Accept, Reject and Alternative. Switching perspective changes reviewer and action together.
  - Changing the language (DE, FR, IT, EN; DE default) updates templates and model output and keeps every approval; text typed by a person stays as entered, marked untranslated.
  - Switching between Infrastructure and Transport keeps the incident, the beat and every approval.
  - Every R1–R7 value shown equals the value computed from the duty fixtures, through sign-off for duties that end after midnight. A duty with missing break data gives «not verified» and no relief; a duty with complete data and no qualifying break fails R4.
  - No bundle is runnable before all its cards are accepted, the plan check passes, the dispatcher signs it off provisionally and the train controller confirms its path changes and extra trains; a bundle with neither, such as B-BUS, needs no confirmation. The plan can be approved only when every conflict has a runnable disposition and the final plan check passes. Rejecting C5 returns C1 to proposed. Alternatives come only from the solver.
  - Replacing a card after plan approval (test: replace C5b) returns B-3415 to proposed and withdraws its sign-off, the train controller's confirmation of BT-P-1432 and the plan approval, while the other bundles keep their sign-offs and confirmations.
  - The bus card shows only departures each bus can reach, with its rotation, including the move from the depot to the Felsbach stop and boarding before the first departure.
  - Case C shows `cannotTell`, the record fallback and "No available crew covers: track clearance", with no cards. Case D shows «no discrepancy visible in this snapshot».
  - Detector data in vision requests and their traces are only the approved still and the alert record. A test puts raw video in the device fixture and shows that none of it crosses the device boundary into a request, trace or log. Every image fixture was checked for people.
  - PKG-0117-1 and PKG-0117-2 equal their payloads in the golden fixture shared with UC-002, and each package lists exactly the approvers its changed fields require.
  - In Replay and Offline, a stubbed model endpoint receives no call; Live shows a new run ID, Replay the recorded one, Offline «pre-authored». Ending a Live session clears its trace. All three modes use the same travel-time table without a routing request.
  - The rule-only view uses the same fixtures and gates and shows solver rank, agent choice and the reorder count.
  - Nothing changes without a person's action, and no screen alerts a crew or sends anything outside the demo.

## Synthetic data to prepare

These fixtures are in [`data/synthetic/uc-001/`](../data/synthetic/uc-001/README.md) and, where UC-002 uses them too, [`data/synthetic/shared/`](../data/synthetic/shared/README.md). The planning agent's Replay and Offline output follow during the build.

| Case | Purpose | Key content |
| --- | --- | --- |
| A: Fallen tree | Normal path through all five beats. | Alert record, snapshot with unknown O2, Replay run and Offline output, the timetable, paths, duties, bus depot and rotations, and crews above, field report FR-0113-01, closure CL-0113-01. |
| B: No valid relief | Open duty and rule-checked alternative. | NSC duties that fail R1, R3 and R5 on BT-G-1638 and pass on BT-G-1752. |
| C: Cannot tell | Fallback and no crew. | Night snow record, occluded snapshot, both Felsbach crews unavailable. |
| D: No discrepancy | Empty result. | Branch beside the track, matching snapshot. |
| Golden event packages | One shared fixture that tests both UC-001 and UC-002. | PKG-0117-1 (suspected, basis includes O1 and its snapshot), PKG-0117-2 (confirmed by FR-0113-01, bay B) and the later PKG-0117-3, approved by the replacement-bus dispatcher alone at 16:35: bay B for departures 15:00–16:40, bay D from 16:40, with B-BUS, the 14:48 and 16:33 bay assignments and the base-tunnel timetable in `sources`. |
| Image set | Compare with the device alone. | About 20 generated snapshots in day, night, snow, rain and partial occlusion, with expected verdicts, each checked for people. |
| Check tests | Prove R1–R7 at the limits. | Exactly 12 h rest and 10 h working time, breaks at 40 % and 60 %, a duty with missing break data («not verified»), a complete duty without a qualifying break (R4 fails), and a duty ending after midnight. |
| Approval tests | Prove the sign-off and approval gates. | The approved plan of case A, then a replaced C5b: B-3415 back to proposed, confirmation of BT-P-1432 and plan approval withdrawn. A bus bundle that is runnable without confirmation. |
| Video boundary test | Prove that raw video stays on the device. | A device fixture with a raw video file and the expected vision requests, traces and logs without it. |

## Implementation links

- Workshop: [Workshop 1, idea 10](../workshops/2026-12-22-swiss-rail-discovery/research.md#10-trackside-alarms), [idea 11](../workshops/2026-12-22-swiss-rail-discovery/research.md#11-replanning-trains-and-crews), [idea 12](../workshops/2026-12-22-swiss-rail-discovery/research.md#12-on-call-crews), and the earlier prototype in [reuse.md](../workshops/2026-12-22-swiss-rail-discovery/reuse.md).
- Related use case: [UC-002](uc-002-disruption-passenger-information.md) receives the event packages.
- Implementation plan: [UC-001 plan](../docs/implementation/uc-001-line-blockage-response.md), with [decision 0011](../docs/decisions/0011-tool-calling-agents-in-the-hub-backend.md). Parent issue: [#21](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/21).
- Fixtures: [`data/synthetic/uc-001/`](../data/synthetic/uc-001/README.md) and the golden event packages in [`data/synthetic/shared/events-0117.json`](../data/synthetic/shared/README.md).
- Backend: [`src/backends/hub-api/src/hub_api/uc001/`](../src/backends/hub-api/src/hub_api/uc001/) (fixture models, planner and relief checks, the incident reducer with its gates and event packages, the vision check, and the `/cases`, `/snapshot`, `/state` and `/vision` routes), using the hub's verified model client in [`hub_api/model.py`](../src/backends/hub-api/src/hub_api/model.py). Frontend: not yet created.

### Process and rules

- Fedlex: [Arbeitszeitgesetz (AZG)](https://www.fedlex.admin.ch/eli/cc/1972/604_612_536/de). Art. 4, 6, 7 and 8 cover working time, duty shift, breaks and rest. R1–R4 only borrow from them.
- Fedlex: [Verordnung zum Arbeitszeitgesetz (AZGV)](https://www.fedlex.admin.ch/eli/cc/2018/532/de). Art. 5 says what counts as working time; its break rules aren't reproduced.
- Fedlex: [Triebfahrzeugführerverordnung (VTE)](https://www.fedlex.admin.ch/eli/cc/2009/800/de). Art. 4 defines licence categories (B: all trains), Art. 6 requires piloting without route knowledge.
- BAV: [Das Arbeitszeitgesetz](https://www.bav.admin.ch/de/arbeitszeitgesetz). The AZG is a special law for public transport, supervised by the BAV.
- BAV: [Fahrdienstvorschriften (FDV)](https://www.bav.admin.ch/de/fahrdienstvorschriften-fdv). Safety rules for all train movements. Not implemented here, one reason closure stays with the train controller.
- TVS: [Nutzung von Trassen und Zusatzleistungen](https://www.tvs.ch/dienstleistungen/nutzung-von-trassen-und-zusatzleistungen?lang=de). Short-term path orders and extra trains go directly between railway undertaking and infrastructure manager.
- opentransportdata.swiss: [SIRI-SX cookbook](https://opentransportdata.swiss/en/cookbook/event-cookbook/siri-sx/). The event format behind UC-002; the package only borrows its idea of affected sections.

### Challenge and evidence

- BLS: [Fokus Naturgefahren, customer magazine 2018](https://www.bls.ch/de/dienstleistungen/waehrend-der-reise/kundenmagazin-2018-4/fokus-naturgefahren). 77 natural events in the history of the Lötschberg mountain line, 16 with track damage and closures of up to six days. For rockfall nets, a cut wire raises an alarm and cuts traction power; most such alarms come from small stones or short circuits. Archived, one system, not cameras.
- BLS: [Wegbereiter Südrampe, 20.08.2025](https://www.bls.ch/de/bls-inside/reisen-und-freizeit/2025/016-wegbereiter-suedrampe). An eight-person forest team secures the track against natural hazards. Nothing on crew selection.
- BLS: [NEAT](https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/neat). The real Lötschberg base tunnel is used to its limit, with two operable tubes on only about a third of it. Inspiration for the fictional Hochmatt tunnel, not evidence about it.
- BLS: [Disposition BLS Cargo, 2026](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2026/024-disposition-bls-cargo). Locomotive and driver dispatching is coordinated in shifts. No rules or tools named.
- ETH Zürich: [Trepat Borecka, doctoral thesis, 2026](https://www.research-collection.ethz.ch/items/25cbdd70-becc-45e8-a937-9e8fd684284e). Reviews timetable, rolling-stock and crew rescheduling, with machine learning complementing optimisation. Academic, not current practice.
- Microsoft Learn: [Vision-enabled chat models](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/gpt-with-vision) and [Foundry Models sold directly by Azure](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure). Image input and gpt-5.1 capabilities, nothing on detection accuracy.
- Microsoft Learn: [Structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). Schema-conform output; a valid schema doesn't make an observation true.
- Microsoft Learn: [Agent Framework overview](https://learn.microsoft.com/en-us/agent-framework/overview/) and [workflow capabilities](https://learn.microsoft.com/en-us/agent-framework/workflows/). Graph workflows, human-in-the-loop, checkpoints and observability.
- Microsoft Learn: [Agent tracing overview](https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept). Inputs, outputs and tool calls per run; workflow agents in preview.
- Microsoft Learn: [Azure Maps routing best practices](https://learn.microsoft.com/en-us/azure/azure-maps/how-to-use-best-practices-for-routing) and [geographic scope](https://learn.microsoft.com/en-us/azure/azure-maps/geographic-scope). Route Matrix returns many travel times in one request; data stays in the EU or US geography only with the matching geographic endpoint.

## Critique

- **The rules do most of the work.** Conflicts, options, checks, crew matching and plan checks are code; the model adds the alarm comparison, choices among valid options and explanations. If dispatching systems already propose reroutes and reliefs, the agent adds little. The rule-only view must show this, and presenters must not credit the AI with what code does.
- **Vision credibility.** A generated snapshot proves nothing about real detection. The image set reports false alarms, missed obstructions and "cannot tell" answers against the device alone, without claims for real cameras.
- **Checks, not compliance.** R1–R7 borrow from the AZG, AZGV and VTE, ignore company agreements and use a shorter break than the AZGV's usual meal break. Experts may challenge them, so the screen calls them demo checks.
- **Who approves what.** The split between the train controller confirming path changes and extra trains and the dispatchers deciding service, the bus dispatcher approving bay-only packages alone, and holding instructions until the whole plan is approved are assumptions to validate. Dispatchers may prefer to act bundle by bundle.
- **Superseded package facts.** A plan change after approval, such as a replaced bus card, can make bus facts in an approved package wrong. Packages are never edited or withdrawn: history is kept, a newly approved package supersedes the affected facts, and UC-002 treats the earlier facts as superseded, as when PKG-0117-3 ends bay B at 16:40. Until that package is approved, UC-002 still holds the earlier facts.
- **Overlap.** The earlier prototype already shows most of this story; reuse depends on ownership and licences. UC-002 depends on the frozen package contract and its shared golden fixture, so both specs and the fixture change together.
- **Skill matching.** In case A, a distance-sorted list differs only in showing an unavailable crew. Case C is the stronger argument.

## Open questions

None for the demo. The following are agreed assumptions, not claims about current railway practice:

- **Infrastructure:** The controller sees the alert and one approved synthetic still, with discrepancies and unknowns, never a safety verdict. The coordinator uses fictional skills, availability and travel times, with an explicit handover if no crew qualifies.
- **Transport:** Assume existing tools already cover some replanning. Both the rule-only and AI comparisons use the same solver. Credit the agent only for its choices and explanations. Check three trains in the 14:05–15:00 conflict window and affected duties through sign-off under simplified R1–R7, without off-duty call-ins.
- **Approvals:** The controller confirms path changes and extra trains. Dispatchers choose services and approve the whole plan; the bus dispatcher alone approves bay-only changes. Keep package history and supersede only affected facts on new approval.
