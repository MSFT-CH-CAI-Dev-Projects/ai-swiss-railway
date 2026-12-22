---
applyTo: "src/**,infra/**"
---

# Implementation

- Before changing behavior, identify the use case spec, its implementation plan in `docs/implementation/`, and the issue that drive the change. If none of them covers the requested behavior, follow the request handling in `.github/copilot-instructions.md` first.
- Work on one issue at a time: a Task sub-issue of an implementation, a Bug, or a small change request. Use a branch `uc-NNN/short-name` (or `hub/short-name`) and a pull request that closes the issue. Follow the `implement-use-case` skill, or the `change-request` skill for change requests.
- Meet the hub requirements in `docs/hub-requirements.md` and follow the accepted decisions in `docs/decisions/`. If you need a choice that affects more than one use case, propose a decision record first.
- Protect the hub app and every API so that only the people set under "Who may sign in" in `docs/hub-profile.md` can use them (HUB-011). Never add anonymous endpoints.
- Link new frontends, backends, and infrastructure modules from the relevant spec's Implementation links section and from its implementation plan.
- Load demo data from `data/synthetic/` rather than embedding large fixtures in source.
- Backend endpoints that produce AI output take the selected language and perspective (a perspective ID from `docs/hub-profile.md`) as explicit parameters, and prompts use both. Don't infer the perspective from other data.
- Authenticate to Azure with `DefaultAzureCredential` (or the language equivalent). Keep keys, connection strings, and other secrets out of source and infrastructure parameters.
- Don't record who uses the hub or what they do in a demo: no analytics, no per-user telemetry, no server-side store of demo actions, and no user identity in logs or AI traces (HUB-018).
- Never use or require Docker Desktop. Run npm and uv directly for development, and build deployment images remotely as described in decision 0009 (HUB-020).
- Read Azure endpoints and deployment names from configuration or environment variables, not hard-coded values.
- Document architecture, setup, and deployment changes in `docs/` and update maintained diagrams in `docs/diagrams/` when the architecture changes.
