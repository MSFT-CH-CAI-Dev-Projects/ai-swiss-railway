# Workshop 1 · Where could AI help Swiss railways?

**English** · [Deutsch](README.de.md)

**22.12.2026 · Desk research, not operator interviews.** These are hypotheses, not customer requests, funded projects or approved use cases. Numbers are local to this workshop. Ideas 1–9 come from public evidence. Ideas 10–12 come from an earlier Microsoft Foundry prototype on line-blockage response, and idea 13 from an earlier voice consultation prototype. Both are checked against public evidence here. Ideas 14–25 adapt earlier projects for [envisioning](envisioning.md): each shows a current Azure capability in a plausible railway scenario, and its railway need is an assumption to discuss.

**Auf einen Blick.** Auf einer Bergstrecke meldet ein Alarm ein Hindernis. Ist es echt? Welche Züge und Dienste sind betroffen, und welcher Pikettrupp sollte ausrücken? Ein früherer Prototyp zeigt diesen Ablauf bereits durchgängig. Bei einer Streckensperre ändern sich zudem die Angaben zum Bahnersatz. Welche Meldungen stimmen noch? In der Werkstatt weicht ein Messwert ab. Liegt es an der Anlage oder am Sensor? Im Güterverkehr verspätet sich ein Zug. Welche Übergaben sind gefährdet? Und eine Geschäftsleitung bereitet einen Investitionsentscheid vor. Was steht wirklich im Dossier? Zwölf weitere Envisioning-Ideen reichen von Fundsachen über Weichendiagnose bis zum Gesprächstraining mit Avatar. Die KI schlägt vor und zeigt Belege und Unsicherheiten. Fachpersonen prüfen die Vorschläge und entscheiden.

## Where to start the conversation

| First conversations | Why this one | What would change our minds? |
| --- | --- | --- |
| **Line-blockage response** (already prototyped) | An alarm becomes an incident: check the image, then propose reroutes, replacement buses, crew reliefs and on-call crews, each approved by a person. Public sources describe natural-hazard closures of up to six days on an alpine line. | If existing dispatching tools already propose rule-checked alternatives, keep the visible approval pattern and narrow the demo to the alarm check and traveller notice. |
| **Passenger information during disruption** | A closure in Interlaken illustrates how hard it is to guide unfamiliar travellers. Show a changed fact invalidating a draft, not a new journey planner. | If templates already keep all channels in sync, focus on comprehension and accessibility, or stop. |
| **Rolling-stock fault investigation** | Swiss research explicitly identifies fault localisation as difficult. A technician comparing a faulty sensor with an equipment problem makes ML, evidence and uncertainty visible. | If technicians already get the same evidence in one place, ask which handover still loses context. |
| **Freight handover risk** | Only **47.2%** of monitored transalpine unaccompanied combined-transport trains arrived within 30 minutes of schedule in the second half of 2025. Who needs to know sooner? | If earlier warning cannot change a terminal or service desk action, a forecast adds little. |

Line-blockage response is the most mature: a working prototype already connects ideas 10–12 and can end with idea 1. The other three add direct Swiss evidence and contrasting techniques: text revisions, sensor evidence and forecasting. Freight has the strongest quantified problem but the least certain access to useful prediction inputs. For a passenger-only audience, substitute the replacement-bus capacity exercise. For a leadership audience, add idea 13: a second earlier prototype already discusses a fictional railway decision dossier.

## Discussion map

| # | Business question and supporting evidence | Possible contribution |
| --- | --- | --- |
| 1 | [Which notices are now wrong?](research.md#1-passenger-information) | Compare revisions and draft multilingual corrections |
| 2 | [Can a traveller still make an accessible transfer?](research.md#2-accessible-transfers) | Voice or text clarification and assisted handover |
| 3 | [Is the replacement bus likely to fill up?](research.md#3-replacement-bus-capacity) | Forecast demand ranges under changed conditions |
| 4 | [Which connections deserve a second look?](research.md#4-connections) | Estimate downstream uncertainty, not dispatch orders |
| 5 | [Which freight handovers are at risk?](research.md#5-freight-handovers) | Forecast missed cut-offs and explain changes |
| 6 | [Is it the equipment or the measurement?](research.md#6-rolling-stock-diagnostics) | Compare telemetry with reference runs and manuals |
| 7 | [What did the next shift miss?](research.md#7-workshop-handover) | Turn spoken notes into a reviewed maintenance handover |
| 8 | [Does a revised work plan conflict with depot access?](research.md#8-engineering-works) | Extract dates and run explicit conflict checks |
| 9 | [Which inspection photos are actually comparable?](research.md#9-alpine-assets) | Group repeat images and flag gaps for expert review |
| 10 | [Is that trackside alarm a real obstruction?](research.md#10-trackside-alarms) | Check the alert record against its snapshot and describe what the record misses |
| 11 | [Which trains and duties does a blockage break?](research.md#11-replanning-trains-and-crews) | Propose reroutes, replacement buses and crew reliefs that pass explicit rules |
| 12 | [Which on-call crew should go?](research.md#12-on-call-crews) | Match required skills, availability and travel time for a person to confirm |
| 13 | [What does the decision dossier really say?](research.md#13-decision-dossiers) | Discuss fictional documents by voice or text, with page references and an approved summary of one's own reasoning |

**Envisioning from earlier projects.** These ideas show current capabilities; whether a railway needs them is open.

| # | Business question | Possible contribution |
| --- | --- | --- |
| 14 | [Extra train, longer train or nothing after a large event?](envisioning.md#14-event-peaks) | Forecast demand ranges and check which options are feasible |
| 15 | [Do the consignment notes match the train?](envisioning.md#15-freight-documents-and-dangerous-goods) | Extract multilingual freight documents and check them with rules |
| 16 | [Is this found backpack the one reported missing?](envisioning.md#16-lost-property) | Match reports and photos with multimodal search |
| 17 | [What is this delay claim entitled to?](envisioning.md#17-delay-compensation) | Extract the claim, apply the fixed rules in code and draft a reply |
| 18 | [Which village loses its last evening connection?](envisioning.md#18-timetable-variants-and-reachability) | Estimate demand and compare reachability per timetable variant |
| 19 | [Which fallback procedure applies right now?](envisioning.md#19-fallback-procedures) | Retrieve the valid version and draft cited staff guidance |
| 20 | [When could a spare part run out?](envisioning.md#20-spare-parts) | Forecast consumption and delivery ranges |
| 21 | [Is the switch worn, iced or badly measured?](envisioning.md#21-switch-diagnostics) | Detect anomalies in motor-current curves and investigate them |
| 22 | [Are the damage photos of a wagon complete?](envisioning.md#22-wagon-damage-evidence) | Check required views with multimodal content extraction |
| 23 | [Can a new train attendant practise a hard conversation?](envisioning.md#23-customer-contact-training) | Real-time voice role-play with an optional avatar and cited feedback |
| 24 | [What makes a good day trip by train, boat and cable car?](envisioning.md#24-excursion-assistant) | A low-code assistant that calls a pro-code agent only when needed |
| 25 | [Can diagnostics stay in the depot?](envisioning.md#25-data-stays-in-the-depot) | Hybrid local and cloud agents with data boundaries enforced in code |

See [research and sources](research.md), [envisioning ideas](envisioning.md) and [reuse of earlier projects and Azure options](reuse.md#should-the-earlier-projects-become-demos). Any future example must be fabricated, disconnected from live operations and explicitly for human review.

**Next discussion:** Ask a practitioner to walk through one exception, the tools already in use, what they check manually, the cost of a false alarm and when an earlier answer would change their action. Select or drop ideas before creating [specs](../../use-cases/README.md). No business perspectives or implementation choices are fixed here.
