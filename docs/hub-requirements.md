# Hub requirements

The spec of the hub itself. A [use case spec](../use-cases/README.md) says what one demo does. This file says what the whole hub and every demo in it must do or respect, for example languages, sign-in, design, and data rules. These are often called non-functional or general requirements.

- **IDs.** Each requirement has a stable `HUB-NNN` ID. Reference it in specs, implementation plans, issues, and pull requests. Never reuse an ID. Retire a requirement instead of deleting it.
- **Status.** Proposed (raised, not yet agreed), Agreed (in scope, every demo must meet it), Implemented (built and verified, with a link to the evidence), or Retired (no longer applies, with the reason).
- **Changes.** Until a requirement is Implemented, edit it here directly. After that, a change needs a change request issue with the label `hub`. Copilot handles both with the `hub-requirement` skill.
- **What, not how.** A requirement says what must be true and how we check it. How we build it is a [decision record](decisions/README.md). For example, "only our employees can sign in" is a requirement, and "use Microsoft Entra ID sign-in limited to our tenant" would be a decision.
- **Profile values.** Requirements refer to the values in the [hub profile](hub-profile.md), such as the languages, formats, and who may sign in, instead of repeating them.
- **Enforced in.** Each requirement names the Copilot instructions that make agents respect it. When a requirement changes, update those files in the same pull request.

The template comes with these requirements as Proposed. The `setup-hub` skill walks through them with the product owner and sets each confirmed one to Agreed.

## Overview

| ID | Requirement | Category | Status |
| --- | --- | --- | --- |
| [HUB-001](#hub-001-synthetic-data-only) | Synthetic data only | Data and privacy | Proposed |
| [HUB-002](#hub-002-demo-notice-on-every-screen) | Demo notice on every screen | Data and privacy | Proposed |
| [HUB-003](#hub-003-ai-output-is-decision-support) | AI output is decision support | AI behaviour | Proposed |
| [HUB-004](#hub-004-source-linked-ai-findings) | Source-linked AI findings | AI behaviour | Proposed |
| [HUB-005](#hub-005-supported-languages) | Supported languages | Languages and perspectives | Proposed |
| [HUB-006](#hub-006-visible-perspective) | Visible perspective | Languages and perspectives | Proposed |
| [HUB-007](#hub-007-deliberately-designed-ui) | Deliberately designed UI | User experience | Proposed |
| [HUB-008](#hub-008-accessibility) | Accessibility | User experience | Proposed |
| [HUB-009](#hub-009-local-formats) | Local formats | User experience | Proposed |
| [HUB-010](#hub-010-one-hub-with-a-landing-page) | One hub with a landing page | User experience | Proposed |
| [HUB-011](#hub-011-restricted-sign-in) | Restricted sign-in | Access and security | Proposed |
| [HUB-012](#hub-012-no-secrets-identity-based-access-to-azure) | No secrets, identity-based access to Azure | Access and security | Proposed |
| [HUB-013](#hub-013-reproducible-deployment) | Reproducible deployment | Azure and operations | Proposed |
| [HUB-014](#hub-014-railway-presentation-themes) | Railway presentation themes | User experience | Agreed |

## Data and privacy

### HUB-001: Synthetic data only

- **Requirement:** The hub uses fabricated data only. It contains none of the data listed under "Data that must never appear" in the hub profile, even if de-identified, and no content copied from production systems. Fixtures use fictional organisation names, never the real organisations listed in the profile.
- **Why:** Keeps the demos clear of personal data under the data protection law named in the hub profile, and lets presenters show them to any audience.
- **How we check:** Every fixture folder in `data/synthetic/` has a README that explains how its data was made. Pull request reviews check new fixtures.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md` (Non-negotiable rules), `.github/instructions/synthetic-data.instructions.md`

### HUB-002: Demo notice on every screen

- **Requirement:** Every demo screen shows a visible "Synthetic demo data" notice. The hub shows the demo disclaimer from the hub profile.
- **Why:** The audience must never mistake a demo for a real system or real data.
- **How we check:** Screenshots of every demo screen in each language show the notice.
- **Status:** Proposed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

## AI behaviour

### HUB-003: AI output is decision support

- **Requirement:** The hub presents AI output as decision support that a qualified person reviews. Generated content is labelled as AI-generated, names the reviewing role for the current perspective (one of the typical reviewing roles in the hub profile), and offers an explicit step to review, edit, accept, or reject it. AI output is never presented as one of the protected decisions listed in the hub profile.
- **Why:** The demos must be credible and safe for the audience, and each use case spec names what the AI must never decide.
- **How we check:** Every AI result on every screen has the label, the reviewer role, and the review step.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md` (Non-negotiable rules), `.github/instructions/frontend.instructions.md`

### HUB-004: Source-linked AI findings

- **Requirement:** Every AI finding links to the place in the input it is based on, such as a page, a field, or a passage. Missing information is shown as missing and never filled in by guessing.
- **Why:** Reviewers can only trust and check a finding they can trace. Every use case's acceptance criteria require this.
- **How we check:** In each demo, open the source of every finding for the synthetic cases, including the case where the AI must find nothing.
- **Status:** Proposed
- **Enforced in:** `.github/instructions/use-cases.instructions.md`, `.github/instructions/frontend.instructions.md`, `use-cases/_template.md` (Demo acceptance criteria)

## Languages and perspectives

### HUB-005: Supported languages

- **Requirement:** Every user-facing text is available in every supported language in the hub profile, and the presenter can switch the language at runtime. The profile's default language is used unless a use case spec says otherwise. AI prompts and output follow the selected language.
- **Why:** The audience works in these languages.
- **How we check:** Each screen switches language without losing the open case, and the AI output of at least one synthetic case is checked in the default language and one other supported language.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/implementation.instructions.md`

### HUB-006: Visible perspective

- **Requirement:** Every demo screen shows which perspective from the hub profile is active, with a label, an icon, and the perspective colour, never colour alone. A use case that supports more than one perspective has a switch that keeps the open case and language. AI prompts and output follow the selected perspective.
- **Why:** The perspectives are different sides of the same processes, and the audience must always know whose work the screen shows.
- **How we check:** Screenshots of each screen show the indicator. For use cases with more than one perspective, switching changes the content and the reviewer role together.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/instructions/implementation.instructions.md`

## User experience

### HUB-007: Deliberately designed UI

- **Requirement:** The hub looks deliberately designed, like a premium product website with the visual character set in the hub profile, not like a generic AI-generated UI. All screens use the shared design tokens and components, with no one-off colours, font sizes, or spacing.
- **Why:** The demos are shown to decision makers, and a polished experience makes the ideas credible.
- **How we check:** UI pull requests include screenshots and follow the `frontend-design` skill.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/frontend.instructions.md`, `.github/skills/frontend-design/SKILL.md`

### HUB-008: Accessibility

- **Requirement:** The hub meets WCAG 2.2 level AA. It uses calm layouts, readable type, sufficient contrast, and never shows status by colour alone.
- **Why:** The audience includes people with different abilities, and accessibility is part of a credible design.
- **How we check:** An automated accessibility check and a keyboard-only walk-through of each new screen.
- **Status:** Proposed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-009: Local formats

- **Requirement:** Dates, times, numbers, and currency follow the formats in the hub profile.
- **Why:** The demos must feel native to the audience.
- **How we check:** Screenshots of screens with dates, times, and amounts.
- **Status:** Proposed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

### HUB-010: One hub with a landing page

- **Requirement:** All demos live in one shared hub frontend unless a demo needs a separate app. A landing page lists each available demo with the perspectives it supports.
- **Why:** Presenters move between demos in one session, and the audience should see the whole range at a glance.
- **How we check:** The landing page lists every Implemented use case with its perspectives and opens it.
- **Status:** Proposed
- **Enforced in:** `.github/instructions/frontend.instructions.md`, `src/frontends/README.md`

### HUB-014: Railway presentation themes

- **Requirement:** The presenter can switch between the two railway-inspired themes in the hub profile on the landing page and in demos, instead of a light/dark switch. This changes presentation only, never the language, open case, draft, business perspective, review role, data, AI behaviour or access rights.
- **Why:** Presenters can tailor the visual setting to the audience while demonstrating the same workflow.
- **How we check:** Switch themes with the keyboard during an open review and navigate to another demo. Verify the theme persists, switching back preserves the review, both themes meet HUB-008, and the demo notice and perspective remain visible. Neither theme may imply an official service or use unauthorised assets.
- **Status:** Agreed
- **Enforced in:** `.github/instructions/frontend.instructions.md`

## Access and security

### HUB-011: Restricted sign-in

- **Requirement:** Only the people set under "Who may sign in" in the hub profile can open the hub and call its APIs. Everyone else is refused. There is no anonymous access and no shared account.
- **Why:** Demos show ideas that aren't meant for everyone, and they run on paid Azure resources.
- **How we check:** An account that is allowed can sign in. An account that isn't allowed, for example a personal account or one from another organisation, is refused. A request to the API without a valid sign-in is rejected.
- **Status:** Proposed
- **Notes:** How to implement it, for example the Microsoft Entra ID setup, is decided in a decision record during the hub foundation. That decision must check whether registering an app in the organisation's tenant needs internal approval.
- **Enforced in:** `.github/copilot-instructions.md` (Non-negotiable rules), `.github/instructions/implementation.instructions.md`

### HUB-012: No secrets, identity-based access to Azure

- **Requirement:** No keys, connection strings, or other secrets appear in code, configuration, or infrastructure parameters. Services authenticate to Azure with Microsoft Entra ID: managed identities in Azure and the developer's own sign-in locally. Local key-based authentication is disabled on services that support it.
- **Why:** Keys leak, especially from repositories.
- **How we check:** GitHub secret scanning, and a review of the Bicep files for disabled local authentication and role assignments.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/implementation.instructions.md`, `.github/instructions/infra.instructions.md`

## Azure and operations

### HUB-013: Reproducible deployment

- **Requirement:** All Azure resources are defined as code and can be deployed to a new, empty environment from configuration alone. No Azure region or resource name is hard-coded.
- **Why:** Anyone on the team must be able to stand up their own copy of the hub for a presentation or for development.
- **How we check:** A deployment into a new environment succeeds without manual steps in the Azure portal.
- **Status:** Proposed
- **Enforced in:** `.github/copilot-instructions.md`, `.github/instructions/infra.instructions.md`. Decision: [0001](decisions/0001-bicep-and-azd-for-infrastructure.md).

## Open questions

Questions that may become requirements. Settle them with the product owner, at the latest during the hub foundation.

- **Region and data residency:** Must the hub run in a specific Azure region, for example in the hub's country? Check which candidate Azure AI services are offered there.
- **Availability and cost:** Does the hub run all the time, or is it deployed before a presentation and removed afterwards? Is there a monthly cost limit?
- **Presenting setting:** Which devices and screen sizes must work, for example a laptop on a projector or a tablet?
- **Usage data:** What, if anything, may the hub record about its use?
