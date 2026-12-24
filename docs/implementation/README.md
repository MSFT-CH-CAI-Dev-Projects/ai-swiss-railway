# Implementation plans

One plan per use case, plus one for the shared hub foundation. A plan turns a Scoped [use case spec](../../use-cases/README.md) into a build plan: architecture, Azure services, data and API contracts, AI design, evaluation, and the work packages that become GitHub issues.

- **The spec says what, the plan says how.** Don't repeat the spec. Link to its sections instead.
- **Progress lives in the issues.** The plan names the work packages and links each to its Task issue, but doesn't track which ones are done.
- **Naming:**
  - `uc-NNN-short-name.md`, matching the spec's file name;
  - `hub-foundation.md` for the shared app shell, sign-in, and infrastructure that every demo needs.
- **Status:**
  - Draft while it is being written;
  - Approved once the product owner, or a review agent under [decision 0010](../decisions/0010-delegated-reviews-and-reserved-decisions.md), has agreed to it;
  - Implemented once the demo is verified.

Create and update plans with the `implement-use-case` skill. Start from [_template.md](_template.md).

## Plans

| Plan | Spec | Status | Parent issue |
| --- | --- | --- | --- |
| [Hub foundation](hub-foundation.md) | [Hub requirements](../hub-requirements.md) | Implemented | [#1](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1) |
| [UC-001: Line-blockage response](uc-001-line-blockage-response.md) | [UC-001](../../use-cases/uc-001-line-blockage-response.md) | Approved | [#21](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/21) |
| [UC-002: Passenger information during disruption](uc-002-disruption-passenger-information.md) | [UC-002](../../use-cases/uc-002-disruption-passenger-information.md) | Approved | [#50](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/50) |
