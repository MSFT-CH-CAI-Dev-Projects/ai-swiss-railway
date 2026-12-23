# 0010: Delegated reviews and reserved decisions

**Status:** Accepted

**Date:** 2026-12-23

**Related:** [Decision 0002](0002-specs-in-repo-work-in-github-issues.md), [HUB-011](../hub-requirements.md#hub-011-restricted-sign-in), [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-015](../hub-requirements.md#hub-015-switzerland-first), [HUB-016](../hub-requirements.md#hub-016-always-available-at-low-idle-cost), the `implement-use-case` and `change-request` skills.

## Context

The workflow asks the product owner to approve every pull request and to sign off each readiness check, implementation plan, verification and decision record. The owner is often unavailable for hours, so agents stop and wait even when nothing important is at stake. On 2026-12-23 the product owner delegated pull request approval to agents: an independent review agent approves, and the owner is asked only for really important decisions.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| The owner approves every pull request and sign-off | Full control. | Work stops whenever the owner is away, including for routine documentation and code. |
| Agents approve everything | Fastest. | Cost, data residency, security and scope could change without the owner knowing. |
| An independent review agent approves routine work; the owner keeps a short list of decisions | Work continues, and each change still gets a second opinion. The owner decides what is important. | The owner sees routine changes only afterwards. Agents must judge whether a change touches the owner's decisions. |

## Decision

An independent review agent, such as `code-review` or `rubber-duck`, approves routine work in place of the product owner. The owner keeps the decisions listed below.

**Delegated to a review agent.** Pull requests, the readiness-check, plan and verification sign-offs of the `implement-use-case` skill, and decision records, unless they touch a reserved decision. The agent fixes valid findings, merges once CI passes and reports the outcome to the owner afterwards. A decision accepted this way says so in its Context.

**Reserved for the product owner:**

- **Cost:** a new paid Azure service or capacity increase that could bring the monthly total near the HUB-016 maximum.
- **Data residency:** any EU processing exception (HUB-015).
- **Security:** changes to sign-in, presenter access or the security boundary (HUB-011, HUB-012).
- **Scope:**
  - adding, retiring or reprioritising use cases;
  - changing what a Scoped or Implemented demo does beyond its spec, or weakening an acceptance criterion;
  - adding, changing or retiring hub requirements;
  - accepting a change request the owner didn't ask for.
- **Irreversible actions:** deleting resources or data, rewriting Git history or changing repository visibility.

The `accepted` label of decision 0002 still means that the product owner agreed to a change request. When the owner asks for a change, that request is the agreement. An agent may draft the issue within what the owner asked and add the label. Anything beyond the request, or a request from someone else, needs the owner's explicit agreement.

Record a reserved question in the parent issue, ask the owner, and continue with independent work while it waits.

## Consequences

- `.github/copilot-instructions.md`, the `implement-use-case` and `change-request` skills, the use case instructions, the decision and plan READMEs and the root README describe the delegated approval.
- Hub requirements still become Agreed only when the owner states them; agents add inferred ones as Proposed.
- Each implementation plan estimates the monthly cost it adds, so the cost decision reaches the owner when needed (HUB-016).
- The owner can revoke or narrow the delegation at any time with a new decision.
