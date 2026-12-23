# Copilot instructions for this AI demo hub

This repository is a demo hub that shows teams in one industry how Azure AI could support their daily work. The industry, audience, perspectives, languages, and rules are defined in [docs/hub-profile.md](../docs/hub-profile.md). The demos use synthetic data only and are not for production use. The root [README](../README.md) describes the layout and workflow. Follow the conventions below without being asked.

## Before anything else

- Read [docs/hub-profile.md](../docs/hub-profile.md) and apply its values wherever these instructions mention perspectives, languages, formats, rules, forbidden data, or protected decisions.
- If the profile's status is "Not configured", or it still contains `{{…}}` placeholders, run the `setup-hub` skill before creating use cases, data, or code.
- The hub is internal. Only the presenters in the hub profile use it, and they have no production data. Keep everything you add fabricated, but let presenters type their own text where a spec offers it, and don't add warnings or guards against them typing sensitive data (HUB-001).

## Where things belong

- `use-cases/` has one current spec per demo, named `uc-NNN-short-name.md`, plus the catalog in `use-cases/README.md`.
- `docs/hub-requirements.md` holds the hub-wide requirements (`HUB-NNN`) that every demo must meet, such as languages, sign-in, and design. `docs/decisions/` holds decision records, and `docs/implementation/` holds one implementation plan per use case.
- `backlog/` holds ideas parked for much later. Don't work on a backlog idea unless the user asks to promote it.
- `src/frontends/` and `src/backends/` hold application code. `infra/` holds Azure infrastructure as code.
- `data/synthetic/` holds maintained synthetic fixtures, grouped by `uc-NNN/` or `shared/`.
- `workshops/YYYY-MM-DD-topic/` holds rough envisioning material. `docs/` holds maintained hub-wide documentation, including the hub profile, and maintained diagrams go in `docs/diagrams/`.

Place new files according to this layout. If something doesn't fit, ask rather than inventing a new top-level folder.

## How to handle requests

- **The use case spec is the source of truth** for what a demo should do. Read the relevant spec before changing its implementation, and don't implement behavior that contradicts it.
- **Files record what is true, GitHub Issues track the work** ([decision 0002](../docs/decisions/0002-specs-in-repo-work-in-github-issues.md)). Specs, hub requirements, decisions, and implementation plans live in the repository. Implementation work, change requests, and bugs are issues with a scope label (`uc-NNN` or `hub`). Link between them rather than copying content.
- **Clarifications** (wording, typos, details that don't change behavior) can be edited directly in the spec.
- **Changes before a use case is Implemented** go directly into the spec, including new behavior or scope, and including while it is being built, as long as the user agrees. Once a spec is Scoped, a change also means revisiting the readiness check, the implementation plan, and the affected issues, as described in the `implement-use-case` skill. Don't create a change request.
- **Changes after a use case is Implemented** need a change request issue. Use the `change-request` skill to draft it, confirm the scope with the user (a request the owner made already confirms it), then implement. If a demo doesn't do what its spec says, open a Bug issue instead.
- **Implementing a use case** follows the `implement-use-case` skill: readiness check (Draft to Scoped), implementation plan, issues, build, and verification, with a sign-off after the readiness check, the plan, and the verification. Before the first demo, the same skill sets up the shared hub foundation.
- **Reviews and merging** ([decision 0010](../docs/decisions/0010-delegated-reviews-and-reserved-decisions.md)). The product owner has delegated pull request approval, the skill sign-offs and decision records to agents. Open the pull request and let an independent review agent, such as `code-review` or `rubber-duck`, check it. Fix valid findings, merge yourself once CI passes, and report the outcome afterwards. Stop and ask the product owner only for the decisions reserved in decision 0010:
  - a new paid Azure service or capacity increase that could bring the monthly total near the HUB-016 maximum;
  - any EU processing exception (HUB-015);
  - changes to sign-in, presenter access or the security boundary (HUB-011, HUB-012);
  - scope:
    - adding, retiring or reprioritising use cases;
    - changing what a Scoped or Implemented demo does beyond its spec, or weakening an acceptance criterion;
    - adding, changing or retiring hub requirements;
    - accepting a change request the owner didn't ask for;
  - irreversible actions, such as deleting resources or data, rewriting Git history, or changing repository visibility.

  Record such a question in the parent issue and continue with independent work while it waits.
- **Hub-wide requirements** that apply to every demo or to the hub itself, such as languages, sign-in, design, or hosting, go into `docs/hub-requirements.md` with the `hub-requirement` skill, not into a use case spec. Technical choices that affect more than one use case get a decision record in `docs/decisions/`.
- **New use cases** get a spec directly. Use the `new-use-case` skill for a single idea, and the `workshop-to-use-cases` skill to turn a workshop into use cases. Both check first that the idea isn't already covered by an existing spec, because the same idea often comes up in several workshops.
- **Ideas for much later** go to `backlog/` as a short note, not a change request. If the user says an idea isn't for now, park it there.
- **Close the loop.** The pull request that implements a change also updates the spec, the hub requirements, the implementation plan, and any affected docs. Never close an issue while the spec still describes the old behavior.
- Keep `uc-NNN` and `HUB-NNN` IDs stable. Reference them in issues, pull requests, fixture folders, and workshop links. Use `hub` for work that spans the whole hub.
- **Issues, pull requests, and commits** must not contain customer names, internal information, or real data, even in a private repository.

## Technical conventions

- **Stack:** React with TypeScript and Vite in `src/frontends/hub/`, Python with FastAPI in `src/backends/hub-api/` (decision 0003). Frontend: `npm ci`, `npm run typecheck`, `npm run lint`, `npm test`, `npm run build`. Backend: `uv sync --locked`, `uv run --locked ruff check`, `uv run --locked ruff format --check`, `uv run --locked pytest`. Run locally with `uv run --locked python dev.py --presenter` after building the frontend (add `--live` for Live model calls through the azd environment's verified deployment, and `--preview` to list demos under construction). Details in [docs/README.md](../docs/README.md#local-foundation-checks). Release code changes with `azd deploy hub --no-prompt` from the repository root, following [the protected rollout](../docs/azure-setup.md#protected-rollout).
- **Containers:** Never use or require Docker Desktop. Build deployment images remotely with Azure Container Registry Tasks, with no automatic local fallback. Keep GitHub Actions checks on hosted Linux runners without Azure access (HUB-020, decisions 0007 and 0009).
- **Azure:** Infrastructure is Bicep deployed with `azd`. Default to Switzerland North and gpt-5.1 regional `Standard` (pay per token, Swiss processing). Only when no suitable Swiss option exists, obtain approval for a specific non-sensitive synthetic EU transfer and disclose it in the demo before and at the exact step (HUB-015, decision 0005). No Global or silent fallback. Name every resource group `rg-railway-hub-<environment>`, using the `azd` environment name (decision 0004). Where a task needs classification, regression, forecasting, or anomaly detection, consider classical machine learning in Azure Machine Learning instead of a language model. Take the location from parameters or environment, never hard-code it.
- **Authentication:** Use `DefaultAzureCredential` (or the language equivalent) with managed identity in Azure and the developer's `az login` locally. Don't use API keys or connection strings.
- **UI design:** Frontends must look deliberately designed, not generic. Use the `frontend-design` skill for any UI work.
- **Images and media:** Generate images whenever they make a demo or document clearer, without asking first, following the imagery rules in the hub profile. Add every image, video or audio file to the [asset register](../docs/assets/README.md) with its prompt and what to change when it's replaced, so the owner can swap it for their own (HUB-021).
- **Languages:** Demos support the languages listed in the hub profile. AI prompts and outputs must follow the language the user selects.
- **Perspectives:** Every use case shows one or more of the perspectives defined in the hub profile, and its spec says which. Every demo screen must make the current perspective visible, and AI prompts and outputs must follow the selected perspective. Frontend rules are in `.github/instructions/frontend.instructions.md`.
- **Current APIs:** Azure AI and Foundry SDKs change quickly. Before writing or changing Azure SDK, Foundry, or Bicep code, check current usage with the Microsoft Learn MCP server or the Azure skills when they're available, rather than relying on memory.

## Non-negotiable rules

- Never add real data of the kinds listed under "Data that must never appear" in the hub profile, even if de-identified, and never copy content from production systems. Fabricate all data, so the demos stay clear of personal data under the data protection law named in the profile.
- Never commit credentials, keys, or connection strings. Use managed identity or Key Vault references in code and infrastructure.
- Never commit, log, or write into issues, pull requests, or Copilot memory the identifiers of the Azure environment: subscription IDs, tenant IDs, or the object IDs of users. Keep them in the local, git-ignored `azd` environment (`.azure/<environment>/.env`).
- Demos must present AI output as decision support that a qualified person reviews, never as one of the protected decisions listed in the hub profile.
- Only the people set under "Who may sign in" in the hub profile may open the hub or call its APIs (HUB-011). Never add anonymous access or shared accounts.
