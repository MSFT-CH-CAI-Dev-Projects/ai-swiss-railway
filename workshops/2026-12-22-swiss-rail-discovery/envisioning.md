# Ideas 14–25: envisioning from earlier projects

**English** · [Deutsch](envisioning.de.md) · [Workshop index](README.md) · [Evidence for ideas 1–13](research.md) · [Reuse and Azure options](reuse.md)

This hub is for envisioning. An idea belongs here if it is a plausible railway scenario and shows a current Azure AI or machine learning capability, even when no public source proves that a railway needs it. Each idea states its basis, so an assumption is never presented as a known need:

- **Public evidence:** a public source documents the problem or process (ideas 1–9).
- **Prototype:** an earlier prototype already demonstrates the pattern, and public sources describe the problem (ideas 10–13).
- **Envisioning:** adapted from an earlier project; the railway need is an assumption to discuss (ideas 14–25).

Ideas 14–23 adapt the public [Swiss postal services hub workshop](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md). Its voice-handoff idea is already covered by idea 2. Ideas 24 and 25 come from options in the earlier line-blockage and telemetry prototypes. All data is fictional, and a person reviews every result.

## 14. Event peaks

**Basis:** Envisioning, adapted from [postal idea 1, peak-day recovery](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#1-peak-day-recovery). A fictional large event ends at 22:00. Add a train, lengthen one, or do nothing?

- **Input:** synthetic counts from past events, event calendar, weather, spare rolling stock, free paths and available crews.
- **Processing:** Azure Machine Learning forecasts a demand range per departure. A constraint check tests which options are feasible. A language model explains the result but never generates the plan. Then remove a spare train set: the favoured option disappears.
- **Output:** options with the expected range of passengers left behind, and the reason each infeasible option fails.
- **Shows:** forecasting with uncertainty, combined with optimisation. A marshalling-yard variant after late freight trains would use the same pattern.
- **Limits:** no dispatch or train orders. Ask which lever is still available at that lead time.

## 15. Freight documents and dangerous goods

**Basis:** Envisioning, adapted from [postal idea 2, import clarification](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#2-import-clarification). A fictional international freight train arrives with consignment notes in German, French and Italian. One note names a wagon that is not on the wagon list, and one hazard number does not match the stated class.

- **Input:** scanned fictional consignment notes, wagon list and dangerous-goods declaration.
- **Processing:** Azure Content Understanding or Document Intelligence extracts fields with page locations. Code checks wagon numbers, weights and hazard codes against a fictional reference table. A model drafts a clarification question in the selected language.
- **Output:** highlighted discrepancies with their source locations, a draft question, and a clean case where nothing is flagged.
- **Shows:** grounded multilingual document extraction with deterministic checks.
- **Limits:** no train acceptance, safety release or dangerous-goods classification. A specialist decides.

## 16. Lost property

**Basis:** Envisioning, adapted from [postal idea 3, missing parcel enquiry](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#3-missing-parcel-enquiry). A traveller reports a blue backpack left on a fictional evening train. The office holds hundreds of found items.

- **Input:** a loss report by text, voice or photo in any hub language; a synthetic catalogue of found items with photos, place and time.
- **Processing:** a vision model describes the item photos. [Vector search in Azure AI Search](https://learn.microsoft.com/en-us/azure/search/vector-search-overview) finds similar items, and rules filter by date, line and place. The model names what matches and what contradicts, for example colour or brand.
- **Output:** ranked candidates with reasons. Staff confirm ownership and contact the traveller.
- **Shows:** multimodal, multilingual search.
- **Limits:** no automatic release of items and no real personal data.

## 17. Delay compensation

**Basis:** Envisioning on a documented process, adapted from postal idea 3. [Alliance SwissPass on passenger rights](https://www.allianceswisspass.ch/de/informationen-ov-nutzende/Fahrgastrechte) grants 25% of the ticket price from 60 minutes' delay at the destination and 50% from 120 minutes, with no payment below CHF 5. Travel pass holders receive the day value, capped at 10% of the pass value. The source does not show how many claims need manual handling.

- **Input:** a free-text claim with an attachment, fictional ticket data, and journey and delay records.
- **Processing:** a model extracts the claimed journey with [structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). Code reconstructs the delay at the destination and applies the fixed rules. A claim of two hours against records showing 55 minutes is flagged, not decided.
- **Output:** a proposed outcome with the rule and records behind it, and a draft reply in the customer's language.
- **Shows:** language understanding combined with deterministic rules.
- **Limits:** code, not the model, computes amounts. No automatic payment or rejection.

## 18. Timetable variants and reachability

**Basis:** Envisioning, adapted from [postal idea 4, network access](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#4-network-access). A regional planner compares two fictional timetable variants for a valley line; one thins out the evening service.

- **Input:** fictional timetable variants, demand by village and hour, and a travel-time network.
- **Processing:** Azure Machine Learning estimates demand by hour. Deterministic travel-time calculations show reachability per village, with sensitivity to the assumptions.
- **Output:** a map and table showing a village that loses its last connection while the average improves.
- **Shows:** demand estimation with geospatial calculation.
- **Limits:** no recommendation to cut service. Show uncertainty rather than ranking villages.

## 19. Fallback procedures

**Basis:** Envisioning, adapted from [postal idea 5, shipping service interruption](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#5-shipping-service-interruption). A fictional ticket-sales system fails during the morning peak, and its status changes while staff guidance is being drafted.

- **Input:** versioned fictional fallback procedures and incident status updates.
- **Processing:** Azure AI Search retrieves the valid version, and rules filter what applies. A model drafts staff guidance with citations. A stale or conflicting procedure blocks the draft.
- **Output:** short guidance in four languages that becomes invalid when the status changes.
- **Shows:** version-aware retrieval and grounded drafting.
- **Limits:** commercial and IT fallbacks only, never operating or safety regulations. No automatic publication.

## 20. Spare parts

**Basis:** Envisioning, adapted from [postal idea 6, fleet supply risk](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#6-fleet-supply-risk). A door-drive part for a fictional fleet has a long lead time, and a supplier batch is late.

- **Input:** synthetic consumption history, fleet mileage, maintenance plan and supplier delivery history.
- **Processing:** Azure Machine Learning forecasts consumption and delivery ranges. Rules check compatibility and minimum stock. A model explains the drivers.
- **Output:** the window in which stock could run out, with options for the planner.
- **Shows:** forecasting with uncertainty and explanation.
- **Limits:** no automatic purchasing or vehicle release. Ask whether an earlier warning changes any sourcing option.

## 21. Switch diagnostics

**Basis:** Envisioning, adapted from [postal idea 7, sorter investigation](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#7-sorter-investigation) and the earlier telemetry investigation agent. Each morning, a fictional switch motor needs longer to move. Is it wear, ice or the sensor?

- **Input:** synthetic motor-current curves per movement, temperature and maintenance notes.
- **Processing:** Azure Machine Learning compares curve shapes at similar temperatures and against recent history. An agent with bounded tools links the anomaly to notes and weather. In one case frost explains it; in another a missing sensor prevents a conclusion.
- **Output:** a finding with curves, evidence or “cannot tell”.
- **Shows:** time-series anomaly detection with an agentic investigation, the infrastructure counterpart of idea 6.
- **Limits:** no maintenance release or safety assessment. A technician decides.

## 22. Wagon damage evidence

**Basis:** Envisioning, adapted from [postal idea 8, damage evidence](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#8-damage-evidence). At a fictional handover between two freight operators, an inspector photographs a dented wagon.

- **Input:** photos and a short report.
- **Processing:** [Azure Content Understanding](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/overview) assigns photos to the required views, such as each side, the bogies and the labels. It flags blurred or missing views and drafts a request for them.
- **Output:** a completeness check and a draft follow-up.
- **Shows:** multimodal content extraction. Fits the freight story with ideas 5 and 15.
- **Limits:** no liability, damage cause or roadworthiness judgement.

## 23. Customer-contact training

**Basis:** Envisioning, adapted from [postal idea 10, partner practice](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.md#10-partner-practice) and the avatar work in the earlier voice projects. A new train attendant practises, in French, a conversation with an upset traveller during a disruption.

- **Input:** a fictional scenario, the current procedure and the trainee's speech.
- **Processing:** Voice Live plays the traveller, optionally as a [text to speech avatar](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/text-to-speech-avatar/what-is-text-to-speech-avatar). Azure AI Search supplies the procedure. Afterwards, the model quotes the dialogue next to the procedure steps.
- **Output:** feedback that the trainer can reject.
- **Shows:** real-time speech-to-speech with an avatar and grounded feedback.
- **Limits:** no scoring, profiling or personnel decisions about employees.

## 24. Excursion assistant

**Basis:** Envisioning, from a candidate in the earlier line-blockage plan. A visitor asks in English for a day trip with train, boat and cable car from a fictional town, travelling with a dog.

- **Input:** the question, plus fictional timetables, offers and travel rules.
- **Processing:** a [Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/fundamentals-what-is-copilot-studio) agent answers from approved knowledge. It calls a Foundry agent only for a complex planning step.
- **Output:** a suggested itinerary with sources and price notes.
- **Shows:** choosing the right tool. A low-code assistant can be enough, and the two platforms work together.
- **Limits:** no booking, payment or real timetables.

## 25. Data stays in the depot

**Basis:** Envisioning, from the optional hybrid branch of the earlier telemetry investigation agent. Detailed vehicle diagnostics must not leave a fictional depot network, yet a cloud investigator needs a bounded check.

- **Input:** restricted synthetic raw data on a machine labelled “simulated on-premises”, and cloud-approved summaries.
- **Processing:** a local agent using [Foundry Local](https://learn.microsoft.com/en-us/azure/foundry-local/what-is-foundry-local) runs numerical tools and returns only a schema-checked evidence package. The cloud agent combines it with fleet history.
- **Output:** a finding that shows which data was withheld and why.
- **Shows:** hybrid edge and cloud agents, with data boundaries enforced in code rather than in a prompt. Extends ideas 6 and 10.
- **Limits:** an Azure virtual machine only demonstrates the pattern. It proves no physical residency or compliance.
