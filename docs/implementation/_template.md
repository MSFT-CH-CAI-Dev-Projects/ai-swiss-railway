# Implementation plan: UC-NNN Use case title

**Status:** Draft / Approved / Implemented

**Spec:** [UC-NNN: Title](../../use-cases/uc-NNN-short-name.md)

**Parent issue:** #NN

**Hub requirements:** The HUB-NNN requirements this plan must meet, linked to [hub-requirements.md](../hub-requirements.md).

**Decisions:** The decision records this plan relies on or adds, linked to [decisions](../decisions/README.md).

## Summary

Two or three sentences on what we build and how, for example "A page in the hub frontend, an API endpoint that calls Azure OpenAI with the case documents, and synthetic fixtures for three cases."

## Architecture

A Mermaid `flowchart` of the parts of this demo and the hub parts they use: frontend screens, backend endpoints, Azure services, and fixtures. Mark which parts are new and which already exist.

## Azure services

Check each service against current Microsoft Learn documentation before the plan is approved, and record the date.

Verify processing geography separately from resource location. For any EU exception (HUB-015), record the step and trigger, unsuitable Swiss alternatives, owner approval, service, deployment type, EU processing scope, non-sensitive synthetic fields sent, data kept in Switzerland, response and retention. Include the translated disclosure and a verification case for its timing and accuracy.

| Service | Purpose in this demo | Region and availability (checked on) | Authentication |
| --- | --- | --- | --- |
| Example: Azure OpenAI in Foundry Models | Extracting findings from the documents. | Available in the hub region (YYYY-MM-DD). | Managed identity |

**Monthly cost (HUB-016):** Estimate what this demo adds per month, idle and with the expected presentations, for each service. Name the pricing source and the date. State the hub's resulting total against the maximum. If it could come near the maximum, ask the product owner before the plan is approved.

## Data and contracts

- **Synthetic fixtures:** Which cases from the spec's "Synthetic data to prepare" are built, in which format, in `data/synthetic/uc-NNN/`.
- **API:** Each backend endpoint with its request and response shape. Endpoints that produce AI output take `language` and `perspective` as parameters.
- **Stored data:** What, if anything, the demo stores, where, and for how long.

```json
{
  "example": "request or response shape"
}
```

## AI design

- **Steps:** How the AI steps in the spec's Processing section are built, for example one model call per document or an agent with tools.
- **Prompts and grounding:** Where prompts live, what context the model gets, and how each finding keeps a link to its source.
- **Guardrails:** How the demo avoids invented content and marks missing information, and what the AI must never decide, taken from the spec.
- **Languages and perspectives:** How the selected language and perspective reach the prompts.

## Evaluation

How we check that the AI output is good enough to show, using the synthetic cases.

| Case | Expected result | How we check |
| --- | --- | --- |
| A: Complete case | The findings that must appear, with their sources. | Automated test, evaluation run, or manual review. |
| The case where the AI finds nothing | No invented findings, and a hand-over to a person. | |

## Work packages

Each package becomes one Task issue, a sub-issue of the parent issue, and is delivered in one pull request. Usual order: fixtures, AI pipeline and backend, frontend, infrastructure and deployment, verification.

| # | Work package | Done when | Issue |
| --- | --- | --- | --- |
| 1 | Synthetic fixtures | The cases in the spec exist in `data/synthetic/uc-NNN/` with a README. | #NN |

## Verification

How each demo acceptance criterion in the spec is checked before the use case is Implemented. Post the evidence, such as screenshots in the default language and one other supported language from each perspective, in the parent issue.

| Acceptance criterion | How we check |
| --- | --- |
| AI findings link to their source. | Open each finding of case A in the demo. |

## Risks

Points from the spec's Critique, and new technical risks, with how the plan handles them.

## Open points

Questions to settle before or during implementation. Move answers into the plan, the spec, or a decision record.
