---
name: new-use-case
description: Scope and add a new demo use case to this AI demo hub, after checking that it isn't already covered. Use when the user proposes a new demo idea, wants to turn a workshop idea into a use case, or asks to add a use case to the catalog.
---

# Add a new use case

## 1. Check for duplicates

Each use case exists once, even if several workshops raise it. Before writing anything:

1. Read `use-cases/README.md`, every existing `uc-NNN-*.md` spec in full (not only the titles), and `backlog/`.
2. Compare the idea with each spec on three points: the audience, the workflow step it supports, and the AI contribution. Titles and keywords are not enough. For example, "voice agent" can mean inbound calls or staff dictation.
3. Classify the idea:
   - **Duplicate:** an existing spec already covers it. Add the workshop link to that spec's Implementation links and stop.
   - **Extension:** an existing spec covers the core, but the idea adds behavior, for example a new scenario or perspective. Don't create a new spec. If the existing use case isn't Implemented yet, add the behavior to its spec directly. If it is already Scoped, also tell the user that the readiness check and any implementation plan must be revisited with the `implement-use-case` skill. If it is Implemented, propose a change request with the `change-request` skill. Add the workshop link either way.
   - **Hub-wide:** the idea is a requirement for every demo or for the hub itself, such as a language, design, or sign-in rule, rather than a demo. Add it with the `hub-requirement` skill and stop.
   - **New:** the audience, workflow, or AI contribution is substantially different from every spec. Continue below.
   - **For later:** the user wants to keep it but not now. Add it to `backlog/` and stop.
4. Show the user the classification with a one-line reason per idea and the closest existing spec. Wait for confirmation before creating specs, change requests, or hub requirements.

## 2. Gather context and clarify

- If the idea came from a workshop, read the relevant `workshops/YYYY-MM-DD-topic/` folder.
- Every section of `use-cases/_template.md` must be answerable. Ask the user about anything you can't reasonably infer, especially the supported perspectives from `docs/hub-profile.md`, the audience and current workflow for each perspective, the pain point, the expected benefit, the demo scenario, and what a person must still verify. Don't invent domain claims or measured benefits.
- The spec must also let an engineer who has never worked in the hub's industry understand the use case. Before writing, be able to say who the actors are, which real documents or data go in and what they look like, what happens step by step, and what comes out. If you can't, research the real process first (step 3) or ask the user.

## 3. Research sources

- Find official sources from the hub profile's region (see its preferred official sources) for the process or legal basis, and evidence that the problem is real or that AI can help. If the hub profile's evidence policy allows envisioning and no source shows the need, keep the idea, cite the process and the Azure capability, and mark the need as an assumption. For several use cases, research them in parallel with one research agent each.
- Research the real process, not only the law: which documents, forms, data formats, standards, and systems exist, and who exchanges what with whom. Use this to write the actors, the documents and data, the process flow, and the input excerpt.
- Open every URL before citing it. Note each source's limits, for example international, a preprint, or draft law.

## 4. Write the spec

1. Copy `use-cases/_template.md` to `use-cases/uc-NNN-short-name.md` using the next free number. Keep every section in order and replace all template guidance with content.
2. Set the status to Draft. A spec only becomes Scoped through the readiness check in the `implement-use-case` skill.
3. Set the priority (N/10) by how strongly the hub's audience would care: documented need where the sources show it, otherwise plausibility and the value of showing the capability. Never rate implementation effort.
4. Write At a glance first, as the executive summary: a short paragraph and the five-row table (Input, AI step, Output, Person decides, What we build). If the hub profile sets a local-language summary, add the translated version under "At a glance (local language)" with the row labels translated. Then explain the terms, actors, and documents in Key terms and Actors and data. Key terms must list every domain term in the hub's local languages, abbreviation, and law, form, standard, institution, code, or tariff name the spec uses, even if the domain primer (`docs/domain-primer.md`) defines it too.
5. Draw the process today and with the demo as Mermaid diagrams, with the actors as lanes or participants and each step marked as Rule, AI, or Person. Add an `erDiagram` or `classDiagram` when the documents and their relations aren't obvious.
6. Make it concrete: a short synthetic input excerpt, the processing steps, an example of the output, one worked example with a fictional case, and one case where the AI finds nothing or hands over to a person. List the synthetic cases the demo needs.
7. Put the sources under Process and rules, and Challenge and evidence. Make sure each "that's why the demo…" remark matches what the spec actually says. Mark every step, friction point, or document detail that no source supports as an assumption to validate.
8. Fill in the Critique: existing products, credibility risks with domain experts, overlap with other use cases and how this one differs, and anything that makes it a generic demo. Put open questions for users in Open questions.

## 5. Review

1. Ask a rubber-duck agent to review the spec against the template, the hub rules (synthetic data, visible perspective, the profile's languages, AI as decision support), and the duplicate check. Apply its valid feedback.
2. Check that the acceptance criteria are observable with synthetic inputs and cover source links, the visible perspective, and the selected language.
3. Re-read the finished spec and check that every domain term in a local language and every abbreviation in it has a Key terms row, and that the English and local-language At a glance say the same thing.
4. Check that a technical reader who has never heard of the use case can state its input, processing, and output after reading the spec once. Check that every Mermaid diagram renders and that no line of the spec states an unsupported figure as fact.

## 6. Update the catalog and links

1. Add a row to `use-cases/README.md` with the same ID, title, one-sentence "In short" taken from At a glance, perspectives, priority, and status, and remove the "No use cases have been added yet" line if present.
2. Link the workshop folder the idea came from. If the idea came from `backlog/`, delete its backlog file and row.
3. In the workshop's README, link each idea to its spec, or to the existing spec it duplicates.

## 7. Summarize

Tell the user what you created, which ideas were duplicates, extensions, or hub-wide and where they went, and which open questions still need an answer. The next step for a new spec is the readiness check in the `implement-use-case` skill.
