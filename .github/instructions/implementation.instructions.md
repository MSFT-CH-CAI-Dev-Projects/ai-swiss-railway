---
applyTo: "src/**,infra/**"
---

# Implementation

- Before changing behavior, identify the use case spec, its implementation plan in `docs/implementation/`, and the issue that drive the change. If none of them covers the requested behavior, follow the request handling in `.github/copilot-instructions.md` first.
- Work on one issue at a time: a Task sub-issue of an implementation, a Bug, or a small change request. Use a branch `uc-NNN/short-name` (or `hub/short-name`) and a pull request that closes the issue. Follow the `implement-use-case` skill, or the `change-request` skill for change requests.
- Meet the hub requirements in `docs/hub-requirements.md` and follow the accepted decisions in `docs/decisions/`. If you need a choice that affects more than one use case, propose a decision record first.
- Protect the hub app and every API so that only the people set under "Who may sign in" in `docs/hub-profile.md` can use them (HUB-011). Never add anonymous endpoints.
- Keep every route behind the presenter check in `src/backends/hub-api/src/hub_api/access.py`. Don't assume Easy Auth names Entra `aad`: the check corroborates the provider from `auth_typ`, the `X-MS-CLIENT-PRINCIPAL-IDP` header, the issuer and the audience, then always requires the tenant and the exact `Presenter` role. `HUB_ENTRA_APP_ID` (sign-in app) and `AZURE_CLIENT_ID` (managed identity) are different identities. Never weaken the tenant or role check to fix a 401.
- Link new frontends, backends, and infrastructure modules from the relevant spec's Implementation links section and from its implementation plan.
- Load demo data from `data/synthetic/` rather than embedding large fixtures in source.
- Backend endpoints that produce AI output take the selected language and perspective (a perspective ID from `docs/hub-profile.md`) as explicit parameters, and prompts use both. Don't infer the perspective from other data.
- Build tool-calling agents as in decision 0011: an Agent Framework `Agent` in the backend on the shared regional model, read-only code tools, limits on turns, tool calls, tokens and time, and an in-memory trace returned to the browser. Validate every ID the model returns before use. Replay and Offline modes make no model call.
- Text a presenter types may reach the model (HUB-001), but only as quoted data in the user message, never in system instructions or tool definitions. Cap its length, validate everything the model derives from it in code, and keep it out of logs (decision 0012). Don't add guards against presenters typing sensitive data; the presenters in the hub profile have none.
- Call models only through the shared client in `src/backends/hub-api/src/hub_api/model.py`. It verifies the endpoint and deployment against Azure's control plane (region, model version, `Standard` SKU) before any Live call and leaves Live off on any mismatch. Bound every call by output tokens and a deadline, and keep request URLs, resource IDs, prompts and outputs out of logs.
- Authenticate to Azure with `DefaultAzureCredential` (or the language equivalent). Keep keys, connection strings, and other secrets out of source and infrastructure parameters.
- Don't record who uses the hub or what they do in a demo: no analytics, no per-user telemetry, no server-side store of demo actions, and no user identity in logs or AI traces. Keep only necessary operational diagnostics (HUB-018).
- Bind each processing step to its approved service, geography and payload. Reject unknown or unapproved destinations; never silently reroute. A necessary, owner-approved EU step sends only non-sensitive synthetic fields and must match the notice shown before the call (HUB-015).
- Never use or require Docker Desktop. Run npm and uv directly for development, and build deployment images remotely as described in decision 0009 (HUB-020).
- Read Azure endpoints and deployment names from configuration or environment variables, not hard-coded values.
- Document architecture, setup, and deployment changes in `docs/` and update maintained diagrams in `docs/diagrams/` when the architecture changes.
