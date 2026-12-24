# Provisioning and deploying the railway hub

Provisioning creates the [regional base](implementation/hub-foundation.md#h3) in Switzerland North and then runs the [directory hook](implementation/hub-foundation.md#h4). These are billable Azure resources and a sign-in configuration, not a running website. The [protected rollout](implementation/hub-foundation.md#h5) is a separate step. Never expose a placeholder app while sign-in isn't configured.

## Prepare a private environment

Use the normal deploying account, not a directory administrator. Install the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), the [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd), uv and Python 3.12. The hook uses a POSIX shell (Linux, macOS or WSL). Sign in with `az login` and `azd auth login` to the same tenant and account. To reuse the Azure CLI session instead, run `azd config set auth.useAzCliAuth true` once. The account needs rights to create the resource group and its resources, manage budgets and write role assignments with conditions. Contributor alone isn't enough.

From the repository root, select an existing local `azd` environment or create one with `azd env new`. Confirm the intended subscription privately. The subscription and deploying user must be in the **demo tenant**: this deployment uses the subscription tenant for Easy Auth. If they differ, stop before provisioning. Never register the app in a corporate tenant to work around the check. Keep these settings only in `.azure/<environment>/.env`, which Git ignores. Never post environment dumps, raw deployment output or identifiers in GitHub.

| Setting | Value |
| --- | --- |
| `AZURE_ENV_NAME`, `AZURE_SUBSCRIPTION_ID` | The selected environment and its subscription. The resource group is named `rg-railway-hub-<AZURE_ENV_NAME>`. |
| `AZURE_LOCATION` | `switzerlandnorth`. The template rejects other regions (HUB-015). |
| `HUB_BUDGET_EMAIL` | A monitored mailbox for spending alerts. No default; never put an address in the repository. |
| `HUB_BUDGET_AMOUNT` | Whole units of the subscription's billing currency, 1 to 1000. Use at most the conservative equivalent of this environment's share of the CHF 1'000 monthly hub maximum (HUB-016). Check the currency and exchange rate monthly. |
| `HUB_BUDGET_START` | First day of the initial month, `YYYY-MM-01`. Keep the same value on later runs. |
| `HUB_MODEL_CAPACITY` | Optional regional capacity units, default 10. UC-001 needs 30 (30,000 tokens and 300 requests per minute) for one vision call; UC-002 needs 60, so that claim checks back to back don't wait for the token budget. Standard capacity has no fixed charge. Confirm the available quota before increasing it. |
| `HUB_TENANT_ID` | The demo tenant. The hook checks it against the active Azure CLI tenant before using Microsoft Graph. |
| `HUB_OWNER_ID` | The normal deployer's user object ID in that tenant, even if another operator runs the directory step. |
| `HUB_PRESENTER_IDS` | Comma-separated user object IDs in the same tenant. Start with just the owner, who must stay in the list. |
| `HUB_ENTRA_APP_ID` | Leave it absent on first creation. The hook saves the application (client) ID for later runs. Never use the enterprise application's object ID instead. |

`azd` supplies the current user's `AZURE_PRINCIPAL_ID` during provisioning. This user can build images and is the initial local model evaluator. Don't override it with another person's identifier.

## Preview and provision

**Before any spend:** estimate the fixed charges, expected usage and remote builds across all hub environments, with a margin for exchange rates and reporting delay. Keep the total within CHF 1'000 per month, and ask the product owner before adding anything that could bring it near that maximum (HUB-016). An [Azure budget](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets) is a delayed warning, not a limit: the product owner relies on the 80% alert and a monthly review of actual spend. The preflight checks the selected account, tenant, region and numerical budget range, not the exchange rate or total bill.

1. Check that the subscription supports resource-group budgets, regional gpt-5.1 `Standard` capacity and ACR Tasks. Run `azd provision --preview --no-prompt` first and inspect the changes privately. Stop if unexpected resources would be affected.
2. Run `azd provision --no-prompt`. The monthly budget alerts the configured recipient at 80% of the amount (CHF 800 for a full CHF 1'000 allocation). **Alerts don't stop consumption.** Check Cost Management after provisioning and each deployment, and review monthly. At the alert, pause builds and paid inference and review outstanding charges before resuming. Idle compute does not eliminate fixed costs.
3. Check the budget and recipient, the Swiss resource locations, the resource group name, and the model version and SKU. Confirm that the registry has no admin or anonymous access, the AI account and workspace disable local authentication, and only `ContainerAppSystemLogs` goes to the workspace. Check that the app identity can read the hub repository and call the model but can't push images. Allow time for role propagation.
4. Repeat the preview for the same environment and expect no changes. Record only sanitised results in the [parent issue](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1).

## Presenter access

The [postprovision hook](../infra/directory/provision.py) uses the Azure CLI user's delegated Graph access, not the app identity ([decision 0008](decisions/0008-provisioning-presenter-access.md)). It derives the exact web callback from `HUB_CONTAINER_APP_NAME` and `HUB_ENVIRONMENT_DOMAIN`, before the app exists. It checks single-tenant sign-in, ID tokens only, ownership of both directory objects by the normal account, required user assignment and the `Presenter` role (HUB-011).

To change presenters:

1. Have an authorised administrator add the colleague to the demo tenant if needed. Being in the tenant doesn't grant access to the hub.
2. Add or remove that user's object ID in the **complete** `HUB_PRESENTER_IDS` list. Omitting a previous presenter revokes their grant. Don't add groups or give presenters deployment rights.
3. From the repository root, run `azd hooks run postprovision --no-prompt` in the selected environment. It applies the directory changes without redeploying resources, removes obsolete `Presenter` assignments before adding new ones, and verifies the result. It doesn't delete users or unrelated roles. Run it again and expect zero writes.
4. Check the change with a fresh sign-in. An existing session ends within the one-hour session lifetime set at rollout.

**First sign-in for each registration:** [Entra requires admin consent when user assignment is mandatory](https://learn.microsoft.com/entra/identity-platform/howto-restrict-your-app-to-a-set-of-users). A `Presenter` assignment doesn't grant that consent. After the first deployment, an authorised administrator of the demo tenant reviews the sign-in prompt for the organisation. Expect only `openid`, `profile` and `email`, and stop if more permissions are requested. Don't add the administrator as a presenter just to test access.

**If an assigned presenter gets 401 after signing in:** A 401 isn't a request for more consent or roles. The backend's `AUTH_PRINCIPAL_*` codes in the console stream tell provider, issuer, audience, claims and tenant errors apart without recording identity values. For an audience error, check that the backend's `HUB_ENTRA_APP_ID` is the sign-in application's client ID, not the managed identity's. A valid identity without the tenant or the exact `Presenter` role gets 403. Never copy headers, cookies, tokens or raw sign-in logs into an issue, and never weaken the tenant or role check.

**If Graph denies an operation:** Stop at the named operation. Don't repeat the whole Azure deployment with an elevated account. An authorised directory operator can run only the same hook in a separate local environment, with their own sign-in and the verified environment name, region, app name and domain, tenant, owner, presenter list and existing client ID. Exchange those values privately, never the whole `.azure/` folder. Then verify again with the normal account.

**If a run is interrupted:** Check for the saved `HUB_ENTRA_APP_ID`. If it's missing but a tagged registration exists, verify its tenant, tag, owner, role and exact callback before restoring the client ID locally. Conflicting registrations, owners, group grants or sign-in settings need a manual review before retrying.

## Protected rollout

For the first rollout of an environment, with the owner present: confirm that the directory hook reports the intended presenters, repeat provisioning against the unchanged environment and verify zero directory writes. For every rollout, use the same environment and normal account, check the tracked build inputs, then run `azd deploy hub --no-prompt` from the repository root between presentations. Code-only releases need nothing more. Do not supply a package, set image variables by hand or start a local build.

1. The [rollout hooks](../infra/rollout.py) verify the railway resource group, registry, environment, regional gpt-5.1 `Standard` deployment, current sign-in policy and directory assignments. Directory checks are read-only. ACR Tasks receives only tracked inputs from the [build allowlist](../.dockerignore). A successful build must return one matching repository, unique tag and digest. The hooks maintain `HUB_RELEASE_IMAGE` and `HUB_PREVIOUS_IMAGE` in the private environment.
2. `azd` stages the [app](../infra/hub.bicep) with internal ingress, TCP probes and zero to two replicas. The gate checks the latest ready revision, digest, mandatory HTTPS and Entra sign-in, one-hour cookie, audience, tenant, sign-in application and separate managed identity. It checks Graph and the regional model again before enabling external HTTPS for that digest.
3. The gate checks the page and API deny unsigned clients or redirect to sign-in, and that the login endpoint starts the intended Entra flow. It then reads the new revision's startup log, waking a replica with an unsigned request if needed. It requires `MODEL_BINDING_VERIFIED`, no failed model or fixture code, and the app's account and deployment settings to match the ones it verified. It never prints the log. A redirect alone does **not** prove presenter access. Open `https://<HUB_CONTAINER_APP_NAME>.<HUB_ENVIRONMENT_DOMAIN>/`, not the internal staging address. Follow the first-consent guidance above. Confirm the assigned presenter reaches the landing page and `/api/demos`, even when the catalog is empty. In a separate browser profile, verify an unassigned account cannot open either.

**If a check fails:** A failed ACR build stops without selecting an older image. On protection drift the hook restricts ingress. A failed promotion attempts to restore the previous digest internally if one existed. If a deployment is interrupted or recovery fails, verify internal ingress and the running digest privately before retrying. Do not manually open ingress. Resolve directory drift through [presenter access](#presenter-access), then rerun the whole rollout. Record only sanitised results in [#1](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1).

## Cleanup

Keep the presentation environment deployed (HUB-016). For a disposable environment only, check its resource group and contents first, then run `azd down` for that environment and review the prompt. Verify that charges stop. Soft-deleted AI resources may reserve names; don't purge them automatically. Entra objects created later have their own [lifecycle](decisions/0008-provisioning-presenter-access.md).
