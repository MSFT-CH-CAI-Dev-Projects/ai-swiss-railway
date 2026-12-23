---
applyTo: "use-cases/**"
---

# Use case specs

## One spec per use case

- Each use case exists once. Before creating a spec, run the duplicate check in the `new-use-case` skill against the catalog, every existing spec, and `backlog/`. The same idea often comes up in several workshops.
- If an idea is already covered, don't create a new spec. Add the workshop link to the existing spec's Implementation links. If the idea adds behavior the spec doesn't cover, update the spec directly while it isn't Implemented, or propose a change request issue once it is. If the idea is a requirement for every demo rather than a demo, add it to `docs/hub-requirements.md` with the `hub-requirement` skill.
- Create a new spec only when the audience, the workflow, or the AI contribution is substantially different from every existing spec. State in the new spec's Critique how it differs from the closest existing use case.

## Structure and content

- Base each new spec on `use-cases/_template.md` and keep its sections in order: Status, Perspectives, Priority, At a glance, Key terms, Actors and data, Workflow and value, Process flow, Inputs, processing, and outputs, Worked example, Demo scope, Synthetic data to prepare, Implementation links (with Process and rules, and Challenge and evidence), Critique, and Open questions. Name it `uc-NNN-short-name.md`, using the next free number from the catalog.
- Every spec must have a matching row in the `use-cases/README.md` catalog with the same ID, title, perspectives, priority, status, and the "In short" sentence taken from At a glance. Update the row whenever one of these changes.
- The priority (N/10) rates how strongly the use case would interest the audience in the hub profile: documented need where sources show it, otherwise plausibility and the value of showing the capability. Never rate implementation effort. Keep the Critique section current so known risks are addressed during implementation.
- Describe the current agreed scope only. Don't keep a history of changes in the spec. Until the status is Implemented, update the spec directly, including during the build with the user's agreement. After that, behavior changes need a change request issue, and their history lives in the issues and pull requests.
- **Status:**
  - **Draft:** being written or refined.
  - **Scoped:** passed the readiness check in the `implement-use-case` skill, with a sign-off by the user or, where delegated, by a review agent. Only that check moves a spec to Scoped.
  - **Implemented:** the demo is verified against every acceptance criterion and the Implementation links point to the code, the plan, and the parent issue.
  - **Retired:** no longer shown, with the date and reason. Retire a Draft or Scoped spec directly. An Implemented one is retired through a change request, which also removes it from the hub landing page.
- Don't repeat hub requirements (`docs/hub-requirements.md`) in a spec. Mention only use-case-specific deviations, for example a different default language, and agree them with the user.
- State the supported perspectives from `docs/hub-profile.md` in the spec and the catalog. For a use case with more than one, describe the audience, current workflow, value, scenario, and reviewing role for each perspective under a subheading named after it.
- At a glance is the executive summary of the spec. It must let a reader who has two minutes understand who has which problem, what we build, and what a person still decides, and it must match the rest of the spec. Its table has the rows Input, AI step, Output, Person decides, and What we build. If `docs/hub-profile.md` sets a local-language summary, add directly after it a `###` subsection "At a glance (local language)" with the same summary in that language, following the profile's spelling conventions, using the official local terms and natural wording, with the row labels translated. Keep both versions in sync, and use `###` so the `##` section order stays unchanged.
- Key terms lists every domain term in the hub's local languages, abbreviation, and name of a law, form, standard, institution, code, or tariff that the spec uses, as "English or plain name (local term, abbreviation)" with a one-line meaning. Check the whole spec, including diagrams, examples, and wireframes, and list a term even when the domain primer defines it too. Put the core terms first.
- Write for a software engineer who has never worked in the hub's industry. A reader must understand the use case from the spec alone: what goes in, what happens, what comes out, and who is involved. Link to the [domain primer](../../docs/domain-primer.md) for hub-wide terms when it exists, and explain use-case terms in Key terms. Spell out every abbreviation on first use.
- Make it concrete. Describe real documents (format, fields, who creates and reads them), show a short synthetic excerpt of the input and an example of the output, and walk one fictional case through the process end to end, plus one case where the AI finds nothing or a person must take over.
- Draw the flow. Show the process today and with the demo as a Mermaid diagram with the actors as lanes or participants, and mark which steps are fixed rules, AI, or a person. Use `erDiagram` or `classDiagram` when the documents and their relations aren't obvious. Mermaid diagrams must render: keep node text in quotes if it contains brackets, parentheses, or colons.
- Keep the conceptual data flow (inputs, steps, outputs) in the spec. Put detailed architecture, deployment, and SDK choices in `docs/`, and list candidate Azure building blocks in the spec only as candidates to confirm against current documentation.
- Describe the current process from sources and mark any step or friction point no source supports as an assumption. Never present invented figures, forms, or fields as real; label anything demo-specific, such as a checklist, as derived for the demo.
- Write from the user's point of view first: audience, current workflow, and value. Keep implementation details in technical docs and link to them from the Implementation links section.
- Acceptance criteria must be observable in the demo using synthetic inputs, and always cover source links, the visible perspective, and the selected language.
- For any necessary EU processing, mark the precise crossing in the flow and worked example. Require the translated, step-specific HUB-015 disclosure before transfer and in the result, and test that unapproved routes cannot run.
- List the synthetic cases the demo needs, so fixtures can be built before the code. Fixtures themselves go in `data/synthetic/uc-NNN/`.

## Sources and claims

- Back the spec with web sources: official sources from the hub profile's region for the process or legal basis, and evidence that the problem is real or that AI can help. If the hub profile's evidence policy allows envisioning and no source shows the need, cite sources for the process and the Azure capability, and state that the need is an assumption. Open every link before adding it, and don't cite anything you couldn't open.
- Say what each source shows and its limits, for example international, a preprint, or draft law. Don't present a source as proof of a measured benefit.
- Mark workflow problems that no source supports as assumptions that need validation with users. Don't invent domain claims, volumes, or savings.
