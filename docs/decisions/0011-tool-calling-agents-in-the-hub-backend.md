# 0011: Tool-calling agents in the hub backend

**Status:** Accepted, partly superseded by [0012](0012-typed-presenter-text.md) (the "Presenter text" rule and the synthetic-only statement on abuse monitoring)

**Date:** 2026-12-23

**Related:** [HUB-003](../hub-requirements.md#hub-003-ai-output-is-decision-support), [HUB-004](../hub-requirements.md#hub-004-source-linked-ai-findings), [HUB-012](../hub-requirements.md#hub-012-no-secrets-identity-based-access-to-azure), [HUB-015](../hub-requirements.md#hub-015-switzerland-first), [HUB-016](../hub-requirements.md#hub-016-always-available-at-low-idle-cost), [HUB-018](../hub-requirements.md#hub-018-no-usage-tracking), [decision 0005](0005-switzerland-north-and-ai-services.md), [UC-001](../../use-cases/uc-001-line-blockage-response.md), [UC-003](../../use-cases/uc-003-rolling-stock-fault-investigation.md)

## Context

UC-001 and UC-003 use an agent that calls code tools, such as a solver or a numerical replay, and shows its tool calls to the presenter. People review every result. The hub backend keeps no server-side demo history (HUB-018), and the browser tab holds a demo's state. Both specs name Microsoft Agent Framework as a candidate and ask for recorded runs that need no model call.

A review agent accepted this decision under [decision 0010](0010-delegated-reviews-and-reserved-decisions.md). It touches none of the owner's reserved decisions: no new paid service, no processing outside Switzerland, no change to sign-in, and no change to what a demo does.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| Agent Framework `Agent` in the FastAPI backend, on the shared regional gpt-5.1 deployment | Generally available Python framework that handles the tool-calling loop. Middleware records tool calls for the agent panel. No new Azure resource. | One more dependency to keep current. Its workflow checkpoints would need server-side storage, so human pauses stay in hub code. |
| Foundry Agent Service (prompt or hosted agents) | Managed conversations, portal view and tracing. | Prompt agents keep conversations in the service and don't support structured outputs. Hosted agents run our own code but need a Foundry project and a separately deployed agent container. Both add a second runtime beside the hub backend. |
| A hand-written tool loop with the OpenAI SDK | No extra dependency. | Re-implements turn limits, tool schemas and the trace. Shows less of the Microsoft agent stack the audience asks about. |

## Decision

Agents that call tools run as Microsoft Agent Framework `Agent`s inside the hub backend. They use `agent_framework.openai.OpenAIChatCompletionClient` on the shared regional gpt-5.1 deployment, through an injected OpenAI client with an Entra token. Single structured calls without tools, such as vision checks or explanations in a language, use the OpenAI SDK directly with strict JSON schemas.

- **Tools** are plain, read-only code functions. Model output has no side effect. Code validates every ID and value the model returns before using or showing it.
- **Human pauses** are not framework workflows. The browser holds the demo state and sends each person's actions to stateless routes, which recheck every gate in code.
- **Limits:** each agent run has a limit on turns, tool calls, output tokens and time, below the 240-second ingress timeout. The spec sets the limits; otherwise the plan does.
- **Trace:** middleware records the run ID, model calls, tool calls with arguments and results, token use and errors in memory. The route returns the trace to the browser, which keeps it for the session only. Nothing goes to logs, Application Insights or Foundry tracing.
- **Modes:** where a spec asks for them, Replay plays a separately recorded run from a synthetic fixture, and Offline shows pre-authored output. Neither calls the model. A stub model endpoint proves that in tests.
- **Language and perspective:** results that drive the screen are typed and language-neutral. Screen text comes from templates or from a separate explanation call in the selected language and perspective, so switching language never reruns the agent or changes a decision.
- **API:** Chat Completions, as in the sister hub. It keeps the in-process design simple and has no stored conversation to configure; the Responses API would also work with `store=false`.
- **Telemetry and binding:** Agent Framework observability and its feature-usage telemetry stay off, with no OpenTelemetry exporter. The client uses only the configured endpoint and deployment, which a request can't change. Before Live calls, scripts and the release gate verify them against Azure's control plane: region, model, version and SKU `Standard`.
- **Presenter text:** superseded by [decision 0012](0012-typed-presenter-text.md). Originally: prompts get only fixture data, allowlisted synthetic phrases and structured values validated against fixture IDs (HUB-001). Text a presenter types stays in the browser and never goes to a model or a log.

## Consequences

- `agent-framework-core`, `agent-framework-openai`, `openai` and `azure-identity` become backend dependencies, locked with uv and checked on Microsoft Learn when upgraded.
- `.github/instructions/implementation.instructions.md` states this pattern for every backend change.
- A shared module creates the model client from `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_DEPLOYMENT_NAME` with `DefaultAzureCredential`, including the managed identity's `AZURE_CLIENT_ID`. Demos reuse it.
- CI runs agents against the stub endpoint and needs no Azure access. Live evaluation runs on a developer machine with `az login` and the operator's inference role.
- If [abuse monitoring](https://learn.microsoft.com/azure/foundry/responsible-ai/openai/data-privacy) flags a request, Azure may review a sample of prompts and completions. Only synthetic data is sent; superseded by [decision 0012](0012-typed-presenter-text.md), which lets typed presenter text reach the model.
- Sources checked on 2026-12-23:
  - [Agent Framework overview](https://learn.microsoft.com/agent-framework/overview/) and its [OpenAI and Azure OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai?pivots=programming-language-python). Python `agent-framework` 1.29.0 is marked Production/Stable on PyPI.
  - [Foundry models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure): gpt-5.1 2025-11-13 supports Chat Completions, structured outputs, text and image input, and parallel tool calling.
  - [Structured outputs](https://learn.microsoft.com/azure/foundry/openai/how-to/structured-outputs): supported for gpt-5.1 2025-11-13, not with the Foundry Agent Service.
