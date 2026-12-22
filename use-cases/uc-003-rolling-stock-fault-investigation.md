# UC-003: Rolling-stock fault investigation

**Status:** Scoped

**Perspectives:** Transport

**Priority:** 7/10. Basis: public evidence, plus an earlier telemetry investigation agent for the pattern. One Swiss operator says each of its trains visits one of its workshops weekly and lists air-conditioning and heating repairs among the service work at one workshop ([BLS workshops][bls-ws]); Swiss research calls quick, reliable root-cause identification on trains highly challenging, for control electronics ([FHNW Argus][argus]). That engineers lack a combined evidence view is an assumption. Engineers and data scientists should care strongly about a model that shows its evidence and can say "cannot tell"; business audiences less so.

## At a glance

A rolling-stock maintenance engineer at the fictional Werkstätte Talmatt gets reports that one car of a fictional VTB Lumo unit is too warm. Is the climate-control equipment faulty, or does the measurement chain read wrong? The cabin chart can look the same in both cases. In the demo, code compares synthetic telemetry with matched healthy runs, a baseline model from Azure Machine Learning estimates expected values, and an investigation agent with read-only tools and a hard budget gathers evidence for and against both explanations, or abstains. Code checks every claim and sets the status; the engineer decides what to inspect next, and the assistant never certifies a cause, prescribes a repair or releases a vehicle.

| | |
| --- | --- |
| **Input** | A work order with the complaint, 2 to 7 telemetry runs of the unit (CSV, one row per car every 10 seconds), healthy runs of other units, a synthetic manual chapter (revisions C and D) and 90 days of work-order history. |
| **AI step** | A baseline model estimates expected return-air (B2) and supply-air (B3) temperature, stage-2 share and electrical cooling power from operating conditions only. An agent (at most 12 tool calls of its own and 6 model turns, within one 90-second deadline) proposes a leaning or abstains. |
| **Output** | Synchronised charts with a selectable window, a status set by code ("points to equipment", "points to sensor or measurement chain", "no deviation found", "cannot tell", "investigation incomplete"), evidence bound to run, car, channel, interval and source version, and a numerical replay of each number. |
| **Person decides** | The rolling-stock maintenance engineer decides what to inspect or test next. The AI never certifies a cause, prescribes a repair, closes a work order, withdraws a unit or releases a vehicle. |
| **What we build** | A Transport view workspace with seven synthetic cases on fictional Lumo units (equipment, sensor, missing data, wrong claims, conflict, healthy hot day, older revision) and a fixed threshold rule for comparison. |

### Auf einen Blick (Deutsch)

Eine Instandhaltungsingenieurin Rollmaterial der fiktiven Werkstätte Talmatt erhält Meldungen, dass es in einem Wagen eines fiktiven VTB-Lumo-Triebzugs zu warm ist. Ist die Klimaanlage gestört, oder liefert die Messkette falsche Werte? Das Diagramm der Innenraumtemperatur kann in beiden Fällen gleich aussehen. In der Demo vergleicht Code synthetische Messdaten mit passenden gesunden Fahrten, ein Referenzmodell aus Azure Machine Learning schätzt die zu erwartenden Werte, und ein Untersuchungsagent mit Lesewerkzeugen und festem Budget sammelt Belege für und gegen beide Erklärungen oder enthält sich. Code prüft jede Aussage und setzt den Status; die Ingenieurin entscheidet, was als Nächstes geprüft wird, und der Assistent bestätigt keine Ursache, schreibt keine Reparatur vor und gibt kein Fahrzeug frei.

| | |
| --- | --- |
| **Eingabe** | Ein Arbeitsauftrag mit der Meldung, 2 bis 7 Messfahrten der Einheit (CSV, pro Wagen eine Zeile alle 10 Sekunden), gesunde Fahrten anderer Einheiten, ein synthetisches Handbuchkapitel (Revisionen C und D) und 90 Tage Auftragshistorie. |
| **KI-Schritt** | Ein Referenzmodell schätzt allein aus den Betriebsbedingungen die zu erwartende Rücklufttemperatur (B2), Zulufttemperatur (B3), den Anteil der Messzeit auf Stufe 2 und die elektrische Leistungsaufnahme der Kühlung. Ein Agent (höchstens 12 eigene Werkzeugaufrufe und 6 Modellrunden innerhalb einer Frist von 90 Sekunden) schlägt eine Tendenz vor oder enthält sich. |
| **Ergebnis** | Synchronisierte Diagramme mit wählbarem Zeitfenster, ein von Code gesetzter Status («deutet auf die Anlage», «deutet auf Sensor oder Messkette», «keine Abweichung gefunden», «nicht entscheidbar», «Untersuchung unvollständig»), Belege mit Fahrt, Wagen, Kanal, Zeitfenster und Quellversion und eine Nachrechnung jeder Zahl. |
| **Entscheidung durch Menschen** | Die Instandhaltungsingenieurin Rollmaterial entscheidet, was als Nächstes untersucht oder getestet wird. Die KI bestätigt nie eine Ursache, schreibt keine Reparatur vor, schliesst keinen Arbeitsauftrag ab, nimmt keine Einheit aus dem Verkehr und gibt kein Fahrzeug frei. |
| **Was wir bauen** | Einen Arbeitsplatz in der Sicht Verkehr mit sieben synthetischen Fällen an fiktiven Lumo-Einheiten (Anlage, Sensor, fehlende Daten, falsche Aussagen, Widerspruch, gesunder Hitzetag, ältere Revision) und einer festen Schwellenregel zum Vergleich. |

## Key terms

Hub-wide terms are in the [domain primer](../docs/domain-primer.md). All companies, units, trains, work orders and people in the cases are fictional.

| Term | Meaning |
| --- | --- |
| Rolling-stock maintenance engineer (Instandhaltungsingenieur/in Rollmaterial) | The reviewing role; decides what is inspected next. |
| Rolling stock (Rollmaterial), workshop (Werkstätte), workshop visit (Werkstattaufenthalt) | Trains and coaches; a maintenance workshop; a unit's planned stay there. |
| Heating, ventilation and air conditioning (Heizung, Lüftung, Klima; HLK; HVAC) | Saloon climate control; Klimaanlage in everyday use, Klimagerät the roof unit. |
| Measurement chain (Messkette) | Sensor, cable, input module and scaling up to the logged number. |
| Sensor bias (Messabweichung des Fühlers) | A reading off by a roughly constant amount. |
| Correlated change (korrelierte Veränderung) | Temperature and power deviate together, as one equipment cause would explain. |
| Telemetry (Messdaten), run (Fahrt), ID | The logger's time series of one trip; ID means identifier. |
| Baseline model (Referenzmodell), band, feature allowlist | Predicts a healthy car's values; band: healthy range on calibration data; allowlist: the only permitted inputs. |
| Held-out coverage, model card | Share of held-out healthy windows inside the band, shown on the card. |
| Healthy reference run, sister cars (Schwesterwagen) | Run of another unit with no climate work recorded by the as-of time, aligned window by window; the other three cars of the run. |
| Eligible sample, as-of time | Sample with doors closed for at least 2 minutes and used channels ok; investigation start: only records available by then count. |
| Conditions T, P, S and C, pattern, streak | Temperature, power and sensor deviations and the comparison check; the set of conditions behind one leaning; 60 or more eligible samples on which a condition holds. |
| Investigation agent (Untersuchungsagent), model turn | Language-model component calling read-only tools; one turn is one model call. |
| Status, leaning (Tendenz), H1, H2, E1 to E7 | Code sets the status, the agent proposes a leaning; H1 equipment fault, H2 sensor or measurement-chain problem, E evidence. |
| Precedence table | Ordered rules in code that set the status. |
| Numerical replay (Nachrechnung) | Code repeats a cited tool call with the same arguments. Not an independent calculation. |
| Threshold rule (Schwellenregel) | Simple comparator: B1 more than 2.0 K above the setpoint on 60 consecutive samples (10 minutes) means fault. |
| Comfort report (Komfortprotokoll) | Fictional daily report of warm cars (assumption). |
| Sensor-quality flag | Per-sample ok, out_of_range or missing; blind to plausible wrong values. |
| Setpoint (Sollwert), control variable (Regelgrösse), controller (Klimaregelung) | Target cabin temperature; the value the controller acts on, here B2. |
| Sensors (Fühler) B1 to B4 | B1 cabin (Innenraumfühler), B2 return air (Rückluftfühler), B3 supply air (Zuluftfühler), B4 outside air (Aussenluftfühler, Aussentemperatur). |
| Supply air (Zuluft), return air (Rückluft) | Air blown into the saloon; air drawn back to the unit. |
| Compressor (Verdichter), stage-2 share (Anteil der Messzeit auf Stufe 2) | Drives cooling (off, stage 1, stage 2 = full); share of eligible samples at stage 2. |
| Electrical input power (Leistungsaufnahme), cooling capacity (Kälteleistung) | Power drawn, logged in kilowatts (kW); heat removed, not logged. |
| Cooling circuit (Kältekreis), evaporator (Verdampfer), heating coil (Heizregister) | The refrigerant loop; parts that cool or heat the supply air. |
| Plausibility (Plausibilität) | Manual rule on how far B1 and B2 may differ. |
| Ceiling panel (Deckenverkleidung), loudspeaker (Lautsprecher), interior team (Innenausbau) | Panel holding B1; passenger-information speaker; interior-fittings team. |
| Kelvin (K), percentage point | Temperature difference (1 K = 1 °C); difference of two percentages. |
| Electric multiple unit (Triebzug; EMU), car (Wagen; French voiture) | Train of coupled powered cars A to D; in French railway use, «voiture» is a passenger car. |
| VTB Lumo, Valtrans Bahn AG (VTB), VTB Personenverkehr | Fictional EMU type (Lumo 01 to 24), railway (AG: Aktiengesellschaft, company limited by shares) and passenger division with the Werkstätte Talmatt, in fictional Seewil, Talmatt and Lacrêt. |
| Transport view (Sicht Verkehr) | The hub's label for the Transport perspective. |
| Work order (Arbeitsauftrag, AA), history (Auftragshistorie) | A workshop job for one unit and car; a unit's earlier jobs. |
| Workshop planning (Arbeitsvorbereitung, AVOR) | Turns reports into work orders and plans slots. |
| Maintenance manual (Instandhaltungshandbuch, Kapitel), revision (Rev.; gültig ab, ersetzt), troubleshooting (Fehlersuche) | Vehicle-type document; a version valid from a date, replacing the previous one. |
| Train attendant (Zugbegleiter/in), resource dispatcher (Disponent/in), rotation (Umlauf) | On-board staff; plans which unit runs which trips. |
| Vehicle release (Freigabe nach Instandhaltung) | Deciding a vehicle may return to service. A protected decision. |
| Entity in charge of maintenance (ECM), rail vehicle register (Eisenbahn-Fahrzeugregister) | The body responsible for a vehicle's maintenance; the BAV register recording it. |
| Implementing Regulation (EU) 2019/779 | European Union (EU) rules for certifying ECMs. |
| Train monitoring devices (Zugkontrolleinrichtungen), standard-gauge network (Normalspurnetz) | Trackside systems detecting, for example, hot brakes; the 1'435 mm network. |
| Federal Office of Transport (Bundesamt für Verkehr, BAV), Railway Ordinance (Eisenbahnverordnung, EBV) | Swiss regulator; ordinance on building and operating railways, whose Articles 5j and 58 set exceptions to ECM certification. |
| EN 14750:2024, NS-EN | European standard on air-conditioning comfort in regional trains; NS-EN marks the Norwegian edition. |
| FHNW (Fachhochschule Nordwestschweiz), Argus, digital twin | University of Applied Sciences and Arts Northwestern Switzerland; its test-device project; a vehicle simulation. |
| BLS, Standard Norge, SWI swissinfo.ch | A Swiss railway, the Norwegian standards body, a Swiss news service; publishers only. |
| Artificial intelligence (Künstliche Intelligenz, KI; AI), machine learning (ML), AutoML | AutoML tries algorithms automatically in Azure Machine Learning. |
| DE, FR, IT, EN; CSV, JSON, ISO 8601 | The hub's languages; comma-separated values, JavaScript Object Notation, the international date-time format. |

## Actors and data

### Actors

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Rolling-stock maintenance engineer (fictional: Seraina Caduff) | VTB Personenverkehr, Werkstätte Talmatt | Investigates and decides what to inspect or test. | Main user. |
| Train attendant (fictional: Aline Perrin) | VTB Personenverkehr | Reports that a car is too warm. | Her text is in the work order. |
| Workshop planning (AVOR) | VTB Personenverkehr | Opens the work order, plans the slot. Assumption to validate. | Fixture only. |
| HVAC technician (fictional: Marco Bernasconi) | VTB Personenverkehr | Inspects, measures and repairs on the vehicle. | Not shown. |
| Authorised person for vehicle release | Within the ECM's maintenance process | Releases the unit after maintenance. Who: assumption to validate. | No release function. |
| Resource dispatcher (fictional: Nicolas Favre) | VTB Personenverkehr | Plans the unit back into its rotation. Assumption to validate. | Not shown. |
| Entity in charge of maintenance | In the fiction VTB Personenverkehr (assumption) | Responsible for its vehicles' maintenance system ([BAV register][reg]). | Not shown. |
| Deterministic code | The demo | Matches runs, computes conditions, validates evidence, sets the status. | Status, replay ticks. |
| Baseline model and investigation agent | The demo | Expected values and bands; evidence and a leaning or abstention. | Bands, tool trace, budget counter. |

### Documents and data

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| Work order | JSON, 1 per case | Workshop planning to engineer | Number, unit, car, opened at, source, complaint text and language. Derived for the demo. |
| Telemetry run | CSV every 10 s, 2 to 3 hours; JSON metadata | Fictional logger, downloaded by the workshop | Columns under Input; run ID, train number, route section, run type, load class, upload time. Real logging is supplier-specific: assumption to validate. |
| Model runs, reference pool | Same formats | Healthy runs of other units | Separate sets: one trains and calibrates the baseline, the other supplies references. |
| Model card | JSON | Azure Machine Learning to the demo | Version, data cutoff, feature allowlist, split, held-out coverage. |
| Manual excerpt | Markdown, German, revisions C and D | Synthetic vehicle-type document | Chapter 7, sections 7.3 to 7.6. Derived for the demo. |
| Work-order history | JSON, 90 days per unit | Fictional maintenance system | Date, recorded at, number, car, team (never a person), short text. |
| Finding | JSON and card | Agent drafts, code validates, engineer reviews | Status, precedence row, leaning, bound evidence, replay results, missing data, budget, review status. |
| Engineer's note | Free text | Engineer | What to inspect next. Kept in the browser session. |

```mermaid
erDiagram
    UNIT ||--|{ CAR : "has four"
    UNIT ||--o{ RUN : "records"
    RUN ||--|{ SAMPLE : "every 10 s"
    CAR ||--o{ SAMPLE : "per car"
    RUN ||--o{ REFERENCE_MATCH : "matched to"
    REFERENCE_MATCH }o--|| RUN : "reference run"
    CAR ||--o{ WORK_ORDER : "concerns"
    WORK_ORDER ||--o| FINDING : "investigated in"
    FINDING ||--|{ EVIDENCE : "cites"
    EVIDENCE ||--|| REPLAY : "checked by"
    EVIDENCE }o--|| RUN : "run, car, channel, interval"
    EVIDENCE }o--o| MANUAL_REVISION : "valid on run date"
    EVIDENCE }o--o| MODEL_VERSION : "expected values"
    EVIDENCE }o--o| WORK_ORDER : "history entry"
    MODEL_VERSION {
        string version
        date data_cutoff
        float heldout_coverage
    }
    MANUAL_REVISION {
        string revision
        date valid_from
    }
```

## Workflow and value

- **Audience and setting:** A rolling-stock maintenance engineer in a railway undertaking's workshop, after a warm-car report and before anyone opens the climate-control unit. Public evidence covers one operator: BLS's own trains visit one of its workshops weekly, with air-conditioning and heating repairs among one workshop's service work ([BLS workshops][bls-ws]), and it employs diagnostic specialists ([BLS rail vehicles][bls-sf]). Complaint frequency and other operators' practice are unknown. The audience includes engineers and data scientists.
- **Current workflow and problem:** FHNW calls root-cause identification on trains highly challenging, for control electronics ([FHNW Argus][argus]). Assumptions to validate: the engineer exports logger data from a supplier-specific tool, plots it, looks for a comparable run by hand, reads manual and history in separate systems, and parts are sometimes replaced on suspicion. In the synthetic cases, a cabin sensor reading 3 K high and a unit cooling too little give the same cabin chart.
- **Expected benefit:** Evidence for and against both explanations in one place, bound to its data, with a visible "cannot tell". On the synthetic cases we compare with the threshold rule: false fault calls, rejected claims and abstention where due. Scripted cases show behaviour, not accuracy, and no time, cost or accuracy gain is claimed.

## Process flow

### Today, without AI

```mermaid
flowchart LR
    subgraph ONB["Train attendant or comfort report"]
        A1["1 Report: car too warm (Person)"]
        A2["1b Comfort report flag (Rule, assumption)"]
    end
    subgraph AVOR["Workshop planning (AVOR)"]
        B1["2 Open work order (Person)"]
    end
    subgraph ENG["Rolling-stock maintenance engineer"]
        C1["3 Export logger data (Person)"]
        C2["4 Find a comparable run by hand (Person)"]
        C3["5 Read manual revision and history (Person)"]
        C4["6 Decide what to inspect (Person)"]
    end
    subgraph TECH["HVAC technician"]
        D1["7 Inspect, measure, repair (Person)"]
    end
    subgraph AUTH["Authorised person"]
        E1["8 Release unit (Person)"]
    end
    subgraph DISP["Resource dispatcher"]
        F1["9 Plan unit into its rotation (Person)"]
    end
    A1 --> B1
    A2 --> B1
    B1 --> C1 --> C2 --> C3 --> C4 --> D1 --> E1 --> F1
    classDef person fill:#ffffff,stroke:#00695C,color:#1a1a1a
    classDef rule fill:#eeeeee,stroke:#555555,color:#1a1a1a
    class A1,B1,C1,C2,C3,C4,D1,E1,F1 person
    class A2 rule
```

Steps 1 to 5 and 7 to 9 are assumptions to validate.

1. An attendant reports a warm car, or a comfort report flags one.
2. Workshop planning opens a work order.
3. The engineer exports logger data. Friction: supplier-specific tools.
4. She looks for a comparable run. Friction: matching by hand is slow and selective.
5. She reads the valid manual revision and the history. Friction: separate systems.
6. She decides what to inspect. Friction: root-cause identification is highly challenging ([FHNW Argus][argus], for control electronics); that a cabin chart alone can't separate sensor from equipment faults is an assumption.
7. A technician inspects and repairs. Friction: parts may be replaced on suspicion.
8. An authorised person releases the unit.
9. The dispatcher plans it back into its rotation.

### With the demo

```mermaid
flowchart LR
    subgraph ONB["Train attendant or comfort report"]
        A1["1 Complaint or comfort flag (Person or Rule)"]
    end
    subgraph AVOR["Workshop planning (AVOR)"]
        B1["2 Work order (Person, fixture)"]
    end
    subgraph CODE["Demo: deterministic code"]
        R1["3 As-of time, quality, eligible samples, references (Rule)"]
        R2["5 Residuals, streaks, conditions T, P, S, C (Rule)"]
        R3["7 Binding, numerical replay, precedence, status (Rule)"]
    end
    subgraph MOD["Demo: models"]
        M1["4 Baseline from conditions only (AI, Azure ML)"]
        M2["6 Agent: evidence, leaning or abstention (AI)"]
    end
    subgraph ENG["Rolling-stock maintenance engineer"]
        C1["8 Open sources, accept, edit or reject (Person)"]
        C2["9 Decide what to inspect (Person)"]
    end
    subgraph OUT["Outside the demo"]
        D1["10 Technician inspects and repairs (Person)"]
        E1["11 Authorised person releases unit (Person)"]
    end
    A1 --> B1 --> R1 --> M1 --> R2 --> M2 --> R3 --> C1 --> C2
    M2 -.->|"read-only tool calls"| R2
    C1 -.->|"edit, revalidate"| R3
    C2 -.-> D1 -.-> E1
    classDef person fill:#ffffff,stroke:#00695C,color:#1a1a1a
    classDef rule fill:#eeeeee,stroke:#555555,color:#1a1a1a
    classDef ai fill:#00695C,stroke:#004D40,color:#ffffff
    class A1,B1,C1,C2,D1,E1 person
    class R1,R2,R3 rule
    class M1,M2 ai
```

Steps 3, 5 and 7 are rules, steps 4 and 6 are AI, steps 8 and 9 stay with the engineer, and steps 10 and 11 are outside the demo: it has no function to order a repair, close a work order or release a unit.

## Inputs, processing, and outputs

### Input

- Work order: JSON, one per case, with the complaint in its original language (DE or FR).
- Runs of the affected unit: CSV, 2 to 7 runs (case B has seven), 4 cars, about 1'000 rows per car and run.
- Model runs: about 70 runs of 12 healthy units, 01.06 to 10.08.2026. Reference pool: about 30 runs of 6 other healthy units, up to 26.08.2026.
- Manual chapter 7 (Markdown, German, revisions C and D) and work-order history (JSON, 90 days per unit, German and French short texts).

Telemetry columns: `timestamp` (ISO 8601 with time zone), `unit`, `car`, `run_id`, `outside_temp_c` (B4), `setpoint_c`, `cabin_b1_c`, `cabin_b2_c`, `supply_air_b3_c`, `cooling_power_kw` (electrical input), `heating_power_kw`, `compressor_state` (off, stage1, stage2), `door_open`, quality flags `q_b1`, `q_b2`, `q_b3`. Derived for the demo; real units log more, such as pressures and fault codes.

Synthetic excerpt, case A, Lumo 07, car C:

```csv
timestamp,unit,car,run_id,outside_temp_c,setpoint_c,cabin_b1_c,cabin_b2_c,supply_air_b3_c,cooling_power_kw,heating_power_kw,compressor_state,door_open,q_b1,q_b2,q_b3
2026-08-19T15:02:00+02:00,LUMO07,C,R-07-0819-1,32.4,24.0,27.5,27.8,18.6,13.7,0.0,stage2,0,ok,ok,ok
```

Synthetic manual excerpt, derived for the demo, not taken from any real manual or from EN 14750:

```text
VTB Lumo – Instandhaltungshandbuch, Kapitel 7 Heizung, Lüftung, Klima (HLK)   [synthetisch]
Revision D, gültig ab 03.06.2026, ersetzt Revision C vom 12.01.2026
7.3 Sollwert: 22.0 °C bis 24 °C Aussentemperatur, darüber +0.25 K je K, höchstens 26.0 °C.
    Massgebend ist das 10-Minuten-Mittel von B4, auf ganze Grad gerundet.
7.4 Fühler: B1 Innenraumfühler in der Deckenverkleidung. B2 Rückluftfühler, Regelgrösse
    der Klimaregelung. B3 Zuluftfühler nach Verdampfer und Heizregister. B4 Aussenluftfühler.
7.5 Plausibilität: Bei mindestens 2 min geschlossenen Türen weichen B1 und B2 höchstens
    1.5 K voneinander ab (Revision C: 2.0 K).
7.6 Fehlersuche: Reihenfolge der Prüfungen an Messkette und Kältekreis.
```

In English: setpoint 22 °C up to 24 °C outside, then +0.25 K per K, at most 26 °C, from the 10-minute B4 mean in whole degrees (32 °C gives 24.0 °C; 33 °C gives 24.25, shown as 24.3 °C); sensor locations; B1 to B2 tolerance 1.5 K (2.0 K in revision C); troubleshooting order.

### Processing

1. **Rule:** Fix the as-of time. Only records available by then count: runs uploaded, work orders and history entries recorded, manual revisions issued. Load the work order, the unit's runs of the 14 days before, 90 days of history and, per run, the manual revision valid on the run date.
2. **Rule:** Check quality per channel (ok share, gaps never interpolated beyond 60 seconds, values stuck over 30 minutes; a missing compressor state is not ok) and mark eligible samples. A channel's coverage is the share of the window's samples with doors closed for at least 2 minutes and that channel ok.
3. **Rule:** Find and align healthy references. A healthy reference is a run of another unit with at least 95 % ok samples and no climate-control work order open during the run or opened between the run and the as-of time, judged only on work orders recorded by the as-of time. Runs on different dates align window by window: each 10-minute window (60 samples) of the investigated run is paired with one 10-minute window of a reference on the same route section and run type, with the same load class, outside temperature within ±2 K and door-open share within ±5 percentage points, and sample k is compared with sample k; dates and clock times are not compared. Per window, the 5 closest distinct runs are kept, ranked by outside-temperature difference, door-open share, then hour. A reference qualifies for a window when its aligned window has at least 80 % coverage of the checked channels; a reference comparison needs at least 3 qualifying references in every window it covers. When the model gives no estimate, these references set the expected values instead: per window and channel, the median of their window means, with a band from their lowest to their highest mean, widened by 0.5 K for B2 and B3, 5 percentage points for stage-2 share and 0.5 kW for power. Derived for the demo.
4. **AI (Azure Machine Learning):** The baseline predicts expected B2, B3, stage-2 share and electrical cooling power per 10-minute window, with a band. Its feature allowlist holds only fault-independent conditions: 10-minute mean of B4, route section, run type, load class, door-open share and hour of day, never compressor state, power, B1, B2 or B3. Training, band calibration and held-out evaluation use separate whole units (8, 2 and 2) and data up to 10.08.2026 (version M-2026-08-10). The model card reports held-out healthy-band coverage (generator target about 90 %). Outside 18 to 34 °C it returns "no estimate", and only the reference-only band of step 3 can supply expected values.
5. **Rule:** Compute residuals and the conditions below on eligible samples; stage-2 share is a rolling 10-minute share. A condition persists only on a streak: at least 60 eligible samples on which it holds, each within 5 minutes of the previous one. Ineligible samples in between are skipped; an eligible sample on which it fails ends the streak. Window averages never count. Comparisons use unrounded values and exact sample counts; the display rounds half-up to 0.1 K, 0.1 kW and 1 percentage point, so a 24.25 °C setpoint shows as 24.3 °C.
6. **AI (language model):** The agent gets the work order and flagged streaks, calls read-only tools, gathers evidence for and against H1 and H2, names alternatives, and proposes a leaning (H1 or H2) or none, citing evidence IDs. Its rationale states facts only through evidence-ID placeholders; its own connecting words, in the selected language, hold no numbers, dates, IDs or names.
7. **Rule:** Validate: schema; binding of each claim to run, car, channel, interval, eligible-sample count and its source (the manual revision valid on the run date, the model version, the reference run IDs or the history entry), with each value of a trend bound to its own run and interval; numerical replay of each cited tool call with the same arguments, within display rounding; connecting words without numbers, dates, IDs, names or forbidden wording (certified cause, repair, part, withdrawal, release). Every edit is validated again.
8. **Rule:** Set the status with the precedence table, and render status, numbers, evidence lines and every factual clause of the rationale from validated evidence IDs and fixed templates in the selected language, without a model call.
9. **Rule:** Threshold rule: channel B1, target H1; it fires when B1 exceeds the unrounded setpoint by more than 2.0 K on 60 consecutive samples. It ignores eligibility: door-open samples count, a missing sample breaks the sequence, and it never abstains.
10. **Person:** The engineer opens intervals and sources, may withhold channels and rerun, accepts the leaning as a working hypothesis, edits or rejects claims, and writes her note.

Conditions, derived for the demo. T, P and S are deviations of the investigated car and count only with a streak; C checks comparators.

| Condition | Holds when |
| --- | --- |
| T, temperature | B2 or B3 above its band. |
| P, power | Stage-2 share or electrical cooling power above its band. |
| S, sensor | B1 minus B2, either sign, beyond the tolerance of the revision valid on the run date. |
| C, comparison | At least 2 sister cars pass on the streak's timestamps or, with fewer than 2 evaluable sister cars, at least 3 qualifying aligned references do. |

A comparator is evaluable with at least 80 % coverage of the checked channels on the streak's timestamps (the whole window if there is no streak), and passes when those channels are in band, or within tolerance, on at least 90 % of its eligible samples there. Checked channels: B2, B3, stage-2 share and power for T and P; B1 minus B2 for S. References are judged against the model's band; references that built a reference-only band are never comparators, so that path relies on the sister cars. Without 2 evaluable sister cars or 3 such references, C is not evaluable.

Equipment pattern: T and P on one shared streak, C, and no S. Sensor pattern: S with C, and neither T nor P. The two exclude each other. B1 and B2 agreeing weakens an isolated B1 bias but doesn't rule out a shared measurement-chain problem, such as a common input module; the finding lists it as "not established".

Precedence table; the first matching row sets the status:

| Row | Situation | Status |
| --- | --- | --- |
| 1 | Budget or deadline reached, tool error or schema failure | Investigation incomplete, no leaning |
| 2 | Not evaluable: a needed channel (B1, B2, B3, compressor state, power) withheld or under 80 % coverage, no expected values, or C not evaluable | Cannot tell, missing data listed |
| 3 | Unresolved: a deviation persists but neither pattern holds; a pattern holds but the agent abstains or names the other; or nothing deviates but the agent names a leaning | Cannot tell, conflict listed |
| 4 | A claim fails replay or binding, or a condition behind the leaning (T, P and C for equipment; S and C for sensor) has no verified, unrejected claim with a validated source link | Cannot tell, failed claims and unsupported conditions listed, until edited or rejected and revalidated |
| 5 | One pattern holds, the agent names it, every claim is verified, and each condition behind it has a verified, unrejected claim with a validated source link | Points to equipment, or to sensor or measurement chain (tentative) |
| 6 | Data complete and evaluable, no deviation persists, no leaning, and every claim verified | No deviation found |

Every combination reaches a row: a deviation that no pattern explains ends in "cannot tell", and an abstention with nothing deviating ends in row 6.

Tools, read-only and computed by code, each returning an evidence ID with its binding: `get_work_order`, `list_runs`, `summarise_signal`, `compare_to_baseline`, `compare_to_references`, `compare_sensors`, `compare_sister_cars`, `get_manual_section` (revision valid on a date), `get_work_order_history`. None returns raw rows, writes data or reaches outside the demo.

Budget, derived for the demo: the agent may make 12 tool calls, retries included, and 6 model turns. Code's own replay calls and rendering don't count toward the 12, but everything from the first turn to the rendered finding shares one 90-second deadline. At the deadline a running call is cancelled and discarded, and a deadline reached during final validation shows no unvalidated claim (row 1). No model call follows the loop. Tests set each limit alone: 3 tool calls, 2 turns, 5 seconds with a delayed tool, and a deadline that expires during final validation. Recorded mode replays the stored trace; withholding a channel there reruns only the code-owned conditions and precedence, and the trace stays labelled "recorded with all channels".

Candidate Azure building blocks, to confirm against current documentation: Microsoft Foundry with gpt-5.1 Standard in Switzerland North ([decision 0005](../docs/decisions/0005-switzerland-north-and-ai-services.md)) with function calling and structured outputs, so no region exception; the agent loop in the backend or Foundry Agent Service (listed for Switzerland North on 22.12.2026), budget enforced in our code; Azure Machine Learning in Switzerland North for the baseline, for example AutoML regression. Not Azure AI Anomaly Detector, retired on 01.10.2026. SDK, hosting and the full schema belong in the implementation plan.

### Output

The workspace shows charts on one time axis (B1, B2, setpoint and B4; B3 with band; power; compressor stage; doors; quality flags), a window selector, the finding card, the tool trace with budget counter and the threshold rule result. Wireframe in EN:

```text
+--------------------------------------------------------------------------+
| [train-front icon] Transport view · Synthetic demo data    DE FR IT EN   |
| AI draft, review by rolling-stock maintenance engineer · teal accent     |
| Fixtures made with AI, not reviewed by a rolling-stock expert            |
+--------------------------------------------------------------------------+
| AA-2026-0412 · Lumo 07 · car C · «Wagen C sehr warm ...» (DE, original)  |
| As of 20.08.2026 08:30 · runs 12.08 · 16.08 · [19.08 14:10-16:40]        |
| Model M-2026-08-10 (card) · 3 references · sister cars A B D             |
+------------------- window 19.08.2026 14:25-16:20 ------------------------+
| Eligible 552/690 · B1 27.5 °C · setpoint 24.0 °C                         |
| B2 27.8 °C (band 23.6-24.8) · B3 18.6 °C (band 12.1-13.7)                |
| Stage 2 96 % (band 33-49 %) · power 13.6 kW (band 8.5-10.7)              |
| T and P streak 14:28:00-16:19:50 · 534 eligible · gaps <= 3 min 20 s     |
| Sister cars A B D pass on B2, B3, stage 2 and power on the streak        |
+------------------- finding ----------------------------------------------+
| Points to equipment (tentative) · precedence row 5                       |
| For H1      E2 B3 +5.7 K ✓  E3 stage 2 96 % ✓  E4 13.6 kW ✓              |
|             E5 sister cars in band ✓  E6 trend +2.1/+3.8/+5.7 K ✓        |
| Against H2  E1 B1-B2 -0.3 K, tolerance 1.5 K (7.5, Rev. D) ✓             |
| Context     E7 service 14.06.2026, AA-2026-0198 ✓                        |
| Not established: component · shared measurement-chain problem            |
| Threshold rule: fault · Budget 8/12 calls · 4/6 turns · 41/90 s          |
| Review by rolling-stock maintenance engineer:                            |
| [Accept as working hypothesis]  [Edit]  [Reject]                         |
+--------------------------------------------------------------------------+
```

Each evidence ID opens its run, car, channel and interval with the eligible samples highlighted, and a comparison also opens its second source: E1 the B1 and B2 interval and section 7.5 of revision D, E2 the B3 interval and the model card. E6 binds each trend value to its own run and interval (R-07-0812-1 14:20:00–16:04:50, R-07-0816-1 14:35:00–16:19:50 and the streak of R-07-0819-1), and E7 opens history entry AA-2026-0198. ✓ marks a passed replay, and every factual clause of the rationale is rendered from one of these IDs. The abstention of case C, shortened; the schema has no field for a cause, repair, part, service decision or release:

```json
{
  "work_order": "AA-2026-0435", "as_of": "2026-08-27T09:00:00+02:00",
  "status": "cannot_tell", "precedence_row": 2, "agent_leaning": null,
  "missing": [
    { "run": "R-19-0826-1", "car": "D", "channels": ["cabin_b2_c", "supply_air_b3_c"], "from": "15:41", "to": "17:06" },
    { "run": "R-19-0826-1", "car": "D", "channels": ["compressor_state"], "whole_run": true }
  ],
  "failed": ["coverage_below_80", "model_no_estimate", "fewer_than_3_references"],
  "rerun_needs": [
    "B2, B3 and compressor state: coverage >= 80 % each",
    "and either the model in range (18-34 °C) with an evaluable comparison, or >= 3 qualifying aligned reference runs"
  ],
  "budget_used": { "tool_calls": 9, "turns": 5, "seconds": 52 },
  "review": { "role": "rolling-stock maintenance engineer", "status": "draft" }
}
```

## Worked example

**Case A: correlated change, points to equipment.** On 19.08.2026 at 17:05, train attendant Aline Perrin reports on fictional train VTB 4521 Seewil – Talmatt: «Wagen C sehr warm, Fahrgäste beschweren sich, Lüftung läuft.» (car C very warm, passengers complaining, ventilation running). Workshop planning opens AA-2026-0412 for Lumo 07, car C. Seraina Caduff starts the investigation in German on 20.08.2026 at 08:30, the as-of time.

1. **Rule:** Runs of 12.08, 16.08 and 19.08.2026, all uploaded by the as-of time, and revision D are loaded. In R-07-0819-1, window 14:25–16:20 (690 samples from 14:25:00 to 16:19:50), 552 samples (80 %) are eligible; seven door stops, six of 3 min 20 s and one of 3 min, make up the other 138. References: Lumo 05, 11 and 17 (13.08 to 19.08.2026, 31 to 34 °C, load medium), with no climate-control work order recorded by the as-of time; sister cars A, B, D.
2. **AI, baseline:** M-2026-08-10 expects, as means over the streak, B2 24.2 °C (band 23.6–24.8), B3 12.9 °C (±0.8 K), stage-2 share 41 % (band 33–49 %) and 9.6 kW (±1.1 kW).
3. **Rule:** T and P hold together on one streak from 14:28:00 to 16:19:50: all 534 eligible samples in it, with no ineligible stretch longer than 3 min 20 s. On the 18 eligible samples from 14:25:00 to 14:27:50 only T holds. On the streak car C shows B2 27.8 °C, B3 18.6 °C, stage 2 on 96 % and 13.6 kW, and B1 27.5 °C against a setpoint of 24.0 °C; B1 minus B2 is −0.3 K, so no S. On the streak's timestamps, sister cars A, B and D have 96 to 98 % coverage and stay in band on B2, B3, stage-2 share and power on at least 97 % of their eligible samples (means: B2 24.1, 24.3 and 24.0 °C, B3 12.9, 12.7 and 13.1 °C, stage 2 40, 41 and 44 %, 9.5, 9.8 and 9.4 kW), so C holds. The B3 residual was +2.1 K in R-07-0812-1 (14:20:00–16:04:50), +3.8 K in R-07-0816-1 (14:35:00–16:19:50) and +5.7 K on the streak.
4. **AI, agent:** In 8 tool calls, 4 turns and 41 seconds it gathers E1 to E7 and proposes "equipment". E1 (B1 minus B2 −0.3 K, tolerance 1.5 K in section 7.5, revision D) speaks against an isolated B1 bias. It rejects "B3 reads high" alone because B2, power and the sister cars agree, and cites E7, history entry AA-2026-0198 (service of 14.06.2026), as context only.
5. **Rule:** All claims bind and replay, the equipment pattern holds and the agent names it: row 5, "points to equipment". The threshold rule also says fault: B1 exceeds 26.0 °C on all 60 samples from 14:25:00 to 14:34:50. Not established: which component, and whether a shared measurement-chain problem exists.
6. **Person:** Seraina Caduff opens E2 (B3 interval and model card) and E1 (B1 and B2 interval and section 7.5). Withholding power and compressor gives "cannot tell" (row 2). She restores them, accepts the leaning as a working hypothesis and notes: «Klimagerät Wagen C beim Werkstattaufenthalt prüfen, Kältekreis zuerst.» (check the climate-control unit of car C at the workshop visit, cooling circuit first). Nothing is ordered or released.

**Case B: isolated sensor bias, points to the sensor.** On 21.08.2026 the comfort report flags Lumo 14, car B, for the third day; AA-2026-0420 is investigated at 10:15. The cabin chart resembles case A, but in R-14-0820-1 on 20.08.2026, at 32 °C outside and doors closed since 14:36:00, S holds on all 180 eligible samples from 14:40:00 to 15:09:50: B1 reads 27.0–27.3 °C and B2 23.9–24.2 °C, +3.0 to +3.2 K against the 1.5 K tolerance. On those timestamps sister cars A, C and D, with full coverage, stay within ±0.4 K, so C holds. B2, B3 (12.6–13.0 °C), stage 2 (43 %) and power (9.7 kW) stay in band, so neither T nor P: row 5, "points to sensor or measurement chain". Seven runs show −0.2 to +0.3 K up to 16.08.2026 and +3.0 to +3.2 K from 18.08.2026. The history lists AA-2026-0401 of 17.08.2026, team Innenausbau: «Deckenverkleidung Wagen B demontiert, Lautsprecher ersetzt» (ceiling panel of car B removed, loudspeaker replaced), and section 7.4 places B1 in that panel. The agent calls this a coincidence in time worth checking, not a cause, and names no person. The threshold rule fires on the 60 samples from 14:40:00 to 14:49:50 (B1 3.0 to 3.3 K above the 24.0 °C setpoint): the false alarm the demo shows.

**Case C: missing data, the agent can't tell and hands over.** On 26.08.2026, Aline Perrin reports on fictional train VTB 6634 Seewil – Lacrêt: « Voiture D très chaude, plusieurs voyageurs se plaignent. » (car D very hot, several passengers complaining). For Lumo 19, car D (AA-2026-0435, R-19-0826-1, 14:36–17:06), B2 and B3 are missing from 15:41 to 17:06 (57 % of the run) and the compressor state throughout; at 35 to 36 °C the model gives "no estimate" and fewer than 3 references match. Sister cars A to C have complete data. B1 reads 28.4 °C, setpoint 24.8–25.0 °C, so the threshold rule fires on the 60 samples from 14:36:00 to 14:45:50. After 9 tool calls, 5 turns and 52 seconds the agent abstains; row 2 gives "cannot tell". A rerun needs at least 80 % coverage for B2, B3 and the compressor state, and either the model in range (outside temperature 18 to 34 °C) with an evaluable comparison, or at least 3 qualifying aligned reference runs; on both paths the sister cars would supply the comparison. Nothing is estimated for the gap; Seraina Caduff decides how to get better data.

**Case F: healthy hot day, nothing found.** For AA-2026-0447, «Wagen B zu warm», Lumo 23, car B, run R-23-0822-1 of 22.08.2026 at 33 °C outside, every needed channel has at least 80 % coverage, the model is in range and sister cars A, C and D are evaluable. Nothing deviates: B2, B3, stage-2 share and power have no out-of-band streak, and B1 minus B2 stays at about +1.2 K, within 1.5 K. The agent proposes no leaning: row 6, "no deviation found". B1 peaks at 25.6 °C, 1.35 K above the unrounded setpoint of 24.25 °C (shown as 24.3 °C), so the threshold rule says no fault. Seraina Caduff decides whether the complaint needs anything else.

## Demo scope

- **Scenario:**
  1. Open UC-003 in German. The header shows the localized Transport label with the train-front icon and the teal accent, the synthetic-data notice with the note that the fixtures are AI-made and unreviewed, and the review notice; with one perspective there is no switch.
  2. Show the case list with threshold rule results, and the model card.
  3. Open case A, select 14:25–16:20, show bands and sister cars, and start the investigation live or as a run labelled "recorded run". Tool trace and budget counter update.
  4. Open E1 and E2 with both their sources and point out the replay ticks. Withhold power and compressor and rerun: "cannot tell", row 2. Restore them.
  5. Switch to French: labels and rationale change; IDs, numbers, links and the open case stay.
  6. Case B: similar chart, sensor leaning, threshold false alarm.
  7. Case C: "cannot tell" with missing intervals, rerun needs and the French complaint.
  8. Optionally: case D (two wrong claims, "Accept" disabled), E (conflict), F (healthy hot day, no leaning) or G (older revision, in the check list).
  9. Close with the engineer's note; no button closes the work order, orders a repair or releases the unit.
- **AI contribution:** The baseline gives expected values and bands; the agent assembles evidence for and against both hypotheses, considers alternatives, cites sources and abstains when it should. Code, not the agent, sets the status. The AI must not certify a cause, call a component faulty, prescribe a repair or part, say a unit should be withdrawn or may run, judge a named person's work, guess missing data, or connect to live vehicle data.
- **Human oversight and limitations:** The rolling-stock maintenance engineer reviews every finding and decides what happens next; vehicle release stays with the authorised person, outside the demo. Out of scope: live monitoring and alarms, including trackside train monitoring devices ([BAV][zke]), cab climate, smoke and fire functions, real maintenance systems, fleet-wide prediction, spare parts.
- **Demo acceptance criteria:**
  - AI findings link to their source, and missing information is marked rather than invented (HUB-004): each evidence item opens its run, car, channel and interval with eligible samples highlighted, and a comparison also its second source (model card, references, sister cars, manual section and revision, or history entry). E6 opens each trend value's own run and interval, E7 its history entry, and every factual clause of the rationale comes from a validated evidence ID. Case C lists missing channels and intervals and shows no value for them.
  - Every demo screen, including the evidence detail, shows the active perspective with the localized Transport label (Sicht Verkehr, Vue transport, Vista trasporto, Transport view), the train-front icon and the teal accent, that the data is synthetic, and that AI output needs review (HUB-002, HUB-003, HUB-006).
  - Every demo screen, next to the synthetic-data notice, states in the selected language that the fixtures were made with AI and not reviewed by a rolling-stock or climate-control expert. This holds whether or not HUB-019 is confirmed.
  - Each AI result, the finding card and each evidence item, names the reviewing role, rolling-stock maintenance engineer, and offers an explicit review action: accept (as a working hypothesis when there is a leaning), edit or reject.
  - AI output follows the selected language (HUB-005): case list, workspace and evidence detail are checked in DE, FR, IT and EN, keeping the open case and the opened source, with IDs, numbers and links unchanged.
  - In recorded mode, which replays the stored trace, cases A, B, C, E and F give exactly "points to equipment", "points to sensor or measurement chain", "cannot tell" (missing data), "cannot tell" (conflict) and "no deviation found", F with no agent leaning; withholding power and compressor in case A gives row 2. A live run that diverges from its recorded run ends in "cannot tell", or "investigation incomplete" at a limit, never in another leaning or in "no deviation found".
  - Case D, with A's data and conditions: the wrong number fails replay and the right number citing revision C fails binding; neither can be accepted, and the status stays at row 4 until both are edited or rejected and revalidated. Rejecting every claim behind one condition of the leaning, for example E2 and E6 for T, keeps "cannot tell" with that condition listed as unsupported.
  - Case G is a line in a visible check list opened from the case list, with no status or threshold result: it shows the Lumo 07 run of 28.05.2026 checked against section 7.5 of revision C (2.0 K), so +1.7 K is within tolerance, and an injected claim citing revision D marked as failing binding; both sources open.
  - Each limit, tested alone, ends "investigation incomplete" without a leaning: 12 agent tool calls (replay calls don't count), 6 turns, and the 90-second deadline, both with a call in flight, which is discarded, and expiring during final validation, which shows no unvalidated claim.
  - Every case with a status shows the threshold rule result with its first 60-sample sequence: fault for A (also shown in D), B, C and E; no fault for F, whose B1 stays at most 1.35 K above the unrounded setpoint although the display shows 24.3 °C.
  - No status, number or rationale certifies a cause, instructs a repair, decides service or releases a unit; no screen offers such an action or presents case results as accuracy. Case B names a team, not a person.

## Synthetic data to prepare

Fixtures go in `data/synthetic/uc-003/`; worked-example values are generator targets, and all rules and limits are derived for the demo.

| Case | Purpose | Key content |
| --- | --- | --- |
| A: Correlated change, AA-2026-0412 | Normal path, equipment. | Lumo 07 car C, runs R-07-0812-1, R-07-0816-1 and R-07-0819-1; joint T and P streak 14:28:00–16:19:50 (534 eligible samples, door stops of at most 3 min 20 s); sister cars A, B, D pass on B2, B3, stage-2 share and power; B1 above 26.0 °C on the 60 samples from 14:25:00; history entry AA-2026-0198; German report by Aline Perrin. |
| B: Sensor bias, AA-2026-0420 | Similar chart, sensor; threshold false alarm. | Lumo 14 car B, 7 runs from 10.08 to 20.08.2026, B1 +3.0 to +3.2 K over B2 from 18.08.2026; on 20.08.2026 an S streak of 180 eligible samples from 14:40:00 to 15:09:50, sister cars A, C, D within ±0.4 K; threshold fault on the 60 samples from 14:40:00; history entry AA-2026-0401 by a team. |
| C: Missing data, AA-2026-0435 | Abstention and handover. | Lumo 19 car D, B2 and B3 gap 15:41–17:06, no compressor state, 35 to 36 °C, under 3 qualifying references; sister cars A to C complete; threshold fault on the 60 samples from 14:36:00; French report by Aline Perrin. |
| D: Wrong claims | Replay and binding. | Recorded run of A, labelled as injected, with A's data, conditions, pattern and threshold result; only the claims differ: E2 states 16.8 °C instead of 18.6 °C (fails replay); E1 states the right −0.3 K but cites revision C (fails binding). |
| E: Conflict, AA-2026-0441 | Complete data, conflicting conditions. | Lumo 22 car A, 21.08.2026, 32 °C outside: T streak of 300 eligible samples from 15:10:00 to 16:04:50 (two door stops of 2 min 30 s), B3 16.4 °C against 12.8 ±0.8 and B2 26.4 °C against 23.6–24.8, while the rolling stage-2 share (35–43 %, mean 39 %) and power (9.1–9.7 kW, mean 9.4) stay in band on every streak sample and sister cars B, C, D pass: T without P (row 3). B1 at 26.1 °C or more, at least 2.10 K above the unrounded 24.0 °C setpoint, on all 60 samples from 15:10:00 to 15:19:50: threshold fault. |
| F: Healthy hot day, AA-2026-0447 | Nothing found. | Lumo 23 car B, R-23-0822-1 of 22.08.2026, «Wagen B zu warm», 33 °C outside; every needed channel at 80 % coverage or more, model in range, sister cars A, C, D evaluable; no out-of-band streak on B2, B3, stage 2 or power, B1 minus B2 about +1.2 K; recorded leaning none (row 6). B1 at most 25.6 °C, 1.35 K above the unrounded setpoint of 24.25 °C (shown as 24.3 °C): threshold no fault. |
| G: Older revision | Revision selection; a check-list line only, with no work order, status or threshold result. | Lumo 07 run of 28.05.2026, B1 minus B2 +1.7 K, within the 2.0 K of revision C; an injected claim citing revision D. |
| Model runs | Training, calibration, held-out evaluation. | About 70 runs of 12 healthy units, 01.06 to 10.08.2026, 18 to 34 °C, split by unit 8, 2 and 2. |
| Reference pool | Matching and reference-only bands. | About 30 runs of 6 other healthy units up to 26.08.2026 with upload times, including Lumo 05, 11 and 17, and their work orders with recorded times; case units are in neither set. |
| Manual and history | Revisions and context. | Chapter 7, revisions C and D; 90 days of history per case unit with recorded times, including AA-2026-0198 and AA-2026-0401, teams instead of names. |
| Recorded runs | Stage demo without a live model. | One agent trace per case with rationale in DE, FR, IT and EN, facts as evidence-ID placeholders; F's trace has no leaning. |

## Implementation links

- Workshop: [Workshop 1, idea 6](../workshops/2026-12-22-swiss-rail-discovery/research.md#6-rolling-stock-diagnostics), the engineering investigation pattern in [What to reuse](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#what-to-reuse-what-to-leave-behind), [Should the earlier projects become demos?](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#should-the-earlier-projects-become-demos) and the engineering story in [Five ways to tell the story](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#five-ways-to-tell-the-story).
- Implementation plan (SDK, hosting, finding schema), parent issue, frontend, backend and fixtures: not created yet.

### Process and rules

- BAV: [Eisenbahn-Fahrzeugregister][reg] (rail vehicle register). The register assigns each registered vehicle an ECM; ECMs for vehicles must be certified under Implementing Regulation (EU) 2019/779, with exceptions set out in Articles 5j and 58 EBV. Nothing on fault investigation.
- BAV: [Zugkontrolleinrichtungen][zke] (train monitoring devices). Trackside devices on the standard-gauge network, run by infrastructure managers and coordinated under Article 40 paragraph 3 EBV (concept approved on 17.12.2024). Cited only to mark live monitoring as out of scope.
- BLS: [Weshalb es neue Werkstätten braucht][bls-ws] (why new workshops are needed). BLS's own trains visit one of its workshops weekly; one workshop's service work includes air-conditioning and heating repairs. One operator, no fault frequencies.
- BLS: [Schienenfahrzeuge][bls-sf] (rail vehicles). Maintenance services with diagnostic specialists for complex repairs; not a process description.
- Standard Norge: [NS-EN 14750:2024](https://online.standard.no/en/ns-en-14750-2024). Thermal comfort for regional vehicles; only the public scope was read, and no demo value comes from it.

### Challenge and evidence

- FHNW: [Argus, vehicle control system test device][argus]. Root-cause identification is highly challenging and must be quick and reliable. A hybrid deterministic and stochastic diagnosis and a digital twin including climate control are project objectives; the reported results cover fault localisation on the test device's digital inputs and outputs, not climate diagnosis. Funded by the BAV.
- SWI swissinfo.ch: [Extreme heat impacts train travel in Switzerland](https://www.swissinfo.ch/eng/climate-solutions/the-heat-is-also-affecting-rail-services/91646516). Heat-related air-conditioning faults, with trains replaced; one news item, no frequencies.
- Microsoft Learn: [automated ML](https://learn.microsoft.com/en-us/azure/machine-learning/concept-automated-ml?view=azureml-api-2), [Anomaly Detector](https://learn.microsoft.com/en-us/azure/ai-services/anomaly-detector/overview) (retirement), [Foundry Agent Service regions](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/limits-quotas-regions) and [function calling](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/function-calling). Capability only.
- An earlier telemetry investigation agent ([reuse](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#should-the-earlier-projects-become-demos)): its three stories, bounded tools, hard budget and numerical replay, adapted from a non-railway subject. It shows the workflow, not accuracy.

## Critique

- **Existing tools:** Suppliers and railways very likely have diagnostic tools, and Argus builds one for control electronics. The difference must be visible: evidence for and against, rules in code, abstention and replay.
- **Credibility:** Climate-control engineers will miss fault codes and refrigerant pressures and may spot unrealistic curves. No expert has reviewed the fixtures, and the demo says so in the selected language by its own acceptance criterion, as HUB-019 would require if confirmed. Held-out coverage shows calibration on synthetic data, not real accuracy.
- **Overlap:** Switch diagnostics ([idea 21](../workshops/2026-12-22-swiss-rail-discovery/envisioning.md#21-switch-diagnostics)) is the infrastructure counterpart, not in this batch. UC-001 also uses a tool-calling agent, but to replan during a line blockage.
- **Generic and overclaiming risk:** Without code-owned rules this is a chatbot over CSV files, and "points to equipment" can read like a diagnosis. Wording, schema and buttons keep it a working hypothesis.
- **Leakage:** If compressor state or power slipped into the features, the model would learn the fault it should reveal; tests check the allowlist.
- **Cost and season:** An always-on model endpoint adds idle cost. All cases are summer cooling.
- **Later extensions, not in scope:** the dictated workshop handover ([idea 7](../workshops/2026-12-22-swiss-rail-discovery/research.md#7-workshop-handover)) could take an accepted finding as input, and the local data boundary ([idea 25](../workshops/2026-12-22-swiss-rail-discovery/envisioning.md#25-data-stays-in-the-depot)) would keep data in the depot.

## Open questions

None for the demo. The seven summer cases use fictional CSV exports, not live feeds, fault codes or winter heating scenarios. Matching healthy runs and sister cars, the comfort flag and the handover to workshop planning are demo assumptions. Manuals are in German, work orders in German or French, and the interface and AI output support DE, FR, IT and EN.

Use labelled recordings for exact outcomes. Live investigations need cited evidence for any leaning and must abstain or hand over when evidence is missing or a limit is reached (12 agent tool calls, 6 model turns, 90 seconds). The engineer decides what to inspect. Authorised release and return to service stay off-screen.

[argus]: https://www.fhnw.ch/en/engineering-environment/research-services/research/projects/argus-vehicle-control-system-test-device-for-sbbs-flirt
[bls-ws]: https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/neue-werkstaetten/ausgangslage
[bls-sf]: https://www.bls.ch/de/unternehmen/drittkunden/instandhaltung-rollmaterial/schienenfahrzeuge
[reg]: https://www.bav.admin.ch/de/eisenbahn-fahrzeugregister
[zke]: https://www.bav.admin.ch/de/zugkontrolleinrichtungen
