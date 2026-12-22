# What to reuse, what to leave behind

[Workshop index](README.md) · [Evidence for ideas 1–9](research.md)

This is a design comparison, not a code migration or runtime evaluation. Four existing prototypes were reviewed through their documentation, component structure and selected test cases. A fifth project was an empty hub template. The table deliberately omits project names, locations, implementation details tied to an organisation and all source material. Reuse the patterns, not the repositories.

| Pattern already demonstrated | Fit | Keep | Simplify or replace |
| --- | --- | --- | --- |
| Staged rail disruption simulation with visible handovers | **High: 1, 8.** Partial: 9. | Replay one event; reveal what changed and which source each role saw. Preserve a trace of the evidence passed between steps. | Start with one approved event and one editor. Remove autonomous command, staff allocation and dispatch. No real map or incident. Image comparison is a different task from hazard detection. |
| Engineering investigation with synchronised plots, tool results and evidence review | **High: 6.** Partial: 3, 4, 5. | Baseline versus observed plots, selectable time window, deterministic calculations, missing-data case and independent numerical replay. | Replace the physical model with a fictional climate-control test bench. Reuse the explanation pattern, not the anomaly model, for forecasts; these need new targets and validation. |
| Multilingual voice service desk with controlled tools | **High: 2.** Partial: 7. | Interruption, corrected identifiers, read-back, approved knowledge only and a structured human handover. | Use the same fictional facts as the text view. Replace account lookups and write actions with read-only queries. Start without an avatar. Test station names, code switching and noisy audio separately. |
| Spoken document consultation with versioned review | **High: 7, 8.** Partial: 1, 6. | Evidence by document, page and revision; explicit correction before approval; stale edits invalidate review. | Replace external repositories and exports with synthetic documents. Use one review surface for dictated notes and extracted facts, not a second voice application. |

**Where the prior work stops.** No reviewed prototype establishes a calibrated rail demand model, a freight arrival predictor or an inspection image benchmark. A convincing simulation would illustrate a method, not validate an operational model. Review ownership and licences separately before any future code reuse.

## Two ways to tell the story

1. **Passenger service:** A fictional closure changes the departure bay. Show the outdated draft, change the language, then introduce a lift outage. A spoken question exposes the missing accessibility confirmation. A person reviews the handover instead of the system promising a connection. Ideas 1 and 2 can share one event. Idea 3 is an optional planning conversation, not another autonomous agent.
2. **Engineering:** Replay two similar-looking temperature excursions. Only one has corroborating power measurements. Remove that signal and ask what can still be claimed. Dictate a corrected handover; the reviewer sees the changed field and its evidence. Ideas 6 and 7 can share one test run.

For a business audience, start with the decision and what changed. For engineers, reveal the source revision, calculations and rejected alternatives. For data scientists, show the baseline and a failure case. A visual theme must not change the evidence, user permissions or review role.

## Candidate Azure capabilities

These are options, not a stack decision. The Microsoft Learn links were checked on 22.12.2026 for capability, not regional availability, cost or language quality.

| Question | Option | What stays outside the model |
| --- | --- | --- |
| What changed in text or documents? (1, 7, 8) | [Azure Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/overview?view=doc-intel-4.0.0) for scans; [Azure OpenAI structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs) for drafts with evidence references. | Parse structured inputs directly. Check field values, dates, version precedence and overlaps in code. A valid schema does not guarantee a true claim. |
| Which approved reference supports this? (1, 2, 6, 7) | [Azure AI Search hybrid retrieval](https://learn.microsoft.com/en-us/azure/search/hybrid-search-overview) combines exact terms with semantic similarity. | Filter by valid revision and asset. A tiny document set may need only a lookup table. Never cite a passage the reviewer cannot open. |
| Could a conversation reduce effort? (2, 7) | [Voice Live API](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live) for interactive speech, with equivalent text interaction. | No real calls or retained personal recordings. Confirm critical fields, show the transcript and route unresolved questions to a person. |
| What could happen next? (3, 4, 5) | [Azure Machine Learning forecasting](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-auto-train-forecast?view=azureml-api-2) for regular demand series; separately evaluate custom event-time models for irregular milestones. | Use only information available at prediction time. Hold back later periods; measure uncertainty and false alarms. A language model explains estimates, never invents them. |
| What looks different? (6, 9) | Compare a simple statistical or metadata baseline with a custom model evaluated in Azure Machine Learning. | Show the original interval or image pair. Reject incompatible inputs and distinguish missing measurements from normal readings. |

An honest result can be “a template, lookup or calendar check is enough”. Compare against that simpler alternative before proposing AI.
