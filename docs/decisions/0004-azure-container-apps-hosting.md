# 0004: Azure Container Apps hosting

**Status:** Accepted

**Date:** 2026-12-22

**Related:** [HUB-010](../hub-requirements.md#hub-010-one-hub-with-a-landing-page), [HUB-011](../hub-requirements.md#hub-011-restricted-sign-in), [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-013](../hub-requirements.md#hub-013-reproducible-deployment), [HUB-015](../hub-requirements.md#hub-015-switzerland-first), [HUB-016](../hub-requirements.md#hub-016-always-available-at-low-idle-cost), [decision 0003](0003-react-and-fastapi-stack.md)

## Context

The hub must stay deployed, scale to zero when idle, stay below its cost ceiling and run in Switzerland North (HUB-015, HUB-016). The product owner agreed to adopt the hosting of the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/decisions/0004-azure-container-apps-hosting.md) and set a naming convention for resource groups.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| One container app that serves the built frontend and the API from the same address | One sign-in session, no cross-origin setup, no tokens in the browser, one image to build. | Frontend and backend deploy together. |
| Two container apps, frontend and API | Separate scaling and deployment. | Cross-origin settings, passing the sign-in to the API, two cold starts. |
| Azure App Service | Simple and well known. | No scale to zero on dedicated plans. |
| Azure Static Web Apps with a separate API | Made for single-page apps. | Not available in a Swiss region (checked for the healthcare hub on 2026-12-21). |
| Azure Kubernetes Service | Full control. | Far more than a demo hub needs; no cheap scale to zero. |

## Decision

We host the hub on Azure Container Apps (consumption plan) in Switzerland North, as one container app. The FastAPI backend serves the API under `/api` and the built React app for every other path. The app has a minimum of zero replicas and a small maximum.

Every Azure resource group of the hub is named `rg-railway-hub-<environment>`, where `<environment>` is the `azd` environment name, for example `rg-railway-hub-dev`. Resources inside the group are named from a `resourceToken` as before.

## Consequences

- When the app has scaled to zero, there are no compute charges. The first request after an idle period waits a few seconds while a replica starts.
- Images are built in an Azure Container Registry ([decision 0009](0009-remote-container-builds.md)). Logs go to a Log Analytics workspace. The app pulls images and calls Azure services with a managed identity.
- A demo that needs its own app, for example a long-running agent worker, gets its own container app in the same environment and resource group.
- Checked on 2026-12-22 in the hub's subscription: the `Microsoft.App` provider is registered and offers container apps in Switzerland North. Sources: [Billing in Azure Container Apps](https://learn.microsoft.com/azure/container-apps/billing), [Set scaling rules in Azure Container Apps](https://learn.microsoft.com/azure/container-apps/scale-app).
