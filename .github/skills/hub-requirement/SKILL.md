---
name: hub-requirement
description: Capture, change, or retire hub-wide requirements of this AI demo hub in docs/hub-requirements.md. These are the non-functional and general requirements that apply to every demo or to the hub itself, such as languages, sign-in, design, accessibility, data rules, hosting, or cost. Use when the user states a requirement or constraint that isn't specific to one use case.
---

# Hub requirements

`docs/hub-requirements.md` is the spec of the hub itself. A use case spec says what one demo does, and a hub requirement says what every demo and the hub must do or respect.

## 1. Decide where the request belongs

| The request | Where it goes |
| --- | --- |
| Applies to every demo or to the hub itself, for example "every demo must work in all supported languages" or "only our employees may sign in" | A hub requirement: continue below. |
| Applies to one use case | That use case's spec, or a change request if the use case is Implemented. |
| Is a technical choice about how to meet a requirement, for example "use Microsoft Entra ID" | A decision record in `docs/decisions/`. If the need behind it isn't captured yet, add that need as a requirement too. |
| Is for much later | A note in `backlog/`. |

If it's unclear, ask the user.

## 2. Check what exists

Read `docs/hub-requirements.md` in full, including the Open questions. If an existing requirement covers the topic, change that one instead of adding a new one. If the request answers an open question, remove the question once the requirement is written.

## 3. Add or change the requirement

- **A new requirement:**
  - Use the next free `HUB-NNN` number. Never reuse a number.
  - Add a `### HUB-NNN: Title` section under the right category, with the bullets Requirement, Why, How we check, Status, and Enforced in, plus Notes if needed.
  - Add a row to the Overview table.
- **Requirement:** what must be true, not how it's built. Make it specific enough to check. If it depends on a domain setting, such as the languages, formats, or who may sign in, keep the value in `docs/hub-profile.md` and refer to it, so the two never disagree. Update the profile in the same change.
- **How we check:** something a person can observe or test in the demo, or a review step.
- **Status:**
  - Agreed when the user states it as a decision.
  - Proposed when you inferred it or the user is unsure. Ask the user to confirm it.
- **Changing a requirement:**
  - Proposed or Agreed: edit it directly.
  - Implemented: draft a change request issue with the `hub` label, using the `change-request` skill. Update the file when the change request is implemented.
- **Retiring a requirement:**
  - Proposed or Agreed: set the status to Retired directly, with the date and reason.
  - Implemented: use a change request with the `hub` label, as for any other change.
  - Either way, keep the section so the ID stays traceable.

## 4. Make agents respect it

Under Enforced in, list the Copilot instructions that make agents follow the requirement, and update those files in the same change. Usually these are:

- `.github/copilot-instructions.md` for rules that apply everywhere, and the non-negotiable rules for anything that must never be broken;
- `.github/instructions/frontend.instructions.md` for UI rules;
- `.github/instructions/implementation.instructions.md` for backend and AI rules;
- `.github/instructions/infra.instructions.md` for Azure infrastructure rules;
- `use-cases/_template.md` and `.github/instructions/use-cases.instructions.md` when every spec must cover the requirement, for example in its acceptance criteria.

When you retire a requirement, remove its rules from those files.

## 5. Check the impact

1. List the Scoped specs, the implementation plans, and the open issues that the change affects. Tell the user.
2. If Implemented demos or the hub foundation must change to meet the requirement, propose a change request issue or a Task under the right parent issue.

## 6. Summarize

Tell the user which requirement you added, changed, or retired, its status, the files you updated, and the affected use cases.
