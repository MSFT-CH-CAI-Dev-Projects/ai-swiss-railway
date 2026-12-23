---
name: change-request
description: Draft, implement, and close change requests for this AI demo hub as GitHub issues. Use when the user asks to change or extend a use case whose status is Implemented, a hub requirement that is Implemented, or existing hub code or infrastructure, or asks to implement or close an existing change request. Until a use case is Implemented, update its spec directly instead.
---

# Change request workflow

Change requests are GitHub issues of type Feature with the `change-request` label and a scope label (`uc-NNN` or `hub`). They record agreed changes to things that are already built. The `accepted` label marks a request the product owner has agreed to. A request the owner made is their agreement; anything beyond it, or a request from someone else, needs their explicit agreement ([decision 0010](../../../docs/decisions/0010-delegated-reviews-and-reserved-decisions.md)). Anyone with access can open an issue, but only collaborators with triage or write access can add labels, so never implement a request without `accepted`. Issues must not contain customer names, internal information, or real data, even in a private repository. If Issue tracking in `docs/hub-profile.md` is set to labels, the repository has no issue types. Then use `--label feature`, `--label task`, or `--label bug` instead of `--type Feature`, `--type Task`, or `--type Bug` in every command.

## 1. Decide whether a request is needed

| Situation | What to do |
| --- | --- |
| The use case is Draft or Scoped, even while it's being built | Edit the spec directly, with the user's agreement. During the build, also update the plan and the affected issues. No request. |
| A wording fix or clarification that doesn't change behaviour | Edit the spec directly. No request. |
| The demo doesn't do what its spec says | A Bug issue (`gh issue create --type Bug --label uc-NNN`), not a change request. |
| New or changed behaviour for an Implemented use case | A change request with the `uc-NNN` label. Continue below. |
| A change to an Implemented hub requirement, or to existing shared hub code or infrastructure | A change request with the `hub` label. Continue below. |
| Extending shared hub code or infrastructure as an Approved implementation plan describes, without changing what the hub already does | Part of that plan's Task issues. No request. |
| Retiring an Implemented use case or hub requirement | A change request. Continue below, and see "Retire" in step 4. A Draft or Scoped spec, or a Proposed or Agreed requirement, is retired directly. |
| Several independent changes | One request per change that can be delivered on its own. Tell the user how you split them. |
| An idea for much later | A note in `backlog/`, using the backlog instructions. |

**Promoting a backlog idea:** If it changes an Implemented use case, draft a request below. Otherwise update the spec or hub requirement directly, or create a new use case. Then delete the backlog file and its row in `backlog/README.md`.

## 2. Draft the request

1. Read the target spec or hub requirement and its implementation plan. Check for an existing request with `gh issue list --label change-request --state all --search "<keywords>"`.
2. Draft the issue with the fields of the change request issue form (`.github/ISSUE_TEMPLATE/change-request.yml`):
   - **Target:** the use case or hub requirement.
   - **Why:** the current behaviour or gap, and why the change matters.
   - **Requested change:** the new behaviour, what must stay unchanged, and what is out of scope.
   - **Acceptance criteria:** a checklist that can be verified with synthetic inputs.
3. Show the draft to the user and agree the scope before creating the issue. If the product owner asked for exactly this change, their request is the agreement: create the issue and report it. Ask first if the draft adds anything they didn't ask for.
4. Create it with `gh issue create --type Feature --label change-request --label accepted --label uc-NNN --title "UC-NNN: Short title" --body-file <file>`. Use the `hub` label and a "Hub:" title prefix for hub-wide changes.
5. For a request someone else opened, read it, check it against step 1, and ask the user whether to accept it. Add the label with `gh issue edit <number> --add-label accepted` only after they agree, or close it as "not planned".

## 3. Implement the request

1. Check that the issue has the `accepted` label. If it doesn't, stop and ask the user.
2. For a small change, use one branch `uc-NNN/cr-<issue number>-short-title` (or `hub/...`) and one pull request with `Closes #<issue number>`. For a larger change, create Task sub-issues with `gh issue create --type Task --parent <issue number>`, and use one pull request per Task.
3. Make the code, infrastructure, and synthetic data changes. Stay within the agreed scope.
4. In the same pull request, update the target so it describes the new current behaviour:
   - the spec: At a glance (and its local-language version, if the hub profile sets one), the diagrams, the worked example, the acceptance criteria, and any new terms in Key terms;
   - the catalog row in `use-cases/README.md`, if the title, priority, or "In short" sentence changed;
   - the implementation plan;
   - `docs/hub-requirements.md` and the instructions listed under its Enforced in, for a hub requirement;
   - `docs/` and `docs/diagrams/`, if the architecture changed.
5. Verify each acceptance criterion and tick it in the issue. If one can't be met, stop and discuss it with the user. Don't quietly change the criterion.

## 4. Close the request

1. Post a short outcome comment in the issue: what changed, the pull requests, and how it was verified.
2. A small request is closed by its pull request. For a request with Task sub-issues, close it yourself after the last Task is merged and verified: `gh issue close <number> --reason completed`.
3. Never close a request while the spec still describes the old behaviour.
4. If the request is declined or abandoned, close it with `gh issue close <number> --reason "not planned" --comment "<why>"`.
5. **Retire.** For a retired use case, set the spec's status to Retired with the date and reason, update its catalog row, remove it from the hub landing page, and remove or archive its code, fixtures, and Azure resources as the request says. Add a note to its implementation plan that the demo is retired. For a retired hub requirement, set its status to Retired with the date and reason, and remove its rules from the files under Enforced in. Keep the files and IDs so links stay valid.
