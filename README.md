<div align="center">

# Azure AI Demo Hub for Swiss Railways

**Exploring how Azure AI and machine learning could support Swiss railway teams.**

![Azure AI](https://img.shields.io/badge/Azure%20AI-Foundry-0078D4?logo=microsoftazure&logoColor=white)
![Planned languages](https://img.shields.io/badge/planned-DE%20%C2%B7%20FR%20%C2%B7%20IT%20%C2%B7%20EN-555555)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-2E7D32)
![Status](https://img.shields.io/badge/use-demo%20only-6E7781)

[Use cases](use-cases/README.md) · [Hub requirements](docs/hub-requirements.md) · [Issues](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues) · [Documentation](docs/README.md) · [Workshops](workshops/README.md)

</div>

> [!IMPORTANT]
> **Synthetic data only.** For demonstration only. Not for operational, safety-critical or production use. AI output is decision support that a qualified person reviews.

## Start here

**Discovery stage.** The [first workshop](workshops/2026-12-22-swiss-rail-discovery/README.md) explores twelve questions, from confirming a trackside alarm and replanning trains and crews to diagnosing a faulty sensor. Read the [Swiss evidence](workshops/2026-12-22-swiss-rail-discovery/research.md) or compare [Azure options and reusable patterns](workshops/2026-12-22-swiss-rail-discovery/reuse.md). No demos have been scoped or built yet.

The hub is for engineers, data scientists, product managers and business teams. Business perspectives in the [hub profile](docs/hub-profile.md) will be decided with the first use cases. Presentation themes are independent of those perspectives. References to railway companies are illustrative and do not imply endorsement.

**Public repository, restricted application.** Only contribute material suitable for public release. Never include personal information, customer records, internal material or credentials, even in workshop notes, screenshots or Git history. Keep local settings in ignored `.env` or `.azure/` files. The future app and APIs will require an explicitly assigned Presenter role.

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

1. **Capture an idea.** Put rough workshop material in [workshops/](workshops/README.md). When an idea is ready to scope, create a spec from the [use case template](use-cases/_template.md) and add it to the [catalog](use-cases/README.md). Copilot first checks that no existing spec already covers the idea. If an idea is worth keeping but not for now, park it as a short note in the [backlog](backlog/README.md).
2. **Get the spec ready.** A readiness check answers the open questions and confirms that the acceptance criteria and synthetic cases are complete. The product owner then sets the spec to Scoped. Until a use case is Implemented, edit its spec directly for any change, even during the build.
3. **Plan.** Write an [implementation plan](docs/implementation/README.md): architecture, Azure services checked against current documentation, AI design, evaluation, and work packages. The product owner approves it. Choices that affect several demos get a [decision record](docs/decisions/README.md).
4. **Track and build.** Create a parent issue "Implement UC-NNN" with one task sub-issue per work package. Each task gets its own branch and a pull request that closes it.
5. **Verify and close.** Check every acceptance criterion in the default language and one other supported language and from each perspective, and post the evidence in the parent issue. Then set the spec to Implemented.
6. **Change it later.** After a use case is Implemented, behavior changes need a change request issue. For example: “For `uc-001`, add a second demo scenario. Keep the first scenario unchanged. Done when both scenarios run against synthetic inputs.” If a demo doesn't do what its spec says, open a bug instead.

**Requirements for the whole hub**, such as “every demo in all supported languages” or “only our employees can sign in”, go into the [hub requirements](docs/hub-requirements.md), not into a use case. Before the first demo, a hub foundation builds the shared app shell, sign-in, and infrastructure that every demo uses.

Use the same `uc-NNN` ID across specs, plans, issues, labels, and fixtures, and `hub` for shared work. Issues and pull requests must not contain customer names, internal information, or real data.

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
