# Provisioning the hub's regional base

Provisioning creates the [regional base](implementation/hub-foundation.md#h3) in Switzerland North. These are billable Azure resources, not a running website. The [directory provisioning](implementation/hub-foundation.md#h4) and the [protected rollout](implementation/hub-foundation.md#h5) are separate steps. Never expose a placeholder app while sign-in isn't configured.

## Prepare a private environment

Use the normal deploying account, not a directory administrator. Install the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) and the [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd), and sign in with `az login` and `azd auth login` to the same tenant and account. The account needs rights to create the resource group and its resources, manage budgets and write role assignments with conditions. Contributor alone isn't enough.

From the repository root, select an existing local `azd` environment or create one with `azd env new`. Confirm the intended subscription privately. Keep these settings only in `.azure/<environment>/.env`, which Git ignores. Never post environment dumps, raw deployment output or identifiers in GitHub.

| Setting | Value |
| --- | --- |
| `AZURE_ENV_NAME`, `AZURE_SUBSCRIPTION_ID` | The selected environment and its subscription. The resource group is named `rg-railway-hub-<AZURE_ENV_NAME>`. |
| `AZURE_LOCATION` | `switzerlandnorth`. The template rejects other regions (HUB-015). |
| `HUB_BUDGET_EMAIL` | A monitored mailbox for spending alerts. No default; never put an address in the repository. |
| `HUB_BUDGET_AMOUNT` | A whole amount in the subscription's billing currency, at most 1000. Use the lower of 1,000 billing units and the conservative equivalent of CHF 1,000 (HUB-016). Check the currency and exchange rate monthly. |
| `HUB_BUDGET_START` | First day of the initial month, `YYYY-MM-01`. Keep the same value on later runs. |
| `HUB_MODEL_CAPACITY` | Optional regional capacity units, default 10. Confirm the available quota before increasing it. |

`azd` supplies the current user's `AZURE_PRINCIPAL_ID` during provisioning. This user can build images and is the initial local model evaluator. Don't override it with another person's identifier.

## Preview and provision

1. Check that the subscription supports resource-group budgets, regional gpt-5.1 `Standard` capacity and ACR Tasks. Run `azd provision --preview --no-prompt` first and inspect the changes privately. Stop if unexpected resources would be affected.
2. Run `azd provision --no-prompt`. The monthly budget alerts the configured recipient at 80% of the amount. **Alerts don't stop consumption.** Check Cost Management after provisioning and monthly, and suspend costly workloads, such as the model deployment, if spend approaches the ceiling.
3. Check the budget and recipient, the Swiss resource locations, the resource group name, and the model version and SKU. Confirm that the registry has no admin or anonymous access, the AI account and workspace disable local authentication, and only `ContainerAppSystemLogs` goes to the workspace. Check that the app identity can read the hub repository and call the model but can't push images. Allow time for role propagation.
4. Repeat the preview for the same environment and expect no changes. Record only sanitised results in the [parent issue](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1).

## Cleanup

Keep the presentation environment deployed (HUB-016). For a disposable environment only, check its resource group and contents first, then run `azd down` for that environment and review the prompt. Verify that charges stop. Soft-deleted AI resources may reserve names; don't purge them automatically. Entra objects created later have their own [lifecycle](decisions/0008-provisioning-presenter-access.md).
