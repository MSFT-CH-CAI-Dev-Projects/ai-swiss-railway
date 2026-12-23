---
applyTo: "docs/hub-requirements.md,docs/decisions/**,docs/implementation/**"
---

# Hub requirements, decisions, and implementation plans

- **Files record what is true, issues track the work.** Don't copy content between them. Link instead, and don't keep progress or status of work packages in these files. See decision 0002.
- **Hub requirements** (`docs/hub-requirements.md`):
  - Each has a stable `HUB-NNN` ID. Never renumber or reuse one; retire it instead.
  - Each has the bullets Requirement, Why, How we check, Status, and Enforced in, plus a row in the Overview table.
  - A requirement says what must be true, not how it's built. It refers to values in `docs/hub-profile.md`, such as the languages or who may sign in, instead of repeating them.
  - Statuses are Proposed, Agreed, Implemented, and Retired. Edit a requirement directly until it is Implemented; after that, use a change request issue with the `hub` label.
  - When a requirement changes, update the instructions listed under its Enforced in in the same change.
  - Use the `hub-requirement` skill.
- **Decisions** (`docs/decisions/NNNN-short-title.md`):
  - Write one for each choice that affects more than one use case or is hard to reverse.
  - Base it on `_template.md`, use the next free number, and add it to the log in `README.md`.
  - Statuses are Proposed, Accepted, Rejected, Superseded by NNNN, and Accepted, partly superseded by NNNN. Don't edit an Accepted decision; supersede it with a new one. When a new record replaces only part of an old one, name that part in both and mark it in the old record, without changing the rest.
  - Check Azure services and SDKs against current Microsoft Learn documentation and record the date.
- **Implementation plans** (`docs/implementation/uc-NNN-short-name.md` or `hub-foundation.md`):
  - Base each on `_template.md` and link the spec instead of repeating it.
  - Estimate the monthly cost the plan adds and state the resulting total against the HUB-016 maximum. Ask the product owner before approval if it could come near the maximum.
  - Statuses are Draft, Approved, and Implemented. Keep the table in `README.md` current.
  - Each work package has a checkable "Done when" and links to its Task issue. The plan's "Done when" is the only version; Task issues link to it.
  - Use the `implement-use-case` skill.
- Never name customers or include internal information in these files.
