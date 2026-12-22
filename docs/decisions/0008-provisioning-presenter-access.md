# 0008: Provisioning presenter access

**Status:** Accepted

**Date:** 2026-12-22

**Related:** [HUB-011](../hub-requirements.md#hub-011-restricted-sign-in), [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-013](../hub-requirements.md#hub-013-reproducible-deployment), [decision 0006](0006-sign-in-with-entra-id-and-user-assignment.md)

## Context

The hub owner must be able to remove access as well as grant it. The app registration defines the `Presenter` role; its service principal (enterprise application) holds the assignments in the tenant. Owning the registration does not establish ownership of the service principal, and neither Azure subscription permissions nor the ability to assign users in the Entra portal guarantees permission to automate these operations through Microsoft Graph. The product owner agreed to adopt the approach of the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/decisions/0008-provisioning-presenter-access.md), which was worked out there in detail.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Declare the assignments with the Microsoft Graph Bicep extension alone | Declarative creation and update. | Omitting a former presenter from an incremental deployment does not reliably revoke access. |
| Create the objects in Graph Bicep and reconcile assignments in a hook | Creation stays declarative; removal is explicit. | Splits ownership, role and assignment checks across two steps with different permissions. |
| Reconcile registration, service principal and direct assignments with an `azd` hook | Compares current and intended sets, removes obsolete grants and verifies the result. | Needs explicit permission checks, retry limits and safe handling of partial failures. |
| Maintain assignments manually in the portal | Simple for one presenter. | Cannot reproduce access from configuration alone (HUB-013). |

## Decision

Keep the whole directory operation in one `azd` hook using Microsoft Graph v1.0, without changing the sign-in flow of decision 0006. The normal deploying account owns both objects and is the initial presenter. A directory operator can run the same step separately with delegated permissions. Neither the running hub nor GitHub Actions gets directory write permissions.

## Consequences

- Tenant onboarding is separate. An invitation, ownership or an admin role does not grant `Presenter`.
- Identify the application by its environment binding and saved application ID, never by display name alone. Verify the tenant, app, service principal and role before changing anything. Keep identifiers in the ignored `azd` environment only.
- Compare direct user assignments for this app and role with the explicit presenter list. Reject empty or ambiguous configuration and unexpected group grants. Remove obsolete grants before adding new ones, read back with bounded retries, and fail provisioning on any mismatch. Never remove unrelated assignments.
- If a write is denied, stop and name the missing permission instead of showing raw Graph output. No automatic elevation and no stored credentials.
- Existing sessions may keep past claims until the application cookie expires. For urgent revocation, restrict ingress until existing access is no longer valid.
- Sources: [Deployment modes](https://learn.microsoft.com/azure/azure-resource-manager/templates/deployment-modes), [Graph Bicep app role assignments](https://learn.microsoft.com/graph/templates/bicep/reference/approleassignedto?view=graph-bicep-1.0), [azd hooks](https://learn.microsoft.com/azure/developer/azure-developer-cli/azd-extensibility), [Grant an app role assignment](https://learn.microsoft.com/graph/api/serviceprincipal-post-approleassignedto?view=graph-rest-1.0), [Revoke user access](https://learn.microsoft.com/entra/identity/users/users-revoke-access).
