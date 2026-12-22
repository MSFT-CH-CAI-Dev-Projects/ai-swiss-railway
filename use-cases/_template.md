# UC-NNN: Use case title

**Status:** Draft / Scoped / Implemented / Retired

**Perspectives:** One or more perspective names from `docs/hub-profile.md`

**Priority:** N/10. One sentence on how strongly the hub's audience would care about this, and whether that rests on the sources below or on an envisioning assumption.

## At a glance

The executive summary of the spec, for a reader who has two minutes. Write two to five plain sentences for an engineer who has never worked in this industry: who has which problem, what we build in the demo, and what a person still decides. Don't use abbreviations that aren't explained in Key terms. Everything here must match the rest of the spec.

| | |
| --- | --- |
| **Input** | What goes in, in concrete terms (for example, "a 4-page PDF form plus 3 attachments"). |
| **AI step** | What the AI does with it. |
| **Output** | What the audience sees. |
| **Person decides** | Who verifies or decides, and what the AI never decides. |
| **What we build** | One concrete sentence on the demo, taken from Demo scope. |

### At a glance (local language)

Only if the hub profile sets a local-language summary. Replace "local language" in this heading with the language name and translate the heading itself, for example "### Auf einen Blick (Deutsch)". Write the same summary in that language, following the spelling conventions in the hub profile, using the official local terms, as natural professional text and not word for word: two to five sentences, then the table with the five row labels translated (for German: **Eingabe**, **KI-Schritt**, **Ergebnis**, **Entscheidung durch Menschen**, **Was wir bauen**). Update it whenever the English summary changes. Delete this subsection if the hub profile sets none.

## Key terms

Every domain term the spec uses that an engineer wouldn't know: terms in the hub's local languages (see the hub profile), abbreviations, and names of laws, forms, standards, institutions, codes, and tariffs. Check the whole spec, including diagrams, examples, and wireframes, and give each term a row, even if the [domain primer](../docs/domain-primer.md) also defines it. Keep each meaning to one line and put the core terms first.

| Term | Meaning |
| --- | --- |
| English or plain name (local term, abbreviation) | Plain-language meaning. |

## Actors and data

### Actors

Who takes part in the process, including people the AI never touches.

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Example actor | Perspective, authority, or third party | What they do and decide. | Which screen or step they use, or "not shown". |

### Documents and data

What gets exchanged. Describe the format, who creates it, who uses it, and what it contains. Add a Mermaid `erDiagram` or `classDiagram` when the objects and their relations aren't obvious.

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| Example document | PDF, 2 pages | Created by A, read by B | The fields or sections it contains. |

## Workflow and value

If the use case supports more than one perspective, repeat these bullets under a subheading per perspective, for example "### <Perspective name>". For one perspective, use the bullets without a subheading.

- **Audience and setting:** Who uses this, in which process of the hub's region and industry, and at which point in their work?
- **Current workflow and problem:** What happens today, and where is the friction? Mark anything not backed by a source as an assumption that needs validation with users.
- **Expected benefit:** What should improve, and how would we tell? Don't claim measured time, cost, or accuracy gains.

## Process flow

### Today, without AI

A Mermaid `sequenceDiagram` or `flowchart` with one lane or participant per actor, followed by numbered steps. Mark each friction point in the steps as "Friction:" and say whether a source supports it or it is an assumption.

### With the demo

The same diagram with the AI steps added and visibly marked (for example with a `classDef`). Say which steps stay with a person, which are fixed rules, and which are AI.

## Inputs, processing, and outputs

### Input

The concrete files or data the demo receives: format, structure, size, language, and a short synthetic excerpt in a code block or table.

### Processing

Numbered steps from input to output. Tag each step as **Rule** (fixed logic or configuration), **AI** (a language, vision, speech, or similar model), or **Person**. Name what is configured, such as a checklist or rule set. Add a short list of candidate Azure building blocks, marked as candidates to confirm against current documentation before implementation.

### Output

What the audience sees and what is produced. Show an example of the structured result (a table, JSON, or a wireframe in a code block). Describe how each finding links to its source.

## Worked example

One fictional case from start to finish, with concrete synthetic values: what comes in, what the AI finds with its sources, and what the person decides. Include a second, short case where the AI finds nothing or hands over to a person.

## Demo scope

- **Scenario:** The numbered steps the presenter follows, referring to the cases in the worked example. For several perspectives, say what each side shows and how the presenter switches between them. Include at least one case where the AI finds nothing, can't answer, or must hand over to a person.
- **AI contribution:** What the AI does and what output the audience sees. State what AI must not do, for example make one of the protected decisions in the hub profile, or fill gaps by guessing.
- **Human oversight and limitations:** Who must verify or decide in each perspective (use the reviewing roles from the hub profile)? What is out of scope?
- **Demo acceptance criteria:** Observable behavior with synthetic inputs that makes the demo ready to show. Always include:
  - AI findings link to their source, and missing information is marked rather than invented.
  - Every demo screen shows the active perspective, that the data is synthetic, and that AI output needs review.
  - AI output follows the selected language (one of the languages in the hub profile).
  - For each EU processing step, show the HUB-015 disclosure before the action, at the step and with the result. Mark the crossing and payload in the flow and worked example. Check that no unapproved transfer occurs.

## Synthetic data to prepare

Which fictional cases and files the demo needs, so fixtures can be built before the code.

| Case | Purpose | Key content |
| --- | --- | --- |
| A: Complete case | Shows the normal path. | The documents and values that make it complete. |

## Implementation links

- Workshop: link to the workshop folder and idea number this use case came from. Add each later workshop that raised the same idea.
- Add links as they exist: the implementation plan in `docs/implementation/`, the parent issue, the frontend, the backend, the synthetic fixtures, and change request issues. Record technical details in the plan or other documentation rather than duplicating them here.

### Process and rules

- Publisher: [Title](https://example.org). One sentence on the process, law, or official guidance it explains, preferring the official sources in the hub profile.

### Challenge and evidence

- Publisher: [Title](https://example.org). One sentence on what it shows about the problem or the value of AI, and its limits, for example another region, a preprint, or draft law.

## Critique

- Known weaknesses and risks to watch for during implementation, such as existing products, credibility with domain experts, overlap with other use cases, or parts that add little beyond a generic demo.

## Open questions

- Questions to validate with users of each perspective. The readiness check in the `implement-use-case` skill resolves them, or records them as accepted assumptions, before the status moves to Scoped.
