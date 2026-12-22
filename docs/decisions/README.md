# Decisions

Records of the technical and process decisions that shape the hub, one file per decision. They explain why the hub is built the way it is, so nobody has to rediscover the reasons, and Copilot can follow them. Such records are often called architecture decision records (ADRs).

## When to write one

Write a decision record when a choice affects more than one use case or is hard to reverse later, for example:

- the frontend and backend stack, hosting, or the Azure region;
- how sign-in works;
- a shared AI pattern, such as how prompts get the language and perspective;
- how work is tracked.

A choice that only affects one use case goes into that use case's [implementation plan](../implementation/README.md) instead.

## How to write one

1. Copy [_template.md](_template.md) to `NNNN-short-title.md` with the next free number.
2. Describe the context, the options you considered, and the decision. Check Azure services and SDKs against current Microsoft Learn documentation.
3. Set the status to Proposed and ask the product owner. Once agreed, set it to Accepted and add the date.
4. If the decision changes a convention, update `.github/copilot-instructions.md` or the relevant instructions in the same pull request.

Decisions 0001 and 0002 come with the hub template. Keep them, or supersede them during setup if this hub works differently.

Accepted decisions aren't edited later. To change one, write a new record and set the old one to "Superseded by NNNN".

**Status values:** Proposed, Accepted, Rejected, Superseded by NNNN.

## Decision log

| # | Decision | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-bicep-and-azd-for-infrastructure.md) | Bicep and the Azure Developer CLI for infrastructure | Accepted | Template default |
| [0002](0002-specs-in-repo-work-in-github-issues.md) | Specs in the repository, work in GitHub Issues | Accepted | Template default |
