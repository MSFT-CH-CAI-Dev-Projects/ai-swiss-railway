---
name: implement-use-case
description: Take a finished use case spec of this AI demo hub through the readiness check, implementation plan, GitHub issues, build, and verification, and set up the shared hub foundation before the first demo. Use when the user asks what comes after a spec, or wants to scope, plan, start, continue, verify, or finish the implementation of a use case or the hub foundation.
---

# Implement a use case

A use case goes through five stages, each ending in something concrete. Stages marked ✋ end with the user's sign-off: stop, show what you have, and wait. Never skip a stage or a sign-off. The product owner has delegated reviews (decision 0010, `docs/decisions/0010-delegated-reviews-and-reserved-decisions.md`), so an independent review agent's approval replaces the user's sign-off, unless the stage involves a decision reserved for the product owner. Report the outcome to the user afterwards. The rule behind it is in decision 0002 (`docs/decisions/0002-specs-in-repo-work-in-github-issues.md`): files in the repository record what is true, issues track the work, and we link instead of copying.

```mermaid
flowchart LR
    S0["0. Hub foundation<br/>(first time only)"] --> S1["1. Readiness check ✋<br/>spec Draft → Scoped"]
    S1 --> S2["2. Plan ✋<br/>docs/implementation/"]
    S2 --> S3["3. Issues<br/>Feature + Tasks"]
    S3 --> S4["4. Build<br/>one PR per Task"]
    S4 --> S5["5. Verify and close ✋<br/>spec Implemented"]
```

## Find the current stage

Read the spec, `docs/hub-requirements.md`, the decision log in `docs/decisions/README.md`, and the plan in `docs/implementation/` if one exists. The plan's Parent issue line names the parent issue, and its sub-issues are the work still to do (`gh api repos/{owner}/{repo}/issues/<parent>/sub_issues --jq '.[] | [.number, .state, .title]'`), together with open Bug issues linked from it. Ignore other issues with the same scope label, such as change requests. Then continue at the first stage that isn't finished:

| What you find | Continue at |
| --- | --- |
| Spec status Implemented | Nothing to implement. Behaviour changes go through the `change-request` skill. |
| Spec status Retired | Stop and tell the user. |
| The Stack line in `.github/copilot-instructions.md` says "Not chosen yet", or `docs/implementation/hub-foundation.md` isn't Implemented | Stage 0. The readiness check and plan for the first use case can run in parallel, but its build needs the foundation. |
| Spec status Draft | Stage 1 |
| Spec Scoped, no Approved plan | Stage 2 |
| Plan Approved, no parent issue | Stage 3 |
| Open sub-issues or linked bugs | Stage 4 |
| All sub-issues and linked bugs closed | Stage 5 |

Tell the user which stage you're at and what it involves before you start.

## Stage 0: Hub foundation (once, before the first demo)

Every demo needs the same shared base: the hub app, sign-in, and infrastructure. Build it once, as its own piece of work with the `hub` label.

1. **Settle open hub questions.** Go through the Open questions in `docs/hub-requirements.md` with the user, at least region and hosting. Turn the answers into requirements with the `hub-requirement` skill.
2. **Decide the foundations.** Write decision records in `docs/decisions/` for the frontend and backend stack, hosting, Azure region, sign-in (meeting HUB-011), and continuous integration. Check current Azure options on Microsoft Learn. Propose each to the user and set it to Accepted once agreed.
3. **Plan.** Write `docs/implementation/hub-foundation.md` from the plan template, with the hub requirements in place of a spec. Typical work packages:
   - the app shell, built with the `frontend-design` skill: landing page (HUB-010), language switch (HUB-005), perspective indicator and switch (HUB-006), synthetic data notice (HUB-002), and design tokens and components (HUB-007, HUB-008, HUB-009);
   - sign-in (HUB-011);
   - the infrastructure baseline (HUB-012, HUB-013);
   - continuous integration that builds, tests, and lints every pull request.

   Get the user's approval, as in stage 2.
4. **Issues, build, verify.** Follow stages 3 to 5 with these differences:
   - The parent issue is "Hub foundation", and every issue gets the `hub` label. Branches are named `hub/short-task-name`.
   - There is no spec and no catalog row. Link the parent issue from the plan only.
   - In stage 5, check the "How we check" of each hub requirement in the plan instead of a spec's acceptance criteria. Then set the plan and those requirements to Implemented, with a link to the evidence in the parent issue.
5. **Record the commands.** Replace "Not chosen yet" in the Stack line of `.github/copilot-instructions.md` with the stack and the build, run, and test commands. Update the instructions in `.github/instructions/` with any new convention.

## Stage 1: Readiness check ✋ (spec Draft → Scoped)

Check the spec against this list and show the user a table with one row per check: passed, or the gap and a proposed fix.

| Check | Passes when |
| --- | --- |
| Open questions | Each is answered in the spec, or the user accepts a stated assumption for the demo. None of them could change what the demo shows. |
| Acceptance criteria | Each can be observed in the demo with synthetic inputs, and they include source links, the visible perspective, the synthetic data notice, and the selected language. |
| Synthetic cases | "Synthetic data to prepare" lists every case the scenario uses, including the case where the AI finds nothing or hands over to a person. |
| Azure | A quick Microsoft Learn check finds no blocker for the candidate building blocks, or the user accepts the gap. The detailed check happens in stage 2. |
| Hub dependencies | The hub requirements the demo depends on are Agreed or Implemented, and the decisions are Accepted, for example sign-in and region. |
| Critique | No point makes the demo misleading. Each point is handled in the spec or noted as a risk for the plan. |

Fix the gaps in the spec directly, together with the user. Once the user agrees, set the status to Scoped and update the catalog row in `use-cases/README.md`.

## Stage 2: Implementation plan ✋

1. Copy `docs/implementation/_template.md` to `docs/implementation/uc-NNN-short-name.md`, using the spec's file name. Link the spec instead of repeating it.
2. Fill in each section. Check every Azure service, model, SDK, and Bicep resource against current Microsoft Learn documentation, using the Microsoft Learn MCP server or the Azure skills, and record what you checked and when. Confirm that each service is available in the hub's region. Estimate the monthly cost the demo adds (HUB-016). If it could bring the hub's total near the maximum, ask the product owner before the plan is approved.
3. Write a decision record for any choice that affects more than this use case. Keep choices that only affect this demo in the plan.
4. Cut the work into packages that each fit in one pull request, usually in this order: fixtures, AI pipeline and backend, frontend, infrastructure and deployment, verification. Each package has a "Done when" that someone can check.
5. Ask a rubber-duck agent to review the plan against the spec, the hub requirements, and the decisions. Apply its valid feedback.
6. Show the plan to the user. Once they approve it, set the plan to Approved, add it to the table in `docs/implementation/README.md`, and link it from the spec's Implementation links.

## Stage 3: Issues

Issues must not contain customer names, internal information, or real data, even in a private repository. If Issue tracking in `docs/hub-profile.md` is set to labels, the repository has no issue types. Then use `--label feature`, `--label task`, or `--label bug` instead of `--type Feature`, `--type Task`, or `--type Bug` in every command.

1. Make sure the scope label exists (`gh label list`). If it doesn't, create it with `gh label create uc-NNN --color 1D76DB --description "UC-NNN: Title"`.
2. Create the parent issue:
   - Command: `gh issue create --type Feature --label uc-NNN --title "Implement UC-NNN: Title" --body-file <file>`.
   - Body: links to the spec and the plan, and a note that the verification evidence will be posted as a comment.
3. Create one Task sub-issue per work package:
   - Command: `gh issue create --type Task --parent <parent number> --label uc-NNN --title "UC-NNN: Work package" --body-file <file>`.
   - Body: a link to the package's row in the plan. The plan's "Done when" stays the only version; don't copy it into the issue.
4. Write the issue numbers into the plan's Parent issue line and Work packages table, and add the parent issue to the spec's Implementation links.

## Stage 4: Build

Work through the Task issues in the plan's order, one at a time:

1. Create a branch `uc-NNN/short-task-name` from `main`.
2. Implement the package. Follow the instructions in `.github/instructions/`, use the `frontend-design` skill for any UI, and check Azure SDK usage on Microsoft Learn.
3. Add tests or an evaluation for what the package introduces, and run them.
4. Open a pull request using the pull request template, with `Closes #<task number>`. For UI changes, add screenshots, taken with Playwright when it is available, in the hub's default language and one other supported language, from each perspective.
5. Ask the user to review and merge, unless they've said you may merge yourself.

While building:

- **The spec turns out to be wrong or incomplete.** Stop and discuss it with the user. With their agreement, edit the spec directly. It is still Scoped, so no change request is needed. Never quietly build something different from the spec.
- **The spec changes after the readiness check**, during the build or for any other reason, such as a workshop extension. Repeat the readiness checks the change affects, update the affected plan sections, and ask the user to approve them again. Then add, change, or close the affected Task issues. Do this in the same pull request as the spec change where possible.
- **A new need applies to the whole hub.** Add it with the `hub-requirement` skill.
- **Something should wait.** Note it in the parent issue, or in `backlog/` if it's for much later.

## Stage 5: Verify and close ✋

1. Run the demo in the agreed environment, using the commands in the Stack line, or deploy it with `azd`.
2. Walk through the spec's scenario. Check each acceptance criterion and the hub requirements that apply, in the hub's default language and one other supported language, and from each perspective the spec supports.
3. Post a verification comment in the parent issue: a table of criterion, result, and evidence (screenshots or test output).
4. If a criterion fails, open a Task or Bug issue and fix it first. Don't weaken a criterion without the user's agreement.
5. Ask the user to sign off. Then, in one pull request:
   - Set the spec's status to Implemented and link the frontend, backend, infrastructure, fixtures, plan, and parent issue in its Implementation links.
   - Update the catalog row in `use-cases/README.md`.
   - Set the plan's status to Implemented and update its row in `docs/implementation/README.md`.
   - Set each hub requirement this work fulfils for the first time to Implemented, with a link to the evidence.
   - Update `docs/` and `docs/diagrams/` if the architecture changed.
6. Close the parent issue.

From now on, behaviour changes to this use case need a change request. Use the `change-request` skill.
