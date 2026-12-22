# 0002: Specs in the repository, work in GitHub Issues

**Status:** Accepted

**Date:** Template default

**Related:** All use cases and hub requirements.

This decision comes with the hub template. If this hub needs a different approach, write a new decision that supersedes it.

## Context

Once use case specs are finished, the hub needs a way to plan and track the implementation work, to record agreed changes to demos that already exist, and to capture requirements that apply to the whole hub, such as languages, sign-in, and design.

Markdown files alone don't track the work: who builds what, what is done, and which pull request belongs to which step.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Everything as Markdown in the repository | One place. Copilot reads everything. Reviewed in pull requests. | No assignment, no progress view, and no link between work and pull requests. Status is easily out of date. |
| Everything in GitHub Issues | Good for tracking. Pull requests close issues automatically. | Specs in issues lose the structure, diagrams, and review history. The text is hard to keep current. |
| A mix: the current truth in Markdown files, the work in GitHub Issues | Each tool does what it's good at. Specs stay reviewed and versioned. Progress is visible, and pull requests link to their tasks. | Two places, so it needs a clear rule about what goes where. |

## Decision

We use the mix. **Files in the repository record what is true; issues track the work to do.** We never copy content between them. We link instead.

- **In the repository:**
  - use case specs in [use-cases](../../use-cases/README.md);
  - hub-wide requirements in [hub-requirements.md](../hub-requirements.md);
  - decisions in this folder;
  - implementation plans in [implementation](../implementation/README.md);
  - other documentation.
- **In GitHub Issues**, using the organisation's issue types, or labels of the same names if the repository has none (Issue tracking in the [hub profile](../hub-profile.md)):
  - **Feature:** a parent issue per use case ("Implement UC-NNN: Title"), per hub work package such as the hub foundation, and per change request;
  - **Task:** sub-issues of a Feature, one per work package and pull request;
  - **Bug:** a demo that doesn't do what its spec says.
- **Labels:**
  - a scope label `uc-NNN` or `hub` on every issue;
  - `change-request` on change requests, and `accepted` once the product owner has agreed to one. Only collaborators with triage or write access can add labels, so the label is the approval.
- **Pull requests:** one branch and one pull request per Task, Bug, or small change request, closing it with `Closes #NN`.

## Consequences

- Change requests are issues created with the `change-request` skill and the change request issue form, not Markdown files.
- A use case spec is edited directly until its status is Implemented, including during implementation, as long as the product owner agrees. From Implemented on, behaviour changes need a change request.
- Hub-wide requirements aren't scattered across instructions. They are listed in `docs/hub-requirements.md` with stable `HUB-NNN` IDs.
- Issues and pull requests must not contain customer names, internal information, or real data, even in a private repository.
- A GitHub Projects board can be added later for an overview. It needs the `project` scope for the GitHub CLI (`gh auth refresh -s project`).
- The workflow is described in the `implement-use-case`, `change-request`, and `hub-requirement` skills.
