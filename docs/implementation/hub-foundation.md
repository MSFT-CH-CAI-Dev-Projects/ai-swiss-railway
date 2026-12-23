# Implementation plan: Hub foundation

**Status:** Implemented ([verification evidence and owner sign-off, 23.12.2026](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1#issuecomment-7986045268)). Approved by the product owner on 22.12.2026 ([#8](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/8)).

**Spec:** [Hub requirements](../hub-requirements.md)

**Parent issue:** [#1](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1)

**Hub requirements:** [HUB-001 to HUB-020](../hub-requirements.md#overview). The [verification table](#verification) separates checks possible on the shell from those that need the first real demo.

**Decisions:** [0001 infrastructure](../decisions/0001-bicep-and-azd-for-infrastructure.md), [0002 workflow](../decisions/0002-specs-in-repo-work-in-github-issues.md), [0003 stack](../decisions/0003-react-and-fastapi-stack.md), [0004 hosting](../decisions/0004-azure-container-apps-hosting.md), [0005 AI and region](../decisions/0005-switzerland-north-and-ai-services.md), [0006 sign-in](../decisions/0006-sign-in-with-entra-id-and-user-assignment.md), [0007 CI](../decisions/0007-ci-in-github-actions-manual-deployment.md), [0008 presenter provisioning](../decisions/0008-provisioning-presenter-access.md) and [0009 remote builds](../decisions/0009-remote-container-builds.md).

## Summary

A presenter signs in once, chooses a language and a presentation theme, and opens an available demo. One Azure Container App serves both the React frontend and the FastAPI backend, so opening a source document is subject to the same access check as opening the hub. The foundation reuses the proven design of the [Swiss healthcare demo hub foundation](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/implementation/hub-foundation.md), adapted to this hub's perspectives, themes, resource group naming and cost ceiling. Until the first demo is built, the hub shows an honest empty catalog rather than links to unfinished demos.

## Architecture

The frontend in `src/frontends/hub/`, the backend in `src/backends/hub-api/` and the image recipe in `infra/Dockerfile` share one CI workflow in `.github/workflows/ci.yml`. Every check runs without a container runtime and without Azure access.

### Shell design brief

- **Surface and audience:** A showcase for a presenter sharing the hub on a projector, followed by a compact workspace for the selected demo.
- **Message:** Explore a fictional railway case from the Infrastructure or Transport perspective. Show only working demos, and distinguish an empty catalog from a failed request.
- **Primary action:** Choose a demo, then switch perspective without losing the case. The navigation holds the language switch and the RED / GREEN colour switch (HUB-014) with its «Independent demo» note. Follow the [design system](../../.github/skills/frontend-design/reference.md) and its [presentation themes](../../.github/skills/frontend-design/reference.md#presentation-themes-hub-014).

### Components

```mermaid
flowchart LR
    P["Presenter's browser"] -->|"HTTPS"| Auth
    T["Existing: demo Entra tenant"] <--> Auth
    subgraph RG["New: rg-railway-hub-&lt;env&gt;"]
        subgraph App["One Container App"]
            Auth["Built-in sign-in"] --> Gate["FastAPI: require Presenter"]
            Gate --> Web["Built React app and assets"]
            Gate --> API["/api: catalog, then demo routes"]
        end
        Registry["Private registry"]
        Logs["Log Analytics"]
        Model["Regional gpt-5.1"]
    end
    Dev["Owner: azd"] -->|"Graph hook"| T
    Dev -->|"Submit source"| Build["ACR Tasks"]
    Build -->|"Build and push"| Registry
    Registry -->|"Identity-based pull"| App
    App -->|"Platform events only"| Logs
    API -.->|"First used by the first demo"| Model
```

### Request boundary

- Configure Container Apps authentication for the tenant-specific v2 issuer, this application's audience and `RedirectToLoginPage` with Entra. Register only the exact HTTPS callback `https://<app-host>/.auth/login/aad/callback`. Enable ID tokens only, with no client secret, no access-token request and no anonymous exclusions.
- The redirect policy applies to all paths. Set `login.cookieExpiration` to `FixedTime` with a one-hour lifetime, so a removed presenter loses access at the latest one hour after removal. Use `fetch` with `redirect: "manual"` on same-origin API routes; on `opaqueredirect` or 401, clear demo state and navigate to sign-in. Keep 403 distinct. An administrator without `Presenter` sees no hub content.
- One guard runs before API routing, static files and the single-page app fallback. It trusts `X-MS-CLIENT-PRINCIPAL` only because built-in authentication controls the sole ingress. It requires the configured tenant and the exact `Presenter` role on every request, rejects missing or malformed identity (401) and wrong tenant or role (403), and never logs the principal. Unknown `/api` routes stay API errors. Health checks use TCP probes, not a public route.
- The production process requires the platform-provided `CONTAINER_APP_NAME` and the same `AZURE_TENANT_ID` and sign-in application ID (`HUB_ENTRA_APP_ID`) as Easy Auth. `HUB_ENTRA_APP_ID` is the app registration's client ID; the managed identity's `AZURE_CLIENT_ID` is a different identity, used only to reach Azure services. Easy Auth may name Entra in more than one way, so the guard corroborates the provider from `auth_typ`, the provider header, the issuer and the audience, as described in the [request boundary docs](../README.md#deployed-request-boundary). For local development only, a separate entry point binds to loopback and accepts an explicitly enabled fixed test presenter. The deployed image excludes it.

### Provisioning order

1. The owner runs `azd provision` with the root `azure.yaml` and `infra/main.bicep`. It creates `rg-railway-hub-<environment>` ([decision 0004](../decisions/0004-azure-container-apps-hosting.md)) and the shared resources. Names inside the group come from a `resourceToken`, every resource is tagged with `azd-env-name`, and the location comes from `AZURE_LOCATION`. An environment outside Switzerland North is rejected.
2. A `postprovision` hook runs the [directory provisioning](../decisions/0008-provisioning-presenter-access.md). It derives the app host from the provisioning outputs (app name and environment default domain) before the app exists, creates or verifies the single-tenant registration, the `Presenter` app role and the enterprise application with assignment required, and reads back the exact callback and assignments. It verifies that the deploying account owns both directory objects. A repeat run makes no directory writes.
3. The owner submits an allowlisted source context to [ACR Tasks](../decisions/0009-remote-container-builds.md). `.azure/`, credentials, environment files, test fixtures and repository history are never uploaded; the rollout checks the submitted file list against the allowlist. Only the build operator can push to the hub repository in the registry; the app identity can only pull. The new image digest goes to `azd deploy`. A failed build stops the rollout and leaves the running digest unchanged, with no local fallback.
4. Every deployment passes a release gate before a revision is exposed. On first creation, ingress stays internal. The gate reads back the auth configuration (enabled, Entra provider, required sign-in, no excluded paths, issuer, client ID, audience, one-hour fixed cookie) and the verified directory setup (exact callback, assignment required, `Presenter` grants). Only then is external HTTPS enabled for the same image. Later deployments run the same gate first; on drift, they restrict ingress and stop.
5. Repeat provisioning for presenter changes, and the remote build and deployment for code changes. Deleting the resource group doesn't delete the Entra objects; the runbook documents their cleanup.

## Azure services

Checked on 22.12.2026 against Microsoft Learn and this subscription's provider locations and model catalog (`az provider show`, `az cognitiveservices model list -l switzerlandnorth`). All regional resources are offered in Switzerland North. Availability doesn't reserve capacity.

| Service | Purpose in the hub | Region and availability (checked on) | Authentication |
| --- | --- | --- | --- |
| [Container Apps](https://learn.microsoft.com/azure/container-apps/scale-app) | Consumption plan, one active revision, HTTP scaling from 0 to 2 replicas, [TCP probes](https://learn.microsoft.com/azure/container-apps/health-probes). | Switzerland North, 22.12.2026 | [Built-in Entra sign-in](https://learn.microsoft.com/azure/container-apps/authentication-entra) |
| [Container Registry](https://learn.microsoft.com/azure/container-registry/container-registry-rbac-abac-repository-permissions) with [ACR Tasks](https://learn.microsoft.com/azure/container-registry/container-registry-quickstart-task-cli) | Basic registry, remote builds, no admin account or anonymous pull. | Switzerland North, 22.12.2026 | The app's user-assigned [managed identity](https://learn.microsoft.com/azure/container-apps/managed-identity-image-pull) pulls; the owner builds with Azure roles. |
| [Log Analytics](https://learn.microsoft.com/azure/container-apps/log-options) | Only `ContainerAppSystemLogs` through diagnostic settings, no console or request logs (HUB-018). | Switzerland North, 22.12.2026 | Workspace local auth disabled. |
| [Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability) | `AIServices` S0 with gpt-5.1 `2025-11-13`, [regional Standard, pay per token](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types), small configurable capacity. First used by a demo, not by the shell. | Switzerland North, Swiss processing, 22.12.2026 | Local auth disabled; the app identity gets Cognitive Services OpenAI User on this account only. |
| [Microsoft Entra ID](https://learn.microsoft.com/entra/identity-platform/howto-restrict-your-app-to-a-set-of-users) | Named presenters with the `Presenter` role, user assignment required. | Tenant-wide, 22.12.2026 | Delegated owner sign-in at provisioning; platform session cookie at runtime. |
| [Cost Management](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets) | Monthly resource-group budget of CHF 1,000 (HUB-016), alerting at 80% actual spend. | Resource-group scope, 22.12.2026 | Owner with budget write access. |

Pin Azure Verified Module versions and check the API versions they emit when H3 is built. Record them in `infra/README.md`.

## Data and contracts

- **Catalog:** `GET /api/demos` returns a list of available demo descriptors. `id` selects a registered frontend route and translation keys. `perspectives` is a non-empty subset of `infrastructure`, `transport`. An empty list is a valid result, unlike a failed request. The first deployment returns `[]`; the example below is a component test, not a published entry.

```json
[
  { "id": "uc-001", "perspectives": ["infrastructure", "transport"] }
]
```

- **Shell:** `src/frontends/hub/` owns the translations (`de` by default, `fr`, `it`, `en`), Swiss formatting helpers, design tokens for both themes, the notices and the review controls. The landing page lists the supported perspectives, not a current one. On demo routes one sticky indicator or switch changes the content, accent, icon and reviewing role together. Language, theme and perspective changes don't remount the open case.
- **Preferences:** The browser stores the language and colour mode (`red` or `green`) locally. Replace obsolete mode values with the default on load (HUB-014). These preferences are not tracking (HUB-018).
- **Session:** Demo data stays in the current tab's memory and is cleared on reset or sign-out. No analytics, profile endpoint, server session database or identifiable access logs.
- **Failures:** Only allowlisted operational codes go to the console, without request details or identifiers. Access logs and SDK payload logging are off. The presenter sees a translated failure message.
- **Configuration:** Endpoints and deployment names come from the environment. Tenant, subscription and user identifiers stay in the ignored `.azure/<environment>/.env`, never in templates, command output, screenshots or CI.

## AI design

The shell has no prompt or inference endpoint. It passes the selected language and perspective explicitly to each demo. The first integration is specified in the first use case's plan. No demo can present unreviewed output as a decision.

## Evaluation

| Case | Expected result | How we check |
| --- | --- | --- |
| No published demos vs failed catalog request | A translated empty state vs a distinct retryable error. | Vitest and Playwright with controlled responses. |
| Single- and dual-perspective test descriptors | Correct indicator or switch; case and language survive changes. | Test-only component harness, never a published entry. |
| Theme switch during an open case | Theme changes, case, language and perspective stay; choice survives a reload. | Playwright in both themes. |
| Absent, invalid, unassigned and assigned principals | Only the assigned presenter gets the page, files and API response. | Parameterised FastAPI tests, then signed-in checks in Azure. |

## Work packages

One `hub` Task and one pull request per row, in order. CI runs without an Azure login. The foundation ports the healthcare hub's tested code where it fits, so the request boundary is built together with the skeleton.

| # | Work package | Done when | Issue |
| --- | --- | --- | --- |
| <a name="h1"></a>H1 | Skeleton, request boundary and CI | Locked npm and uv projects build and test on a developer machine without a container runtime or Azure login. `src/backends/hub-api/` protects the catalog, deep links, assets and API errors, with tests for the role matrix, API vs page routing and the catalog's perspectives. GitHub Actions runs TypeScript, ESLint, Vitest, Vite build, Ruff and pytest on every pull request and on `main`. On the hosted Linux runner only, it also builds a disposable image and checks that it starts, excludes the local stand-in and denies unsigned requests. | [#2](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/2) |
| <a name="h2"></a>H2 | Multilingual shell with railway themes | Using `frontend-design`, the landing page, catalog states, language switch, theme switch, perspective indicator and switch, demo and synthetic data notices, review controls and Swiss formatting exist. Playwright covers empty, error and test entries in all four languages and both themes at 1366 × 768 and 1920 × 1080, including keyboard and accessibility checks. | [#3](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/3) |
| <a name="h3"></a>H3 | Regional base | Root `azure.yaml` and `infra/main.bicep` define the resource group `rg-railway-hub-<environment>`, registry, identity, roles, Container Apps environment, logs, model and budget. CI builds and lints every Bicep entry point; tests check the naming, the Switzerland North guard, disabled local auth and the absence of secrets. | [#4](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/4) |
| <a name="h4"></a>H4 | Directory provisioning | The `postprovision` hook from [0008](../decisions/0008-provisioning-presenter-access.md) creates or verifies the registration, role and assignments, Simulated Graph tests show that a repeat run makes no writes, and cover ambiguous targets, denied operations, removal and delayed replication. The hub gets no directory write permission. | [#5](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/5) |
| <a name="h5"></a>H5 | Protected rollout | The owner provisions an empty environment, ACR Tasks builds the image from the checked allowlisted context, and the release gate exposes its digest behind sign-in. The gate also checks that the backend's `AZURE_TENANT_ID` and `HUB_ENTRA_APP_ID` match Easy Auth's tenant and client ID, and an assigned presenter's interactive sign-in reaches the hub. Registry roles give the build operator write and the app identity read-only access. A failed build or gate leaves the running digest unchanged. A live repeat provision makes no directory writes, and a code-only redeploy succeeds without a container runtime. | [#6](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/6) |
| <a name="h6"></a>H6 | Verification and runbook | `docs/azure-setup.md` documents setup, rollout, presenter changes, teardown and cost response. The Stack line in `.github/copilot-instructions.md` lists the verified build, run and test commands. The checks below pass, with sanitised evidence in the parent issue. | [#7](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/7) |

H5 and the Azure parts of H6 need the owner's Azure and tenant permissions and run only with the product owner present.

## Verification

Post the results in the `hub` parent issue. The foundation is signed off and Implemented when all foundation checks pass, except checks the product owner defers to the first demo with a tracking issue. Only the requirements assigned to the foundation become Implemented then; the others stay Agreed until the first demo is verified, including any deferred checks.

| Requirement | Foundation check (shell) | Closed by the first demo |
| --- | --- | --- |
| HUB-001, HUB-019 | Test entries use only fictional data. The shell shows the translated unreviewed-content statement. | Each fixture folder README states how the content was made and whether a domain expert reviewed it. |
| HUB-002 | The demo disclaimer and the synthetic data notice appear on the landing page and every test-only demo route, in all four languages. | The notice on every screen of the demo. |
| HUB-003, HUB-004 | The shared review component shows the AI label, names the reviewing role and requires an explicit review action. | Live AI findings with source links, and the case where the AI finds nothing. |
| HUB-005, HUB-006, HUB-010 | All four languages, the empty catalog, a failed catalog, and test entries with one and two perspectives. Switching language or perspective keeps a test case open. | A working catalog entry for every implemented demo, with AI output in the selected language and perspective. |
| HUB-007, HUB-008, HUB-009, HUB-017 | Screenshots at 1366 × 768 and 1920 × 1080 in every language and both themes. Tokens, overflow, contrast, focus order, keyboard-only use and WCAG 2.2 AA. Swiss examples for date, time, numbers and `CHF 1'250.50`. | The demo's own screens. |
| HUB-014 | Check colour-only labels and identifiers in all languages, including the browser preference and production assets. Switch modes by keyboard during a test case, then navigate and reload. The mode persists; switching preserves the case, draft, review state, language and perspective. Both modes pass HUB-008, and the switch states that the hub is independent. | The demo in both modes. |
| HUB-011 | A deep link, an asset and an API call signed out, as the owner, and as an unassigned tenant account. Only the platform supplies trusted claims, and `Presenter` arrives. In an isolated environment with an authorised test account: grant, then remove; a new sign-in is refused at once, and an existing session ends within the one-hour cookie lifetime. Then restore owner-only access. | Demo API routes behind the same guard. The unassigned-account refusal and the grant-and-remove check, deferred by the product owner on 23.12.2026 ([#19](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/19)); HUB-011 stays Agreed until they pass. |
| HUB-012, HUB-013, HUB-015 | Secret scanning and compiled Bicep; deployment into an empty environment without portal edits. Identity-based pull, local auth disabled, Switzerland North locations, `rg-railway-hub-<environment>` and the exact model SKU. | Verify each service's processing scope. For any future EU step, verify prior approval and the step-specific disclosure against the actual transfer. No exception for the first five demos. |
| HUB-016 | Zero replicas after idle, then the app wakes. Confirm the combined monthly maximum of CHF 1'000, allocated budgets in billing currency, 80% alerts, recipients and spend to date in Cost Management. | Recheck the cost bound before adding each workload and review actual spend monthly. |
| HUB-018 | Inspect the frontend bundle and the Bicep for analytics scripts, tracking calls and log destinations. Running app output and network traffic show no principal data, request bodies or server-side demo history. | Demo API routes and AI calls. |
| HUB-020 | Local checks run without a container runtime. From such a machine, the ACR run and the deployed digest match. A failed build leaves no local fallback or stale deployment. CI needs no Azure access. | Foundation |

H6 runs the foundation checks; the first demo's verification closes the rest.

## Risks

- **Permission and claim differences:** The first protected rollout must prove the real role claim mapping and the delegated Graph permissions. On a missing role or denied operation, stop; never weaken the guard or give the app directory rights.
- **Cold start and spend:** Open the hub before a presentation. A budget is a delayed warning, not a cap. Limit replicas and model capacity. The owner checks actual spend after each deployment and monthly in Cost Management, and suspends costly workloads, such as the model deployment, before the CHF 1,000 ceiling is at risk.
- **Theme assets:** Use original artwork and layouts, without operator names, logos, pictograms or proprietary fonts (HUB-014). Review screenshots of both modes before sign-off.
- **Model lifecycle:** Recheck capacity before provisioning. A replacement model needs a new decision and evaluation; no silent switch to a Data Zone or Global deployment (HUB-015).

## Open points

- **Deferred access checks:** On 23.12.2026 the product owner deferred the unassigned-account refusal and the grant-and-remove check of HUB-011 until the first demos are built ([#19](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/19)). HUB-011 stays Agreed until they pass.
- **Cost control:** The product owner chose the 80% budget alert plus a monthly review of actual spend, without an automatic spending stop (HUB-016). Each use case plan estimates the monthly cost it adds.
