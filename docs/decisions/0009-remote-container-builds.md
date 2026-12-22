# 0009: Remote container builds

**Status:** Accepted

**Date:** 2026-12-22

**Related:** [HUB-020](../hub-requirements.md#hub-020-container-builds-without-docker-desktop), [decision 0001](0001-bicep-and-azd-for-infrastructure.md), [decision 0004](0004-azure-container-apps-hosting.md), [decision 0007](0007-ci-in-github-actions-manual-deployment.md)

## Context

The owner needs to deploy from a machine without Docker Desktop. A Dockerfile is a build recipe, not a requirement to install Docker Desktop. Public pull requests must not have Azure credentials. The product owner agreed to adopt the approach of the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/decisions/0009-remote-container-builds.md).

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| `azd` with `docker.remoteBuild: true` | Normally builds in Azure Container Registry (ACR). | If ACR refuses the task, `azd` automatically attempts a local build, with no switch to disable that fallback. |
| Explicit ACR Tasks quick build, then deploy the existing image | No local engine, explicit access control, and a failed build stops deployment. | Requires ACR Tasks permission and a separate build step. |
| Build and publish from GitHub Actions | No local build. | Publishing to Azure from CI would change decision 0007. |

## Decision

Build release images in the hub's Switzerland North registry with ACR Tasks. The owner starts the build and uses `azd` to deploy the resulting image. For CI only, build and discard a test image on a GitHub-hosted Linux runner without signing in to Azure or pushing an image.

## Consequences

- Run npm and uv directly for development. Do not install or start Docker Desktop. If ACR Tasks is unavailable, report the cause and stop; do not fall back to local builds.
- Submit a minimal, allowlisted build context with `az acr build --source-acr-auth-id '[caller]'`. Never upload local environment files, repository history, credentials or test fixtures. Use a unique tag per build and deploy the resulting digest, never `latest`.
- The caller needs permission to schedule tasks and write to the hub repository; the app identity only reads it. No registry admin password.
- Include build charges in the hub budget (HUB-016).
- Checked on 2026-12-22 in the hub's subscription: the `Microsoft.ContainerRegistry` provider is registered and lists Switzerland North for registry runs and task runs. Sources: [ACR cloud builds](https://learn.microsoft.com/azure/container-registry/container-registry-quickstart-task-cli), [azd remote builds](https://learn.microsoft.com/azure/developer/azure-developer-cli/remote-builds).
