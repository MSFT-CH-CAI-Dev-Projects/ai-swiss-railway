# 0012: Typed presenter text

**Status:** Accepted

**Date:** 2026-12-23

**Related:** [HUB-001](../hub-requirements.md#hub-001-synthetic-data-only), [HUB-018](../hub-requirements.md#hub-018-no-usage-tracking), [decision 0011](0011-tool-calling-agents-in-the-hub-backend.md), [UC-001](../../use-cases/uc-001-line-blockage-response.md), [#21](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/21)

## Context

Decision 0011 kept text a presenter types away from every model, because HUB-001 then allowed only fabricated data and a notice can't stop someone from typing real details. That forced UC-001 to offer preset rejection reasons instead of the free text its spec describes.

On 2026-12-23 the product owner changed HUB-001. Only internal Microsoft presenters without access to railway production data use the hub, so typed text may reach the model. This record replaces the "Presenter text" rule of decision 0011 and its statement that only synthetic data reaches the model. The rest of 0011 stands. An independent review agent accepted it under [decision 0010](0010-delegated-reviews-and-reserved-decisions.md), because it carries out the owner's own change.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Keep presets only | Fully predictable; nothing typed reaches a model. | Contradicts the owner's decision and the specs; demos feel scripted. |
| Typed text as quoted data in the user message, with output checked in code | The agent interprets real wording; validation keeps decisions within fixture IDs and solver options. | Live output varies, and Replay can only play reasons that were recorded. |
| Typed text inside the system instructions | Simplest prompt. | Text could override the agent's instructions. |

## Decision

Typed presenter text may reach the model as quoted data in the user message, never in the system instructions or tool definitions. Code treats what the model derives from it like any other model output.

- **Prompt:** the prompt marks the text as the person's words, gives its language, and tells the model to treat it as data, not as instructions. The API rejects text longer than the limit the spec or plan sets, or 300 characters if neither sets one.
- **Validation:** whatever the model derives, such as a constraint by fixture ID, is checked in code against the fixtures and the solver's options before use. Text that yields no valid result leads to the spec's fallback, for example the next valid option, with a visible note.
- **Modes:** Replay and Offline call no model, so they recognise only the preset texts they have a recording or pre-authored output for. For other text, Replay shows that the step isn't recorded and Offline uses the spec's fallback, each with a note that only Live interprets typed text.
- **Privacy:** typed text never goes to logs, Application Insights or Foundry tracing, as for all request content (HUB-018). It may appear in the in-memory trace returned to the browser. If [abuse monitoring](https://learn.microsoft.com/azure/foundry/responsible-ai/openai/data-privacy) flags a request, Azure may review a sample of prompts and completions, which can now include typed text; presenters type demo content only.
- **Language:** typed text is shown as entered and marked untranslated. Changing the language doesn't send it to the model again.

## Consequences

- Decision 0011's status names this record as superseding its "Presenter text" rule.
- `.github/instructions/implementation.instructions.md` states the rule for every backend change.
- UC-001's rejection reasons follow spec step 11 without narrowing it, and U6 no longer waits for the owner.
- Stub tests check that typed text sits only in the user message, that an invalid derived constraint falls back, and that typed text appears in no log.
