# Hub documentation

Use this folder for material shared across the hub: the [hub profile](hub-profile.md) with the industry, perspectives, languages, and rules, the [domain primer](domain-primer.md) that introduces the industry to engineers new to it, plus audience and goals, presenter guidance, architecture, development setup, and Azure deployment or operations. Link to the [use case catalog](../use-cases/README.md) for current demo scopes rather than copying them here.

How the hub is built and run:

- [Hub requirements](hub-requirements.md): what every demo and the hub itself must do, such as languages, sign-in, and design.
- [Decisions](decisions/README.md): the choices that affect several demos, and why we made them.
- [Implementation plans](implementation/README.md): how each use case is built, with links to its GitHub issues.
- [Design system](design-system.md): the landing page, theme, language and perspective controls, and review panels.
- [Azure setup](azure-setup.md): private configuration, budget alert, regional provisioning, presenter access and cleanup.

Keep maintained diagrams in [diagrams](diagrams/README.md). Drafts from envisioning sessions belong in [workshops](../workshops/README.md).

## Local foundation checks

Use Node.js 24 with npm, Python 3.12 and uv. From the repository root, run each block in a separate shell. No Azure login, Docker Desktop or local container engine is needed (HUB-020).

```sh
cd src/frontends/hub
npm ci
npm run typecheck
npm run lint
npm test
npm run build
npx playwright install chromium
npm run test:browser
```

```sh
cd src/backends/hub-api
uv sync --locked
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pytest
uv build --wheel
```

[Hub CI](../.github/workflows/ci.yml) runs the same checks on every pull request. It also builds the [combined image](../infra/Dockerfile) on a hosted Linux runner and checks that it starts, excludes the development entry point and denies unsigned requests. It never publishes an image. [Release builds](decisions/0009-remote-container-builds.md) use Azure Container Registry Tasks, not a developer machine.

## Running the hub locally

Build the frontend first with the commands above. From `src/backends/hub-api/`, run `uv run --locked python dev.py --presenter` and open [the hub](http://127.0.0.1:8000/). Switch between German, French, Italian and English and between the two presentation themes in the header. An empty catalog is expected until the first demo is available. Rebuild after frontend changes.

The Playwright suite starts its own loopback server on port 4173. It exercises the catalog states, both themes and both perspectives with [test-only registrations](../src/frontends/hub/tests/browser/fixture.tsx), which aren't included in the deployed image.

The [development entry point](../src/backends/hub-api/dev.py) binds only to `127.0.0.1`. Without `--presenter` it returns 401. With the flag it uses one fixed fictional presenter, ignores incoming identity headers and grants no Azure permissions. Don't forward the port or expose it through a tunnel. Stop it with Ctrl+C.

Demos run in Replay and Offline without Azure. Add `--live` to allow Live model calls with your own `az login`: the entry point reads the account and deployment from the selected `azd` environment, verifies them against Azure's control plane as the deployed app does, and leaves Live off if anything doesn't match. Your account needs the operator's inference role from provisioning.

## Deployed request boundary

The [production entry point](../src/backends/hub-api/src/hub_api/main.py) must run only behind Container Apps built-in authentication ([decision 0006](decisions/0006-sign-in-with-entra-id-and-user-assignment.md)). The platform authenticates users, checks the issuer and audience, and supplies the [identity headers](https://learn.microsoft.com/azure/container-apps/authentication#access-user-claims-in-application-code). The backend doesn't validate a token itself. It denies every request without the Container Apps environment marker, a valid `AZURE_TENANT_ID` and the sign-in application's client ID in `HUB_ENTRA_APP_ID`. That is not the managed identity's `AZURE_CLIENT_ID`. Never expose the application port directly.

The [presenter check](../src/backends/hub-api/src/hub_api/access.py) runs before the API, the frontend files and the page fallback (HUB-011). Missing or malformed identity returns 401; the wrong tenant or a missing `Presenter` role returns 403. Only page routes fall back to `index.html`; missing assets and unknown API routes stay errors. Responses aren't cached, and diagnostics omit claims, identifiers and request data (HUB-018).

Don't assume that Easy Auth always names Entra `aad`. The check validates the whole trusted identity context:

- When present, the [issuer and audience](https://learn.microsoft.com/entra/identity-platform/id-token-claims-reference) must be the tenant's v2 issuer and the sign-in application. Conflicting values are refused.
- `auth_typ` may name Entra directly (`aad` or `AzureActiveDirectory`). A missing or generic scheme needs the Entra [provider header](https://learn.microsoft.com/azure/app-service/configure-authentication-user-identities) `X-MS-CLIENT-PRINCIPAL-IDP` or the exact issuer. An unfamiliar scheme needs at least two matches among the provider header, issuer and audience.
- Another built-in provider, such as Google, or a conflicting provider header is refused.
- None of these signals replaces the tenant and exact `Presenter` role checks. Never weaken those to resolve a 401.
