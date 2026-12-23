---
applyTo: "infra/**,azure.yaml"
---

# Azure infrastructure

These rules put HUB-012, HUB-013, HUB-015, HUB-016 and HUB-020 in `docs/hub-requirements.md` and decisions 0001, 0004, 0005 and 0009 into practice.

- Write infrastructure in Bicep under `infra/`, with `infra/main.bicep` as the entry point. Deploy with the Azure Developer CLI (`azd`) using `azure.yaml` at the repository root.
- Name every resource group `rg-railway-hub-<environment>`, where `<environment>` is the `azd` environment name, for example `rg-railway-hub-dev` (decision 0004). Never create a resource group with another name.
- Prefer Azure Verified Modules over hand-written resources when a module exists.
- Never use Docker Desktop. Build deployment images in Azure Container Registry Tasks from an allowlisted context, then deploy the resulting image by digest. Stop on failure instead of falling back to a developer's machine. `azd`'s `docker.remoteBuild: true` alone does not prevent a local fallback (decision 0009).
- Use Microsoft Entra ID authentication. Set `disableLocalAuth: true` on Azure AI and other services that support it. Grant access with managed identities and least-privilege role assignments, not keys or connection strings.
- Don't hard-code an Azure region. Take the location from a parameter, which `azd` sets from `AZURE_LOCATION`. The hub's environments use `switzerlandnorth` (HUB-015).
- Default to gpt-5.1 regional Standard (pay per token). Verify processing geography independently of resource location for every service. Only allow a documented, owner-approved EU step for non-sensitive synthetic data with no suitable Swiss alternative and the HUB-015 in-demo disclosure. No Global, unknown destination or automatic region fallback.
- Set minimum replicas to 0. Keep combined monthly costs across environments under CHF 1'000, including idle resources, builds and AI. Set 80% budget alerts; the product owner reviews actual spend monthly. Alerts don't stop spend, so estimate the monthly cost of each new service or capacity increase in its implementation plan. Ask the product owner before adding one that could bring the total near the maximum (HUB-016).
- Name resources inside the group from a `resourceToken` (for example, `uniqueString(subscription().id, environmentName, location)`) and tag them with `azd-env-name`.
- Keep parameters non-secret. Put any secret that can't be avoided in Key Vault and reference it rather than passing it as a value.
- Never put subscription IDs, tenant IDs, or user object IDs in Bicep files, parameter files, or `azure.yaml`. Read them from the local `azd` environment, which git ignores.
- Check Bicep resource types and API versions against current documentation (Microsoft Learn MCP or the Bicep schema) rather than relying on memory.
