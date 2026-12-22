# Use case catalog

Each use case has one canonical specification named `uc-NNN-short-name.md`, created from the [template](_template.md). Keep the ID stable if the title changes. Priority rates out of 10 how strongly the hub's audience would care: documented need where sources show it, otherwise plausibility and showcase value. Each spec's Critique section lists risks to watch for during implementation.

**How to read a spec.** Each spec starts with At a glance, an executive summary of the input, the AI step, the output, who decides, and what we build, in English and, if the hub profile sets one, a local language. It then explains its terms, actors, and documents, draws the process today and with the demo, and ends with a worked example, the synthetic data to prepare, the sources, and the critique. New to the industry? Read the [domain primer](../docs/domain-primer.md) first. The "In short" column repeats the At a glance idea in one sentence. Perspectives come from the [hub profile](../docs/hub-profile.md).

Describe the current agreed scope in the spec. Link to technical docs and source code instead of duplicating implementation details. Until a use case is Implemented, change its spec directly. After that, changes go through change request issues. The [implementation plans](../docs/implementation/README.md) describe how each demo is built, and the [hub requirements](../docs/hub-requirements.md) apply to every demo.

**Status:** Draft (being written), Scoped (passed the readiness check), Implemented (demo built and verified), or Retired.

| ID | Use case | In short | Perspectives | Priority | Status |
| --- | --- | --- | --- | --- | --- |
| UC-001 | [Line-blockage response](uc-001-line-blockage-response.md) | A trackside alarm closes a mountain line. AI checks the detector snapshot, then proposes rule-checked reroutes, replacement buses, driver reliefs and on-call crews, and people approve every step. | Infrastructure and Transport | 9/10 | Draft |
| UC-002 | [Passenger information during disruption](uc-002-disruption-passenger-information.md) | When disruption facts change, AI finds stale or unsupported claims in station, announcement and app texts in four languages and proposes corrections. An editor approves before anything is published. | Transport | 8/10 | Draft |
| UC-003 | [Rolling-stock fault investigation](uc-003-rolling-stock-fault-investigation.md) | Is a too-warm car caused by the climate-control equipment or by its sensor? Machine learning and an investigation agent gather checked evidence for both, or say «cannot tell», and the engineer decides what to inspect. | Transport | 7/10 | Draft |
| UC-004 | [Freight document and dangerous-goods check](uc-004-freight-documents-dangerous-goods.md) | Multilingual consignment notes and the wagon list of a cross-border freight train are read and compared by fixed rules, with each finding linked to its box. A dispatcher decides and sends any question to the sender. | Transport | 6/10 | Draft |
| UC-005 | [Decision dossier consultation](uc-005-decision-dossier-consultation.md) | A management committee member questions a fictional decision dossier by text or voice. Every answer cites document and page, the AI never recommends an option, and the person confirms a note of their own views. | Infrastructure | 7/10 | Draft |

The first five specs come from [Workshop 1](../workshops/2026-12-22-swiss-rail-discovery/README.md) (ideas 1, 6, 10–13 and 15). Its other ideas remain candidates for a later batch.
