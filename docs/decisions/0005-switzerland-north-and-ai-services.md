# 0005: Switzerland North and the hub's AI services

**Status:** Accepted

**Date:** 2026-12-22

**Related:** [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-015](../hub-requirements.md#hub-015-switzerland-first), [HUB-016](../hub-requirements.md#hub-016-always-available-at-low-idle-cost), all use cases

## Context

HUB-015 requires the hub to run in Switzerland and to process language model requests there. The product owner agreed to adopt the choice of the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/decisions/0005-switzerland-north-and-ai-services.md). This hub is also meant to show the latest Azure AI capabilities, which creates a tension: the newest models are not offered as regional deployments in Switzerland North.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Switzerland North, Standard (regional) deployments | Data is processed in Switzerland. gpt-5.1 is available with enough quota. | Fewer and older models than other deployment types. |
| Switzerland North resource with Data Zone Standard (EU) deployments | Newer models such as gpt-5.4, gpt-5.5 and the gpt-5.6 family. | Requests may be processed anywhere in the EU Data Zone. |
| Global Standard deployments | Newest models and highest quota. | Requests may be processed in any Azure region. |
| Sweden Central or another EU region | Broadest service and model choice in Europe. | Not in Switzerland. |

## Decision

All hub resources go in Switzerland North. Language model work uses a gpt-5.1 (version 2025-11-13) deployment of type Standard in a Microsoft Foundry resource. Document extraction uses Azure AI Document Intelligence, and classical machine learning uses Azure Machine Learning, both in Switzerland North.

A use case that wants to show a newer model or a service that is not offered in Switzerland North may do so only as a documented exception under HUB-015: its implementation plan names the model or service, the deployment type, the region and the product owner's agreement.

## Consequences

- gpt-5.1 2025-11-13 is listed with a retirement date of 2027-07-13. Before then, a new decision moves to the regional replacement.
- Each implementation plan confirms that the services it needs are offered in Switzerland North, in particular Voice Live, Azure Content Understanding and vision-enabled models, which several workshop ideas use.
- Checked on 2026-12-22 in the hub's subscription with the Azure CLI:
  - In Switzerland North, gpt-5.1 2025-11-13 is the only GPT-5 model with the Standard deployment type; gpt-5.4, gpt-5.5 and gpt-5.6 offer Global and Data Zone types only.
  - About 610,000 tokens per minute of Standard gpt-5.1 quota are free in Switzerland North.
  - AI Services, Document Intelligence (FormRecognizer), Speech and Translator are offered in Switzerland North, and the Azure Machine Learning workspace type is available there.
- Sources: [Deployment types for Microsoft Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types#data-processing-locations), [Model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).
