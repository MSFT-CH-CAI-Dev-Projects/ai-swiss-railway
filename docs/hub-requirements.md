# Hub requirements

The spec of the hub itself. A [use case spec](../use-cases/README.md) says what one demo does. This file says what the whole hub and every demo in it must do or respect, for example languages, sign-in, design, and data rules. These are often called non-functional or general requirements.

- **IDs.** Each requirement has a stable `HUB-NNN` ID. Reference it in specs, implementation plans, issues, and pull requests. Never reuse an ID. Retire a requirement instead of deleting it.
- **Status.** Proposed (raised, not yet agreed), Agreed (in scope, every demo must meet it), Implemented (built and verified, with a link to the evidence), or Retired (no longer applies, with the reason).
- **Changes.** Until a requirement is Implemented, edit it here directly. After that, a change needs a change request issue with the label `hub`. Copilot handles both with the `hub-requirement` skill.
- **What, not how.** A requirement says what must be true and how we check it. How we build it is a [decision record](decisions/README.md). For example, "only our employees can sign in" is a requirement, and "use Microsoft Entra ID sign-in limited to our tenant" would be a decision.
- **Profile values.** Requirements refer to the values in the [hub profile](hub-profile.md), such as the languages, formats, and who may sign in, instead of repeating them.
- **Enforced in.** Each requirement names the Copilot instructions that make agents respect it. When a requirement changes, update those files in the same pull request.

HUB-001 to HUB-013 came with the hub template. The product owner confirmed them on 2026-12-22, together with the requirements behind the decisions adopted from the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/hub-requirements.md).

## Overview

| ID | Requirement | Category | Status |
| --- | --- | --- | --- |
| [HUB-001](#hub-001-synthetic-data-only) | Synthetic data only | Data and privacy | Agreed |
| [HUB-002](#hub-002-demo-notice-on-every-screen) | Demo notice on every screen | Data and privacy | Agreed |
| [HUB-003](#hub-003-ai-output-is-decision-support) | AI output is decision support | AI behaviour | Agreed |
| [HUB-004](#hub-004-source-linked-ai-findings) | Source-linked AI findings | AI behaviour | Agreed |
| [HUB-005](#hub-005-supported-languages) | Supported languages | Languages and perspectives | Agreed |
| [HUB-006](#hub-006-visible-perspective) | Visible perspective | Languages and perspectives | Agreed |
| [HUB-007](#hub-007-deliberately-designed-ui) | Deliberately designed UI | User experience | Agreed |
| [HUB-008](#hub-008-accessibility) | Accessibility | User experience | Agreed |
| [HUB-009](#hub-009-local-formats) | Local formats | User experience | Agreed |
| [HUB-010](#hub-010-one-hub-with-a-landing-page) | One hub with a landing page | User experience | Agreed |
| [HUB-011](#hub-011-restricted-sign-in) | Restricted sign-in | Access and security | Agreed |
| [HUB-012](#hub-012-no-secrets-identity-based-access-to-azure) | No secrets, identity-based access to Azure | Access and security | Agreed |
| [HUB-013](#hub-013-reproducible-deployment) | Reproducible deployment | Azure and operations | Agreed |
| [HUB-014](#hub-014-railway-presentation-themes) | Railway presentation themes | User experience | Agreed |
| [HUB-015](#hub-015-switzerland-first) | Switzerland first | Azure and operations | Agreed |
| [HUB-016](#hub-016-always-available-at-low-idle-cost) | Always available at low idle cost | Azure and operations | Agreed |
| [HUB-017](#hub-017-presenting-screens) | Presenting screens | User experience | Agreed |
| [HUB-018](#hub-018-no-usage-tracking) | No usage tracking | Data and privacy | Agreed |
| [HUB-019](#hub-019-disclosed-ai-made-content) | Disclosed AI-made content | Data and privacy | Agreed |
| [HUB-020](#hub-020-container-builds-without-docker-desktop) | Container builds without Docker Desktop | Azure and operations | Implemented |
| [HUB-021](#hub-021-replaceable-media) | Replaceable media | Data and privacy | Agreed |

## Data and privacy

### HUB-001: Synthetic data only

- **Requirement:** Everything the hub ships is fabricated, including fixtures, recorded runs, prompts, images and demo text. It contains none of the data listed under "Data that must never appear" in the hub profile, even if de-identified, and no content copied from production systems. Fixtures use fictional organisation names, never the real organisations listed in the profile. During a demo, the presenter may type their own text wherever a spec offers a text field, and that text may reach the hub's AI services like any other demo input.
- **Why:** Keeps the demos clear of personal data under the data protection law named in the hub profile, and lets presenters show them to any audience. The [presenters](hub-profile.md#identity) have no access to railway production data, so the hub doesn't guard against what they type.
- **How we check:** Every fixture folder in `data/synthetic/` has a README that explains how its data was made. Pull request reviews check new fixtures.
- **Status:** Agreed
- **Notes:** On 2026-12-23 the product owner allowed typed presenter text to reach the model, because only internal Microsoft presenters use the hub. Typed text still stays out of logs (HUB-018). [Decision 0012](decisions/0012-typed-presenter-text.md) sets how it reaches a model.
- **Enforced in:** `.github/copilot-instructions.md` (Before anything else, Non-negotiable rules), `.github/instructions/synthetic-data.instructions.md`, `.github/instructions/implementation.instructions.md`

### HUB-002: Demo notice on every screen

- **Requirement:** Every demo screen shows a visible "Synthetic demo data" notice. The hub shows the demo disclaimer from the hub profile.
- **Why:** The audience must never mistake a demo for a real system or real data.
- **How we check:** Screenshots of every demo screen in each language show the notice.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-018: No usage tracking

- **Requirement:** The hub records nothing about who uses it or what they do in a demo, beyond the operational logs Azure needs to run and troubleshoot it. There are no analytics or tracking scripts and no per-user telemetry.
- **Why:** The demos do not need usage analytics. Avoid collecting personal data about presenters.
- **How we check:** A review of the frontend and the infrastructure finds no analytics, tracking scripts or user-level telemetry, and no server-side store of demo actions.
- **Status:** Agreed
- **Notes:** A demo keeps its working state, such as the proposals a presenter accepted, in the browser session unless its spec says otherwise. Foundry traces of AI calls contain synthetic content only and no user identity.
- **Enforced in:** `.github/instructions/implementation.instructions.md`, `.github/instructions/frontend.instructions.md`

### HUB-019: Disclosed AI-made content

- **Requirement:** Synthetic content that was created with AI and not reviewed by a railway expert, such as fictional timetables, duty rosters, rules, consignment notes or decision dossiers, says so. Each fixture folder README states how the content was made and whether a domain expert reviewed it, and each demo shows a short statement to the audience in the selected language.
- **Why:** Synthetic railway material can look authoritative even when no railway specialist has checked it.
- **How we check:** Fixture READMEs state the method and the review status. Screenshots show the statement in each language.
- **Status:** Agreed
- **Notes:** If an expert reviews a fixture later, its README records who reviewed it (by role, not by name) and when, and the demo statement changes accordingly.
- **Enforced in:** `.github/instructions/synthetic-data.instructions.md`, `.github/instructions/frontend.instructions.md`

### HUB-021: Replaceable media

- **Requirement:** Images, video and audio may be AI-made wherever they make a demo or a document clearer, following the imagery in the hub profile. Every such file in the repository is listed in one central [asset register](assets/README.md) with where it is used and how it was made, and, for an AI-made file, its prompt or brief. The register says what else must change when someone replaces a file with their own, such as the ground truth of a camera still.
- **Why:** The product owner may later replace AI-made media with their own and must be able to find every file in one place. Agreed by the product owner on 2026-12-23.
- **How we check:** A backend test fails when a media file in the repository is missing from the register or a registered file no longer exists. Reviews check that new rows say what to change when replacing.
- **Status:** Agreed
- **Notes:** The product owner asked agents to generate images whenever they help, without asking first. Hub-wide images live in `docs/assets/`. Images a demo processes, such as UC-001's camera stills, stay with their fixture in `data/synthetic/` next to their ground truth, and the register links to them.
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/synthetic-data.instructions.md`, `.github/skills/frontend-design/SKILL.md`, `.github/skills/setup-hub/SKILL.md`

## AI behaviour

### HUB-003: AI output is decision support

- **Requirement:** The hub presents AI output as decision support that a qualified person reviews. Generated content is labelled as AI-generated, names the reviewing role for the current perspective (one of the typical reviewing roles in the hub profile), and offers an explicit step to review, edit, accept, or reject it. AI output is never presented as one of the protected decisions listed in the hub profile.
- **Why:** The demos must be credible and safe for the audience, and each use case spec names what the AI must never decide.
- **How we check:** Every AI result on every screen has the label, the reviewer role, and the review step.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md` (Non-negotiable rules), `.github/instructions/frontend.instructions.md`

### HUB-004: Source-linked AI findings

- **Requirement:** Every AI finding links to the place in the input it is based on, such as a page, a field, or a passage. Missing information is shown as missing and never filled in by guessing.
- **Why:** Reviewers can only trust and check a finding they can trace. Every use case's acceptance criteria require this.
- **How we check:** In each demo, open the source of every finding for the synthetic cases, including the case where the AI must find nothing.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/use-cases.instructions.md`, `.github/instructions/frontend.instructions.md`, `use-cases/_template.md` (Demo acceptance criteria)

## Languages and perspectives

### HUB-005: Supported languages

- **Requirement:** Every user-facing text is available in every supported language in the hub profile, and the presenter can switch the language at runtime. The profile's default language is used unless a use case spec says otherwise. AI prompts and output follow the selected language.
- **Why:** The audience works in these languages.
- **How we check:** Each screen switches language without losing the open case, and the AI output of at least one synthetic case is checked in the default language and one other supported language.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/implementation.instructions.md`

### HUB-006: Visible perspective

- **Requirement:** Every demo screen shows which perspective from the hub profile is active, with a label, an icon, and the perspective colour, never colour alone. A use case that supports more than one perspective has a switch that keeps the open case and language. AI prompts and output follow the selected perspective.
- **Why:** The perspectives are different sides of the same processes, and the audience must always know whose work the screen shows.
- **How we check:** Screenshots of each screen show the indicator. For use cases with more than one perspective, switching changes the content and the reviewer role together.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/implementation.instructions.md`

## User experience

### HUB-007: Deliberately designed UI

- **Requirement:** The hub looks deliberately designed, like a premium product website with the visual character set in the hub profile, not like a generic AI-generated UI. All screens use the shared design tokens and components, with no one-off colours, font sizes, or spacing.
- **Why:** The demos are shown to decision makers, and a polished experience makes the ideas credible.
- **How we check:** UI pull requests include screenshots and follow the `frontend-design` skill.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/skills/frontend-design/SKILL.md`

### HUB-008: Accessibility

- **Requirement:** The hub meets WCAG 2.2 level AA. It uses calm layouts, readable type, sufficient contrast, and never shows status by colour alone.
- **Why:** The audience includes people with different abilities, and accessibility is part of a credible design.
- **How we check:** An automated accessibility check and a keyboard-only walk-through of each new screen.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-009: Local formats

- **Requirement:** Dates, times, numbers, and currency follow the formats in the hub profile.
- **Why:** The demos must feel native to the audience.
- **How we check:** Screenshots of screens with dates, times, and amounts.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-010: One hub with a landing page

- **Requirement:** All demos live in one shared hub frontend unless a demo needs a separate app. A landing page lists each available demo with the perspectives it supports.
- **Why:** Presenters move between demos in one session, and the audience should see the whole range at a glance.
- **How we check:** The landing page lists every Implemented use case with its perspectives and opens it.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`, `src/frontends/README.md`

### HUB-014: Railway presentation themes

- **Requirement:** The presenter can switch between the two colour modes in the [hub profile](hub-profile.md#visual-character) on the landing page and in demos. Use colour names only, without linking a mode to a railway operator in the UI, code or documentation. Switching changes presentation only, never the language, open case, draft, business perspective, review role, data, AI behaviour or access rights.
- **Why:** Presenters can choose a palette without suggesting an affiliation or endorsement.
- **How we check:** Check the visible and accessible names in every language, the browser's saved choice and the presentation guidance. Switch modes with the keyboard during an open review and navigate to another demo. Verify the mode persists, switching back preserves the review, both modes meet HUB-008, and the demo notice and perspective remain visible. Use original assets only.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-017: Presenting screens

- **Requirement:** Every screen works on a laptop connected to a projector at 1920 × 1080 and on laptop screens from 1366 × 768 upwards, without horizontal scrolling or cut-off content. Tablets and phones don't need to be supported.
- **Why:** A presenter shows the demos from a laptop, often on a projector.
- **How we check:** Screenshots of each new screen at 1920 × 1080 and at 1366 × 768, in both presentation themes.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

## Access and security

### HUB-011: Restricted sign-in

- **Requirement:** Only the people set under "Who may sign in" in the hub profile can open the hub and call its APIs. Everyone else is refused. There is no anonymous access and no shared account.
- **Why:** Demos show ideas that aren't meant for everyone, and they run on paid Azure resources.
- **How we check:** An account that is allowed can sign in. An account that isn't allowed, for example a personal account or one from another organisation, is refused. A request to the API without a valid sign-in is rejected.
- **Status:** Agreed
- **Notes:** The hub runs in a Microsoft-managed demo tenant, because an app can't be registered in the Microsoft corporate tenant. At first, the only presenter is the hub owner. To let a colleague present, the hub owner adds them to the demo tenant and assigns the Presenter role. Customers see the demos through a presenter; letting them use a demo themselves would need a change to this requirement. Sign-in is built as described in [decision 0006](decisions/0006-sign-in-with-entra-id-and-user-assignment.md) and [decision 0008](decisions/0008-provisioning-presenter-access.md).
- **Enforced in:** `.github/copilot-instructions.md` (Non-negotiable rules), `.github/instructions/implementation.instructions.md`

### HUB-012: No secrets, identity-based access to Azure

- **Requirement:** No keys, connection strings, or other secrets appear in code, configuration, or infrastructure parameters. Services authenticate to Azure with Microsoft Entra ID: managed identities in Azure and the developer's own sign-in locally. Local key-based authentication is disabled on services that support it.
- **Why:** Keys leak, especially from repositories.
- **How we check:** GitHub secret scanning, and a review of the Bicep files for disabled local authentication and role assignments.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/implementation.instructions.md`, `.github/instructions/infra.instructions.md`

## Azure and operations

### HUB-013: Reproducible deployment

- **Requirement:** All Azure resources are defined as code and can be deployed to a new, empty environment from configuration alone. No Azure region or resource name is hard-coded.
- **Why:** Anyone on the team must be able to stand up their own copy of the hub for a presentation or for development.
- **How we check:** A deployment into a new environment succeeds without manual steps in the Azure portal.
- **Status:** Agreed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/infra.instructions.md`. Decision: [0001](decisions/0001-bicep-and-azd-for-infrastructure.md).

### HUB-015: Switzerland first

- **Requirement:** Deploy in Switzerland North and process demo data in Switzerland by default. Only when no suitable Swiss option exists may a specific step send **non-sensitive synthetic data only** to a verified EU processing destination, with the product owner's prior approval. This includes EU Data Zone inference even on a Swiss resource, and EU regional services. Global, unknown or unapproved processing is not an EU exception. Never silently fall back to another geography.
- **What the audience sees:** Before the first transfer and at each affected step, highlight the boundary in the selected language, in context, not just in documentation or a generic banner. Name the step and trigger, the service or model, the fields or files sent, what stays in Switzerland, the destination (EU Data Zone or the specific EU region), why Swiss processing isn't suitable and what returns or is retained. Distinguish possible EU processing from a known location; don't claim a particular datacentre for a zone. Mark the step in the result too. For automatic calls, show the notice before the action that starts them. A replay without a transfer must not imply a live call.
- **Why:** Where data is processed is one of the first questions Swiss railway companies ask, as operators of critical infrastructure. Even with synthetic data, the demos should show that the AI can run in Switzerland. Agreed by the product owner on 2026-12-22.
- **How we check:** Check the actual processing scope of every service and deployment type, not just the resource location. The spec marks each crossing in the workflow; the implementation plan records the Swiss alternatives, approval, deployment type, region, payload, processing and retention. Compare the synthetic request and its timing with the notice in all supported languages and both themes. Verify that Swiss-only runs show no false transfer and an unapproved destination cannot run.
- **Status:** Agreed
- **Notes:** AI in the hub doesn't only mean language models. Where a use case needs classification, regression, forecasting or anomaly detection, classical machine learning is welcome. Which models and services we use is decided in [decision 0005](decisions/0005-switzerland-north-and-ai-services.md).
- **Enforced in:** `.github/copilot-instructions.md` (Technical conventions), `.github/instructions/infra.instructions.md`, `.github/instructions/implementation.instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/use-cases.instructions.md`, `use-cases/_template.md`, `docs/implementation/_template.md`

### HUB-016: Always available at low idle cost

- **Requirement:** The hub stays deployed and compute scales to zero when idle. Total monthly Azure spend across all hub environments, including builds and AI calls, must not exceed CHF 1'000. This maximum takes precedence over availability. Alert at 80% of the budget (CHF 800 for the full amount).
- **Why:** Presenters need the demos at short notice, but most of the time nobody uses them. Agreed by the product owner on 2026-12-22, with the same ceiling as the sister healthcare hub. The limit is a ceiling, and lower costs are better.
- **How we check:** Verify zero idle replicas, the resource-group budgets, recipients and 80% alerts. Each implementation plan estimates the monthly cost its new services and capacity add. Before adding one that could bring the total near the maximum, ask the product owner. Check actual costs after deployment and monthly. A [Cost Management budget](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets) is a delayed warning, not a spending cutoff.
- **Status:** Agreed
- **Notes:** The product owner decided on 2026-12-23 to control the maximum with the 80% budget alert and a monthly review of actual spend, without an automatic spending stop. The first request after an idle period takes a few seconds longer while the app starts, so open the hub shortly before a meeting.
- **Enforced in:** `.github/instructions/infra.instructions.md`, `.github/instructions/hub-docs.instructions.md`, `docs/implementation/_template.md`, `.github/skills/implement-use-case/SKILL.md`

### HUB-020: Container builds without Docker Desktop

- **Requirement:** No hub workflow uses or requires Docker Desktop. Deployment images are built in Azure. Developers can build and test the frontend and backend without a local container runtime.
- **Why:** The development workflow must work on machines where Docker Desktop is not licensed for use. Agreed by the product owner on 2026-12-22.
- **How we check:** Build and deploy from a machine without a container runtime. Confirm the remote build and the deployed image digest match. If the remote build is unavailable, report the failure without starting a local build. Pull request checks run on hosted runners without Azure access.
- **Status:** Implemented ([foundation evidence](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1#issuecomment-7986045268))
- **Notes:** [Decision 0009](decisions/0009-remote-container-builds.md) distinguishes deployment images from disposable CI images.
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/implementation.instructions.md`, `.github/instructions/infra.instructions.md`

## Open questions

Questions that may become requirements. Settle them with the product owner, at the latest during the hub foundation.

None. The product owner confirmed HUB-015 to HUB-019 on 22.12.2026. No EU processing exception is approved for UC-001 to UC-005.
