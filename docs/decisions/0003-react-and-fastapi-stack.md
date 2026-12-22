# 0003: React with TypeScript and Python FastAPI

**Status:** Accepted

**Date:** 2026-12-22

**Related:** [HUB-005](../hub-requirements.md#hub-005-supported-languages), [HUB-007](../hub-requirements.md#hub-007-deliberately-designed-ui), [HUB-008](../hub-requirements.md#hub-008-accessibility), [HUB-010](../hub-requirements.md#hub-010-one-hub-with-a-landing-page), [HUB-014](../hub-requirements.md#hub-014-railway-presentation-themes), all use cases

## Context

The hub needs one frontend that hosts every demo (HUB-010), switches between four languages and two railway-inspired themes at runtime (HUB-005, HUB-014), and looks deliberately designed and accessible (HUB-007, HUB-008). The backend calls Azure AI services, extracts documents, runs agents and, for several workshop ideas, trains or calls classical machine learning models. The product owner agreed on 22.12.2026 to adopt the stack of the [Swiss healthcare demo hub](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-hospitals-insurers/blob/main/docs/decisions/0003-react-and-fastapi-stack.md), so both hubs share patterns and code conventions.

## Options considered

| Option | Advantages | Disadvantages |
| --- | --- | --- |
| React with TypeScript (Vite) and Python with FastAPI | Largest choice of accessible components and internationalisation tools. Python has the most complete Azure AI, agent, evaluation and Azure Machine Learning SDKs. FastAPI validates structured AI output with Pydantic. Same stack as the sister hub. | Two languages in one repository. |
| TypeScript end to end (React and Node.js) | One language. | Weaker Azure Machine Learning and evaluation tooling; many Azure AI samples are Python first. |
| .NET (Blazor and ASP.NET Core) | Strong Azure SDKs and one language. | Fewer ready-made components for a premium look; machine learning still needs Python. |
| Python only (Streamlit or similar) | Fastest prototypes. | Hard to make deliberately designed (HUB-007), accessible (HUB-008) and themeable (HUB-014). |

## Decision

The hub frontend is a single-page app in React with TypeScript, built with Vite. The backend is a Python API built with FastAPI.

## Consequences

- Proposed tooling, confirmed in the hub foundation plan: npm, Vitest, ESLint and Playwright for the frontend; uv, pytest and ruff for the backend.
- The frontend goes in `src/frontends/hub/` and the backend in `src/backends/hub-api/`. A demo that needs a separate app gets its own folder.
- The two presentation themes are implemented as design-token sets, not separate components (HUB-014).
- Once the foundation is built, the Stack line in `.github/copilot-instructions.md` gets the build, run and test commands.
