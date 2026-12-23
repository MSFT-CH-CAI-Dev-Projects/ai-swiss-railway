<div align="center">

<img src="docs/assets/readme-hero.jpg" alt="A fictional silver passenger train crosses a stone viaduct in a Swiss alpine valley beneath a network of glowing AI connections" width="100%">

# <img src="docs/assets/swiss-flag.svg" alt="Swiss flag" height="32"> Azure AI Demo Hub for Swiss Railways 🚆🏔️🤖

**Hands-on demos that show Swiss railway teams how Azure AI and machine learning could support their everyday work, from a trackside alarm to the workshop floor and the boardroom.**

![Azure AI](https://img.shields.io/badge/Azure%20AI-Foundry-0078D4?logo=microsoftazure&logoColor=white)
![Planned languages](https://img.shields.io/badge/planned%20languages-DE%20%7C%20FR%20%7C%20IT%20%7C%20EN-DA291C)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-2E7D32)
![Status](https://img.shields.io/badge/use-demo%20only%2C%20not%20operational-6E7781)
![Stage](https://img.shields.io/badge/stage-discovery-8250DF)

[Use cases](use-cases/README.md) · [Workshops](workshops/README.md) · [Hub requirements](docs/hub-requirements.md) · [Issues](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues) · [Documentation](docs/README.md)

</div>

> [!IMPORTANT]
> **Synthetic data only.** For demonstration only. Not for operational, safety-critical or production use. AI output is decision support that a qualified person reviews. This hub is not affiliated with, sponsored by or endorsed by any railway company.

The hub is for engineers, data scientists, product managers and business teams. Each demo shows the work from one or both sides that Swiss railway law separates: the **Infrastructure** view of the teams that run the network, track and operations control, and the **Transport** view of the teams that run trains, crews, passengers and freight. Every demo screen shows which perspective is active. The [hub profile](docs/hub-profile.md#perspectives) defines both, and the [domain primer](docs/domain-primer.md) explains the Swiss railway system for newcomers.

## 🚦 Where we are

**Discovery.** [Workshop 1](workshops/2026-12-22-swiss-rail-discovery/README.md) ([Deutsch](workshops/2026-12-22-swiss-rail-discovery/README.de.md)) collects 25 ideas. Ideas 1–13 rest on public Swiss evidence and earlier prototypes. Ideas 14–25 are [envisioning](workshops/2026-12-22-swiss-rail-discovery/envisioning.md) ([Deutsch](workshops/2026-12-22-swiss-rail-discovery/envisioning.de.md)): adapted from earlier projects to show current Azure capabilities, with the railway need left open. They group into five stories:

| Story | What the audience would see | Ideas |
| --- | --- | --- |
| 🚧 **Operations** | An alarm on a mountain line becomes an incident. The AI checks the snapshot, proposes reroutes, replacement buses, crew reliefs and on-call crews, and catches an outdated traveller notice. A person approves every step. | 10, 11, 12, 1, 14, 19 |
| 🧑‍🦽 **Passenger service** | A closure moves the bus stop and a lift fails. Drafts in four languages are corrected, and a spoken question reveals a missing accessibility confirmation. Lost property, delay compensation, staff training with an avatar and an excursion assistant extend the story. | 1, 2, 3, 16, 17, 23, 24 |
| 🔧 **Engineering** | Two similar temperature excursions: is it the climate-control unit or the sensor? Machine learning, evidence and uncertainty become visible, ending with a dictated handover. Switch diagnostics, spare parts and diagnostics that never leave the depot extend the story. | 6, 7, 20, 21, 25 |
| 🚚 **Freight** | A late international freight train: which terminal handover is at risk, which consignment note does not match the train, and which damage photos are missing? | 5, 15, 22 |
| 🏛️ **Leadership** | A management committee member questions a fictional investment dossier. Every answer cites a page, and the assistant never recommends an option. A planner compares timetable variants by village. | 13, 18 |

Connections, engineering works and alpine assets (ideas 4, 8 and 9) remain separate options. Read the [Swiss evidence](workshops/2026-12-22-swiss-rail-discovery/research.md) ([Deutsch](workshops/2026-12-22-swiss-rail-discovery/research.de.md)) or compare [earlier prototypes and Azure options](workshops/2026-12-22-swiss-rail-discovery/reuse.md) ([Deutsch](workshops/2026-12-22-swiss-rail-discovery/reuse.de.md)). No demos have been built yet.

**Hub foundation.** The [hub profile](docs/hub-profile.md), [hub requirements](docs/hub-requirements.md) and [decisions](docs/decisions/README.md) describe the shared setup: React and FastAPI on Azure Container Apps in Switzerland North, sign-in with Microsoft Entra ID, and remote container builds. The shared [hub foundation](docs/implementation/hub-foundation.md) is built and deployed ([#1](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1)): the presenter check, the multilingual shell with the RED and GREEN modes, the Swiss regional base in Bicep and presenter provisioning run behind Entra sign-in in Switzerland North. The first demo, [UC-001](use-cases/uc-001-line-blockage-response.md), is next.

**First specs.** The [use case catalog](use-cases/README.md) tracks five use cases:

| ID | Use case | Perspectives | Priority |
| --- | --- | --- | --- |
| UC-001 | [Line-blockage response](use-cases/uc-001-line-blockage-response.md) | Infrastructure and Transport | 9/10 |
| UC-002 | [Passenger information during disruption](use-cases/uc-002-disruption-passenger-information.md) | Transport | 8/10 |
| UC-003 | [Rolling-stock fault investigation](use-cases/uc-003-rolling-stock-fault-investigation.md) | Transport | 7/10 |
| UC-004 | [Freight document and dangerous-goods check](use-cases/uc-004-freight-documents-dangerous-goods.md) | Transport | 6/10 |
| UC-005 | [Decision dossier consultation](use-cases/uc-005-decision-dossier-consultation.md) | Infrastructure | 7/10 |

All five specs are **Scoped**, not yet implemented. UC-001 hands approved incident facts to UC-002. UC-005 starts with text only. None needs an EU processing exception. Under [HUB-015](docs/hub-requirements.md#hub-015-switzerland-first), any future exception must be justified, approved and clearly identified in the demo at the exact step where non-sensitive synthetic data leaves Switzerland.

## 🎨 RED and GREEN modes

The header offers two [presentation modes](docs/hub-requirements.md#hub-014-railway-presentation-themes). **RED** pairs signal red with white and charcoal. **GREEN** pairs lime accents with deep blue controls. Both use the hub's own artwork and layout. Switching modes changes only the colours, not the language, perspective, open case, AI behaviour or access rights.

## 🔒 Public repository, restricted application

Only contribute material suitable for public release. Never include personal information, customer records, internal material or credentials, even in workshop notes, screenshots or Git history. Keep local settings in ignored `.env` or `.azure/` files. The app and its APIs require an explicitly assigned Presenter role.

## 🗂️ Repository layout

| Location | What goes there |
| --- | --- |
| 📋 [use-cases/](use-cases/README.md) | One current business and demo specification per use case. |
| 🗃️ [backlog/](backlog/README.md) | Ideas parked for a much later time. Not planned and not worked on until promoted. |
| 🖥️ [src/frontends/](src/frontends/README.md) | The hub UI and any independently runnable demo frontends. |
| ⚙️ [src/backends/](src/backends/README.md) | APIs, workflows, and Azure AI integration code. |
| ☁️ [infra/](infra/README.md) | Azure infrastructure as code (Bicep, deployed with `azd`). |
| 🧪 [data/synthetic/](data/synthetic/README.md) | Synthetic fixtures and scenario inputs consumed by demos or tests. |
| 💡 [workshops/](workshops/README.md) | Envisioning sessions: sketches, brainstorms, draft diagrams, and disposable sample data. |
| 📚 [docs/](docs/README.md) | Hub-wide documentation, including the [hub profile](docs/hub-profile.md), architecture, and diagrams. |
| 🧭 [docs/hub-requirements.md](docs/hub-requirements.md) | Requirements that every demo must meet, such as languages, sign-in, and design, with stable `HUB-NNN` IDs. |
| ⚖️ [docs/decisions/](docs/decisions/README.md) | Decision records for choices that affect several demos, such as the stack or sign-in. |
| 🗺️ [docs/implementation/](docs/implementation/README.md) | One implementation plan per use case: architecture, Azure services, AI design, and work packages. |
| 🎫 [GitHub Issues](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues) | The work: one parent issue per use case with a task per work package, plus change requests and bugs, labelled `uc-NNN` or `hub`. |

## 🔁 How we work

**Files record what is true; issues track the work.** Specs, hub requirements, decisions, and implementation plans live in this repository. Implementation work, change requests, and bugs are [GitHub Issues](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues). We link between them instead of copying ([decision 0002](docs/decisions/0002-specs-in-repo-work-in-github-issues.md)).

```mermaid
flowchart LR
    A["💡 Workshop idea"] --> B["📋 Use case spec<br/>Draft"]
    A -. not now .-> F["🗃️ Backlog"]
    F -. promote later .-> B
    B --> R["✋ Readiness check<br/>Scoped"]
    R --> P["✋ Implementation plan"]
    P --> I["🎫 Issues<br/>parent + tasks"]
    I --> D["🛠️ Build<br/>one PR per task"]
    D --> V["✋ Verify<br/>Implemented"]
    V -. later change .-> C["🔄 Change request issue"]
    C --> D
    H["🧭 Hub requirements<br/>and decisions"] -.-> P
```

1. **Capture an idea.** Put rough workshop material, in English and German, in [workshops/](workshops/README.md). When an idea is ready to scope, create a spec from the [use case template](use-cases/_template.md) and add it to the [catalog](use-cases/README.md). Copilot first checks that no existing spec already covers the idea. If an idea is worth keeping but not for now, park it as a short note in the [backlog](backlog/README.md).
2. **Get the spec ready.** A readiness check answers the open questions and confirms that the acceptance criteria and synthetic cases are complete. The product owner then sets the spec to Scoped, or a review agent does so where the owner has delegated it ([decision 0010](docs/decisions/0010-delegated-reviews-and-reserved-decisions.md)). Until a use case is Implemented, edit its spec directly for any change, even during the build.
3. **Plan.** Write an [implementation plan](docs/implementation/README.md): architecture, Azure services checked against current documentation with their monthly cost, AI design, evaluation, and work packages. The product owner, or a review agent under decision 0010, approves it. Choices that affect several demos get a [decision record](docs/decisions/README.md).
4. **Track and build.** Create a parent issue "Implement UC-NNN" with one task sub-issue per work package. Each task gets its own branch and a pull request that closes it.
5. **Verify and close.** Check every acceptance criterion in German and one other language and from each perspective, and post the evidence in the parent issue. Then set the spec to Implemented.
6. **Change it later.** After a use case is Implemented, behavior changes need a change request issue. For example: “For `uc-001`, add a night-time rockfall alarm as a second scenario. Keep the fallen-tree scenario unchanged. Done when both scenarios run against synthetic inputs and the image check answers ‘cannot tell’ where the snapshot is too dark.” If a demo doesn't do what its spec says, open a bug instead.

**Requirements for the whole hub**, such as “every demo in German, French, Italian and English” or “only presenters with an assigned role can sign in”, go into the [hub requirements](docs/hub-requirements.md), not into a use case. Before the first demo, a hub foundation builds the shared app shell, sign-in, and infrastructure that every demo uses.

Use the same `uc-NNN` ID across specs, plans, issues, labels, and fixtures, and `hub` for shared work. The repository is public, so issues and pull requests must not contain customer names, internal information, or real data.

## 🤖 Working with GitHub Copilot

Copilot follows this workflow without being reminded:

- [.github/copilot-instructions.md](.github/copilot-instructions.md) applies to every request and points Copilot to the hub profile.
- [.github/instructions/](.github/instructions/) adds folder-specific rules, such as UI and Bicep conventions, only when Copilot works on matching files.
- [.github/skills/](.github/skills/) guides Copilot through setting up the hub, turning workshops into use cases without duplicates, adding a use case, implementing a use case stage by stage, capturing hub requirements, handling change requests, parking backlog ideas, and designing the frontend.
- [.github/ISSUE_TEMPLATE/](.github/ISSUE_TEMPLATE/) and the [pull request template](.github/pull_request_template.md) give issues and pull requests the same structure, whether Copilot or a person creates them.

Update these files if the workflow changes.

**Recommended setup:**

- **VS Code:** Accept the recommended extensions when prompted. The Azure MCP extension also installs the [Azure Skills plugin](https://github.com/microsoft/azure-skills), which adds Azure and Foundry skills plus the Azure and Foundry MCP servers. Start the Microsoft Learn and Playwright MCP servers from [.vscode/mcp.json](.vscode/mcp.json) so Copilot can check current Azure documentation and test demos in a browser.
- **Copilot CLI:** Install the Azure Skills plugin with `/plugin marketplace add microsoft/azure-skills` and `/plugin install azure@azure-skills`. Add the Microsoft Learn and Playwright MCP servers with `/mcp add`, using the settings in [.vscode/mcp.json](.vscode/mcp.json).
- **Azure access:** Sign in with `az login` and `azd auth login`. The Azure MCP servers need Node.js 18 or later.

## 📄 License and security

This project is licensed under the [MIT License](LICENSE). To report a security vulnerability, follow the [security policy](SECURITY.md) instead of opening a public issue.
