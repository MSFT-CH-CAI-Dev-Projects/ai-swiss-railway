# 0001: Bicep and the Azure Developer CLI for infrastructure

**Status:** Accepted

**Date:** Template default

**Related:** [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-013](../hub-requirements.md#hub-013-reproducible-deployment)

This decision comes with the hub template. If this hub needs a different approach, write a new decision that supersedes it.

## Context

The hub deploys Azure AI services and the apps that use them. Anyone on the team must be able to deploy their own copy from the repository, without manual steps in the Azure portal and without secrets.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Bicep with the Azure Developer CLI (`azd`) | Azure-native and supports new resource types and API versions immediately. `azd` provisions and deploys the apps in one command and handles environments. Many Azure AI samples use it. Azure Verified Modules are available. | Azure only. |
| Terraform | Works across clouds and is widely known. | Needs a separate state store. New Azure features can arrive later. Doesn't deploy app code. |
| Scripts using the Azure CLI | Quick to start. | Hard to repeat reliably and to review. |

## Decision

We define all infrastructure in Bicep under `infra/` and deploy it with `azd` through `azure.yaml` at the repository root. The hub only targets Azure, and this is the most direct and best-documented path for Azure AI demos.

## Consequences

- `infra/main.bicep` is the entry point. The location comes from a parameter, never a fixed region.
- Use Azure Verified Modules where they exist, and set `disableLocalAuth: true` on services that support it.
- The conventions are in [infra.instructions.md](../../.github/instructions/infra.instructions.md).
