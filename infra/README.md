# Azure infrastructure

Infrastructure is written in Bicep and deployed with the Azure Developer CLI (`azd`) through [azure.yaml](../azure.yaml) at the repository root ([decision 0001](../docs/decisions/0001-bicep-and-azd-for-infrastructure.md)). The [setup guide](../docs/azure-setup.md) covers local settings, preview, provisioning and cleanup. Never commit credentials, secrets or environment identifiers.

- [main.bicep](main.bicep) is the subscription-scope entry point. It creates the resource group `rg-railway-hub-<environment>` ([decision 0004](../docs/decisions/0004-azure-container-apps-hosting.md)) and accepts only Switzerland North (HUB-015). [main.bicepparam](main.bicepparam) reads the selected `azd` environment at deployment time.
- [regional.bicep](regional.bicep) creates the group-scoped budget, managed identity, registry, Log Analytics workspace, Container Apps environment and regional gpt-5.1 `Standard` deployment. The budget precedes billable resources.
- [access.bicep](access.bicep) grants the runtime and the developer only the roles this workload needs. Its GUIDs are public built-in role definitions, not environment identifiers.
- [directory/provision.py](directory/provision.py) runs after provisioning to configure the dedicated Entra application, its service principal, the `Presenter` role and direct user assignments ([decision 0008](../docs/decisions/0008-provisioning-presenter-access.md)). It runs on the operator's machine and isn't part of the app image.
- [Dockerfile](Dockerfile) is the image recipe. Provisioning this base doesn't build or deploy the app.
- [rollout.py](rollout.py) checks the target before provisioning and gates the [protected rollout](../docs/azure-setup.md#protected-rollout). [hub.bicepparam](hub.bicepparam) supplies the ACR digest and environment bindings to [hub.bicep](hub.bicep). The app starts with internal ingress; only a verified revision is promoted to external HTTPS.

The templates pin [Azure Verified Modules](https://azure.github.io/Azure-Verified-Modules/) and disable their telemetry. The workspace and budget are direct resources, so no shared keys are read and the budget stays at resource-group scope.

Checked on 22.12.2026 with Bicep 0.47.16, from the compiled template:

| Area | Pinned module or direct resource | API version of the resources created |
| --- | --- | --- |
| Resource group | `avm/res/resources/resource-group:0.4.4` | `Microsoft.Resources/resourceGroups` 2025-04-01 |
| Identity | `avm/res/managed-identity/user-assigned-identity:0.6.0` | `Microsoft.ManagedIdentity/userAssignedIdentities` 2024-11-30 |
| Registry | `avm/res/container-registry/registry:0.13.3` | `Microsoft.ContainerRegistry/registries` 2025-06-01-preview |
| Container Apps environment | `avm/res/app/managed-environment:0.17.1` | `Microsoft.App/managedEnvironments` 2026-01-01, `Microsoft.Insights/diagnosticSettings` 2021-05-01-preview |
| Protected app | `avm/res/app/container-app:0.23.1` | [Microsoft.App/containerApps](https://learn.microsoft.com/azure/templates/microsoft.app/2026-01-01/containerapps) and [authConfigs](https://learn.microsoft.com/azure/templates/microsoft.app/2026-01-01/containerapps/authconfigs) 2026-01-01 |
| AI account and model | `avm/res/cognitive-services/account:0.19.3` | `Microsoft.CognitiveServices/accounts` 2025-06-01, `accounts/deployments` 2026-05-01 |
| Workspace | Direct resource | `Microsoft.OperationalInsights/workspaces` 2023-09-01 |
| Budget | Direct resource | `Microsoft.Consumption/budgets` 2024-08-01 |
| Role assignments | Direct resources in `access.bicep` | `Microsoft.Authorization/roleAssignments` 2022-04-01 |

To reproduce [CI](../.github/workflows/ci.yml) from the repository root with the Bicep CLI and Python 3:

```sh
for file in infra/*.bicep; do
  bicep build "$file" --stdout > /dev/null
  bicep lint "$file" --no-restore
done
python3 -m unittest discover -s infra/tests
uv run --locked --project src/backends/hub-api ruff check infra
uv run --locked --project src/backends/hub-api ruff format --check infra
uv run --locked --project infra/directory python -m unittest discover -s infra/directory/tests
```

The first build restores the public modules. The tests compile parameters with fabricated values and simulate Graph, ACR, Container Apps and sign-in responses; no check signs in or provisions resources. Never redirect real compiled parameters into tracked files.
