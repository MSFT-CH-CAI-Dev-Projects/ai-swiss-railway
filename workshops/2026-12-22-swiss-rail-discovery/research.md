# Swiss rail needs, evidence and alternatives

**English** · [Deutsch](research.de.md) · [Workshop index](README.md) · Sources opened on 22.12.2026. Public examples describe the industry, not relationships with any organisation. Operator reports explain a workflow or financial context; federal measurements describe specific populations; papers test methods. None establishes demand for a product or a return on investment. Ideas 10–13 started from earlier prototypes; their sections check whether public sources document the underlying problem.

Two pressures coexist. [SRF on the 2025 SBB results, 11.03.2026](https://www.srf.ch/news/schweiz/jahresmedienkonferenz-mehr-passagiere-sbb-muss-in-infrastruktur-investieren) reports over 1.4 million travellers a day, expected bottlenecks and rising operating, maintenance and energy costs. [BLS results, 17.04.2026](https://www.bls.ch/de/unternehmen/medien/ad-hoc-mitteilungen/2026/04-17-mm-geschaeftsbericht-2025) report about 73.4 million **train and bus** passengers in 2025, rising demand, improving punctuality and CHF 11.5 million less regional passenger compensation than in 2024. The figures cover different modes and periods. Neither supports a claim that Swiss passenger trains are generally late. Look instead at exceptions that are hard to explain or expensive to manage.

## 1. Passenger information

**Evidence.** [BLS on the Interlaken closure, 25.11.2026](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2026/026-streckensperre-interlaken) describes guiding thousands of visitors unfamiliar with local signs to replacement buses during eight weeks of works. [Swiss industry guidance, 2022 edition, pp. 10 and 14](https://www.oev-info.ch/sites/default/files/2024-11/v2_kom_im_ereignisfall_d_hauptdokument_aenderungsverzeichnis.pdf) explains why reliable forecasts may not exist initially and how updates add effects and recommendations. This is process background, not a current compliance checklist. [Reporting on an SBB terminology change, 04.06.2025](https://www.bluewin.ch/de/news/schweiz/bahnen-sprechen-ab-dem-4-juni-wieder-von-personenunfaellen-li.2724349) illustrates passenger confusion over a generic term. A technically consistent message can still be unclear.

**Hypothesis.** An editor may spend time finding stale wording across displays, announcements and app drafts. Use fictional versions of the [Swiss SIRI-SX event format](https://opentransportdata.swiss/en/cookbook/event-cookbook/siri-sx/), which already carries planned and unplanned updates. Code identifies changed fields; a language model highlights contradictions and drafts DE/FR/IT/EN variants with source fields. The editor controls wording and publication. This is also the natural last step of the line-blockage story (ideas 10–12), where the earlier prototype ended with a traveller notice.

**Try it.** A bus stop moves from bay B to D. One translation still says B; the reopening time remains unknown. Compare against a fixed template on stale claims caught, invented times and reviewer edits. If only a field substitution is needed, keep the template.

## 2. Accessible transfers

**Evidence.** [BLS accessible travel guidance](https://www.bls.ch/de/fahren/fahrgastinformation/barrierefrei-reisen) distinguishes independent boarding, staff assistance and shuttles with different notice periods. It already directs passengers to the timetable and contact centre. The [Swiss event feed documentation](https://opentransportdata.swiss/en/cookbook/event-cookbook/siri-sx/) includes lift faults. Neither establishes that the contact centre is overloaded.

**Hypothesis.** A service adviser could use a voice or text rehearsal that notices when a journey relies on unavailable access. Use a fictional transfer, outdated lift status and a request for a step-free route. A rules check compares times and status freshness; the assistant reads back the destination and prepares a handover with unanswered questions. No diagnosis, personal details or booking.

**Challenge.** Compare with the timetable and a short decision tree. Count unsupported assurances and missing handover fields, especially when the caller corrects a station name. An adviser verifies arrangements. Test as a variation of idea 1 before treating it as a separate product.

## 3. Replacement-bus capacity

**Evidence.** The [Swiss occupancy forecast documentation](https://opentransportdata.swiss/de/cookbook/realtime-prediction-cookbook/belegungsprognose/) describes existing SBB forecasts by section and class covering BLS and other railways. [Netzwoche, 06.11.2026](https://www.netzwoche.ch/news/2026-11-06/sbb-wollen-zugauslastung-mit-ki-in-echtzeit-erfassen) reports a passenger-counting trial, not a confirmed rollout. Neither is evidence that rail load categories equal demand for buses.

**Hypothesis.** A planner needs an estimate of how many people could be left waiting when two arrivals coincide. Generate aggregate boarding counts, transfer shares and bus capacities. Forecast demand per interval, then use arithmetic to compare available seats with a range of possible demand. Show how an unusually busy arrival changes that range. No cameras or individual movements.

**Challenge.** Compare to the same weekday and time last week. Backtest in time order on normal and exceptional days separately; measure passenger-count error and how often the uncertainty band contains the outcome. Ask whether spare capacity could actually be arranged at that horizon.

## 4. Connections

**Evidence.** [Spanninger et al., Mathematics, 2023, pp. 12 and 20](https://mdpi-res.com/d_attachment/mathematics/mathematics-11-00839/article_deploy/mathematics-11-00839.pdf) study more than 1.3 million delay observations on the Zürich–Chur corridor with a Markov model. [Research on Swiss delay propagation, preprint revised August 2026](https://arxiv.org/abs/2510.05143v2) discusses network effects and methodological pitfalls. Predicting the next delay is not equivalent to knowing which passengers will miss a connection.

**Hypothesis.** A journey information specialist could compare a fictional inbound arrival distribution with a transfer walk time and an onward departure. Highlight links most sensitive to the next update and show why. Never recommend holding, rerouting or dispatching trains.

**Challenge.** Compare with carrying the current delay forward. Among transfers estimated at roughly 30% risk, how often is the transfer window actually missed in replay? Separate unavailable forecasts from low risk. Drop the idea if the existing planner already answers the same question with comparable uncertainty.

## 5. Freight handovers

**Evidence.** The [Federal Office of Transport (BAV), second half of 2025, p. 13](https://www.bav.admin.ch/dam/de/sd-web/UUtF2-g4E5q3/2-semesterbericht-2025-aqgv.pdf) puts punctuality at **47.2%** using a 0–30 minute delay window; **18.0%** arrived more than 12 hours late. These are operator-reported figures for transalpine **unaccompanied combined transport**, not all freight or any single railway. [BLS's 2025 results](https://www.bls.ch/de/unternehmen/medien/ad-hoc-mitteilungen/2026/04-17-mm-geschaeftsbericht-2025) link European works, cancellations and reduced punctuality to extra costs and lost revenue, alongside other financial factors.

**Hypothesis.** A freight service desk needs to decide which terminal to contact first. Replay invented milestone times, service updates and terminal cut-offs. Estimate arrival ranges, flag likely misses and draft an update distinguishing the last confirmed event from the estimate. A person confirms the contact and any commitment. No bookings or route changes.

**Challenge.** Compare with a fixed lateness threshold on warning time, missed cut-offs and false alarms. Inject a missing cross-border update and a cancellation; neither is an on-time arrival. Ask whether milestones and cut-offs are visible soon enough. The federal aggregate cannot train or validate this model.

## 6. Rolling-stock diagnostics

**Evidence.** [FHNW's Argus project for SBB](https://www.fhnw.ch/en/engineering-environment/research-services/research/projects/argus-vehicle-control-system-test-device-for-sbbs-flirt) identifies time-critical fault localisation and describes simulation and hybrid diagnostics. [BLS's workshop overview](https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/neue-werkstaetten/ausgangslage) identifies heating and air conditioning among workshop tasks. The latter is historical project context, not a current fleet failure rate.

**Hypothesis.** A technician comparing climate-control test runs could use a second view of the evidence. Replay fictional temperature, power and sensor-quality traces. Compare matched operating conditions; calculate deviations with code. A model can rank similar examples and summarise evidence for and against a fault. Let the technician open the chart interval and the relevant synthetic manual revision. The earlier prototype planned a track-sensor variant of the same evidence pattern, fed from a data platform.

**Challenge.** Compare with a fixed threshold on correlated drift, isolated sensor bias and missing measurements. Measure false alarms, evidence mismatches and appropriate abstention. A technician investigates; the assistant never certifies a cause, prescribes a repair or releases a vehicle. The [BAV description of existing train monitoring](https://www.bav.admin.ch/it/dispositivi-di-monitoraggio-dei-treni) is a reason to stay away from live alarms, not an invitation to replace them.

## 7. Workshop handover

**Evidence.** [ETH Zürich's IARMO account, 30.06.2025](https://csfm.ethz.ch/weiter-reichen/aktuelles/2025/06/interaktive-ai-und-ar-anwenderunterstuetzung.html) describes increasing procedural complexity and assisted maintenance trials with SBB. It tests augmented reality, not dictation. [BAV's regional quality report for 2025, p. 11](https://www.bav.admin.ch/dam/de/sd-web/EumtSAzzCpCw/qms_rpv_bericht_bav_2025.pdf) identifies onboard information as an improvement area: 12 transport companies scored inadequately across the **bus and train** sample. That does not identify the companies or establish a maintenance cause.

**Hypothesis.** A workshop lead could review a structured note about an intermittent passenger display. Turn a fictional spoken account into observations, completed checks and open questions. Align each statement to the transcript or an approved document. Read back identifiers, preserve negations and show corrections before review.

**Challenge.** Compare with a short form. Try “display checked, audio **not** checked” followed by a correction. Count reversed meanings, missing facts and review time. Never mark work complete, assess an employee or update a real work order. Could be the final step of idea 6.

## 8. Engineering works

**Evidence.** In the [Interlaken project account, section “Bauen in Etappen”](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2026/026-streckensperre-interlaken), a closure also cut off workshop access. The work had to allow vehicle movements on specific days between stages. This is a documented dependency, not evidence of a planning error.

**Hypothesis.** A works coordinator could check revised documents for lost commitments. Extract windows and exceptions from a fictional PDF and spreadsheet, with page and cell references. Deterministic interval checks expose clashes. A planner resolves discrepancies; the tool neither sets possession limits nor authorises access.

**Challenge.** Compare with a calendar overlap check. Move an exception across midnight, withdraw a revision, then remove its end time. Measure conflicts missed and unnecessary escalations. If all inputs are already structured, skip the language model.

## 9. Alpine assets

**Evidence.** [BLS on alpine protective structures](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2025/019-trockenmauern-faldumalp) describes specialists jointly inspecting and planning work on ageing avalanche protection walls. It does not establish a photo backlog or that visual change predicts failure.

**Hypothesis.** An asset specialist might spend less time finding comparable views across inspection rounds. Use synthetic renders of a fictional wall and invented notes. Filter by asset and viewpoint, rank similar images and flag occlusion or missing coverage. Show “not comparable” when lighting or snow obscures the scene.

**Challenge.** Compare with a simple asset-ID lookup on correct pair retrieval and false matches. Ask whether repeat views exist at all. No hazard scores, safety clearance, warnings or decisions on line closures. This is the most exploratory idea; synthetic image performance would not establish field reliability.

## 10. Trackside alarms

**Evidence.** [BLS on natural hazards on the Lötschberg mountain line, customer magazine 2018](https://www.bls.ch/de/dienstleistungen/waehrend-der-reise/kundenmagazin-2018-4/fokus-naturgefahren) counts 77 natural events in the line's history: protective structures held back 38, and 16 damaged the track, closing it for up to six days. When rock hits a protective net, a wire breaks, raising an alarm and cutting traction power; trains then proceed with caution until the cause is clarified. The article notes that most such alarms come from small stones or from false alarms caused by short circuits, and that radar with alarms monitors three hazard zones. It is an archived article about protective systems, not cameras. [BLS on its forest team, 20.08.2025](https://www.bls.ch/de/bls-inside/reisen-und-freizeit/2025/016-wegbereiter-suedrampe) describes an eight-person team whose main job is securing the track against natural hazards.

**Hypothesis.** When an alarm fires, a traffic controller wants to know quickly what it probably is and who needs to look. A fictional edge detector sends an alert record with one snapshot; raw video stays on the device. A vision-capable model compares record and image, and describes what the record alone does not say, for example that a fallen tree appears to touch the overhead line, with its confidence and what it cannot see. A person decides on closure; field staff confirm the cause on site.

**Challenge.** Compare with the edge detector alone on generated normal and obstructed frames, including night, snow, rain and partial occlusion. Measure confirmed false alarms, missed obstructions and “cannot tell” answers. Never close, reopen or clear a line, and never replace protective alarms or train monitoring. No real cameras, and no people in the images.

## 11. Replanning trains and crews

**Evidence.** [BLS on the Lötschberg base tunnel](https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/neat) states that the tunnel is used to its capacity limit and has two usable tubes on only about a third of its length; freight no longer needs the mountain line. When one route closes, the alternative is scarce, not free. The [BLS natural-hazard article](https://www.bls.ch/de/dienstleistungen/waehrend-der-reise/kundenmagazin-2018-4/fokus-naturgefahren) documents closures of up to six days. [Trepat Borecka, ETH Zürich doctoral thesis, 2026](https://www.research-collection.ethz.ch/items/25cbdd70-becc-45e8-a937-9e8fd684284e) reviews timetable, rolling-stock and crew rescheduling methods and notes machine learning complementing classical optimisation. None of these sources describes how a specific railway replans today.

**Hypothesis.** A dispatcher and a crew planner want a first draft they can trust. For a fictional blocked segment, code finds the conflicting trains. A planning agent proposes reroutes via the alternative route, replacement buses and freight paths, then crew reliefs; every relief passes explicit rest-time and qualification checks, and duties without a valid relief stay open. Each change appears as a before → after card with accept and reject. A person can reject one and ask for a rule-checked alternative. Nothing is applied without approval.

**Challenge.** Compare with a rule-only solver and the planner's manual approach. Required: zero rule violations in proposals and every unresolved item visible. Measure time to an approvable plan and how often the planner rejects a change. Ask what today's dispatching systems already propose; the language model may best explain and assemble options from an optimiser rather than generate the plan itself. No real timetables or rosters; fictional staff only.

## 12. On-call crews

**Evidence.** The [BLS natural-hazard article](https://www.bls.ch/de/dienstleistungen/waehrend-der-reise/kundenmagazin-2018-4/fokus-naturgefahren) describes teams who check and maintain about 700 protective structures on the north side of the line and almost 1,000 on the south side. [Azure Maps routing](https://learn.microsoft.com/en-us/azure/azure-maps/how-to-use-best-practices-for-routing) calculates travel times to several destinations in one request. No source shows that choosing an on-call crew is slow or error-prone today; treat that as an assumption.

**Hypothesis.** An on-call coordinator needs crews covering every skill the incident requires, for example track clearance and overhead-line work, not simply the nearest team. Map the findings of idea 10 to required skills, exclude unavailable crews, compare travel times and show the reason for each suggestion. The coordinator contacts the crews.

**Challenge.** Compare with a list sorted by distance: does skill matching change the choice in realistic cases? Include a case where no available crew has a required skill. Never alert crews automatically or track real staff locations; use fictional bases only. Could be one step of idea 11 rather than a separate demo.

## 13. Decision dossiers

**Evidence.** The [ETH Zürich expert report Verkehr '45 for the federal transport department, 15.09.2025, PDF pp. 4 and 17](https://www.uvek.admin.ch/dam/de/sd-web/otbleRCrlLBm/20251009%2520ETH%2520Z%25C3%25BCrich%2520Verkehr45%2520Gutachten%2520DE.pdf) prioritised about 500 road, rail and agglomeration projects worth CHF 112.7 billion, grouped into 226 positions. For the 2035 rail service concept, it records CHF 14 billion of additional funding needs after planning assumptions were revised and approved projects became more expensive. [SRF on the 2025 SBB results](https://www.srf.ch/news/schweiz/jahresmedienkonferenz-mehr-passagiere-sbb-muss-in-infrastruktur-investieren) mentions rising maintenance costs. This is federal infrastructure planning, not a railway board. It shows that rail decisions weigh competing options, revised assumptions and contested trade-offs. It does not show that decision-makers lack time or tools.

**Hypothesis.** A member of a fictional railway's management committee prepares for a decision such as “predictive maintenance: full programme or staged pilot?”. Six fictional documents are the only source: decision paper, finances, operations, risks, staff and a counter-position. By voice or text, the person asks questions, tests a view and hears the counter-arguments. Every answer cites document and page. The assistant refuses to fill gaps with outside knowledge or to recommend an option. At the end it drafts a summary of the person's own reasoning, which they correct and explicitly approve. An earlier voice consultation prototype already does this with fictional Swiss railway documents. Its topic connects to idea 6: results from a diagnostics pilot are exactly what such a decision would weigh.

**Challenge.** Compare with reading the dossier and with a general-purpose assistant over the same files, such as Microsoft 365 Copilot. Measure unsupported claims, missed counter-arguments, steering towards one option and whether the approved summary matches what the person said. Never decide, vote or rank options, and never record the views of named people; no real board papers. If the general-purpose assistant already gives cited answers, keep only what is different: neutrality, strict evidence and explicit approval.
