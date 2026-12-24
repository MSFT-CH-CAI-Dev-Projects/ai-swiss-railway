# Implementation plan: UC-001 Line-blockage response

**Status:** Approved (review agent under decision 0010, 2026-12-23)

**Spec:** [UC-001: Line-blockage response](../../use-cases/uc-001-line-blockage-response.md) (Scoped)

**Parent issue:** [#21](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/21)

**Hub requirements:** [HUB-001 to HUB-021](../hub-requirements.md#overview), with the deferred HUB-011 checks in [#19](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/19). Builds on the Implemented [hub foundation](hub-foundation.md).

**Decisions:** [0003 stack](../decisions/0003-react-and-fastapi-stack.md), [0004 hosting](../decisions/0004-azure-container-apps-hosting.md), [0005 AI and region](../decisions/0005-switzerland-north-and-ai-services.md), [0006 sign-in](../decisions/0006-sign-in-with-entra-id-and-user-assignment.md), [0009 remote builds](../decisions/0009-remote-container-builds.md), [0010 delegated reviews](../decisions/0010-delegated-reviews-and-reserved-decisions.md) and, new with this plan, [0011 tool-calling agents](../decisions/0011-tool-calling-agents-in-the-hub-backend.md), whose presenter-text rule [0012 typed presenter text](../decisions/0012-typed-presenter-text.md) replaces.

## Summary

One closure on the fictional mountain line, walked through five beats in an Infrastructure and a Transport view. gpt-5.1 compares the detector's record with its snapshot, and an Agent Framework planning agent turns solver options into explained before → after cards. Plain code finds conflicts, lists options, checks R1–R7, matches crews, enforces every gate and builds the event packages for UC-002. The browser holds the incident as an event log, and the backend recomputes it from that log on every request and stores nothing.

## Architecture

```mermaid
flowchart TB
    subgraph Browser["New UC-001 route in the shared React shell"]
        Frame["Incident frame: case, mode, five beats, reset"]
        Infra["Infrastructure view: alarm, evidence, crews, closure, confirmations, packages"]
        Transport["Transport view: card board, bundles, plan approval, agent panel, rule-only comparison"]
        Log["Tab memory: incident event log and traces"]
        Frame --> Infra & Transport
        Infra <--> Log
        Transport <--> Log
    end
    subgraph API["New /api/uc-001 routes behind the foundation's Presenter guard"]
        Cases["Cases and approved stills"]
        Vision["Vision check"] --> Device["Device boundary: record and still only"]
        Plan["Planning agent, Agent Framework"] --> Tools["Read-only tools: conflicts, options, R1 to R7"]
        Explain["Explanations in the selected language and perspective"]
        Reducer["Incident reducer: gates, revisions, bundles, plan checks, crews, packages, rule-only plan"]
        Recorded["Replay manifest and Offline texts"]
        Fixtures["Runtime fixtures in the image"]
        Plan & Explain & Vision --> Reducer
        Reducer --> Tools
    end
    Cases & Device & Tools --> Fixtures
    Log -->|"events, request"| Vision & Plan & Explain & Reducer
    Vision & Plan & Explain <-->|"Live"| Model["Shared regional gpt-5.1 (existing)"]
    Vision & Plan & Explain -->|"Replay, Offline"| Recorded
```

The [foundation](hub-foundation.md#architecture) supplies hosting, sign-in, the model deployment, the shell with language and perspective, the themes and shared components. UC-001 adds:

- a route in `src/frontends/hub/src/uc-001/`, registered in the shell. The tab logs each event with the scenario time of the worked example's step, taken from the case sheet, or the incident clock for unscripted steps;
- a package `src/backends/hub-api/src/hub_api/uc001/`, with its router included before the shell's catch-all page route;
- a shared model-client module `hub_api/ai.py` ([decision 0011](../decisions/0011-tool-calling-agents-in-the-hub-backend.md));
- fixtures in `data/synthetic/uc-001/` and `data/synthetic/shared/`.

No new Azure resource, database, storage, routing service or tracing backend.

## Azure services

Checked **2026-12-23** against Microsoft Learn and the subscription's Switzerland North quota. A listing isn't a successful call, so [U5](#u5) starts with a smoke test.

| Service | Purpose in this demo | Region and availability (checked on) | Authentication |
| --- | --- | --- | --- |
| [Azure OpenAI in Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure), existing gpt-5.1 `2025-11-13` deployment | Step 2: [image input](https://learn.microsoft.com/azure/foundry/openai/how-to/gpt-with-vision) with a strict [structured output](https://learn.microsoft.com/azure/foundry/openai/how-to/structured-outputs). Steps 9 and 11: tool calls in an Agent Framework agent. Explanations in four languages. All through Chat Completions. | Switzerland North, Standard (regional), 2026-12-23. The listing confirms structured outputs, image input and parallel tool calls. 670 capacity units of quota, 71 in use across the subscription. Retirement 2027-07-13 (decision 0005). No Global or Data Zone fallback. | Entra token via `DefaultAzureCredential`. The foundation already grants the app identity and the operator account-scoped inference roles. |
| Azure Container Apps and ACR Tasks, existing | Serve the new routes; build the image with the runtime fixtures. | Existing foundation resources. | Existing Easy Auth, `Presenter` role and identity-based pull. |

**Capacity:** The demo environment runs the deployment at capacity 1 (1,000 tokens per minute), too little for one vision call. U5 sets `HUB_MODEL_CAPACITY` to 30 (30,000 tokens per minute) and reprovisions. Recorded after reprovisioning on 2026-12-23: Switzerland North, `Standard`, gpt-5.1 `2025-11-13`, capacity 30, with limits of 30,000 tokens and 300 requests per minute. Standard capacity has no fixed charge and is no spending cap, so code also bounds every call (see [Limits](#limits)). Azure counts a request's input and its output-token limit against the tokens per minute, so U6 keeps prompts and limits small: an explanation call reserves at most about 4,600 tokens. Calls back to back, as in an evaluation, still exceed the limit, so `evaluate.py --explain` pauses between calls; a presenter's pace stays well below it.

**SDK checks, same date:**

- [Agent Framework for Python](https://learn.microsoft.com/agent-framework/overview/): `agent-framework-core` 1.29.x with the compatible separately versioned `agent-framework-openai` (1.19.x on PyPI that day), locked together with uv. U6 added `agent-framework-core>=1.29,<2` (1.29.0) and `agent-framework-openai>=1.19,<2` (1.19.1).
  - Use `Agent` with [`OpenAIChatCompletionClient`](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai?pivots=programming-language-python), an injected `AsyncOpenAI` client and `model=` set explicitly to the deployment, so no environment fallback applies.
  - Function tools and middleware build the trace. Observability stays off: `hub_api` sets `AGENT_FRAMEWORK_USER_AGENT_DISABLED` and `AGENT_FRAMEWORK_FEATURE_MASK_DISABLED` before Agent Framework is imported, and the agent module calls `disable_instrumentation()`. With an injected client, Agent Framework adds no user-agent header either. A test asserts both.
  - No workflows, checkpoints or Foundry Agent Service ([decision 0011](../decisions/0011-tool-calling-agents-in-the-hub-backend.md)).
- [OpenAI Python SDK with the Azure v1 endpoint](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle):
  - `AsyncOpenAI(base_url=AZURE_OPENAI_ENDPOINT, api_key=<token provider>)`. The foundation's value already ends in `/openai/v1/`; use it as is.
  - Token provider: the async `get_bearer_token_provider` for `https://ai.azure.com/.default`.
  - The deployment name from `AZURE_OPENAI_DEPLOYMENT_NAME` goes in `model`.
  - Strict JSON schemas come from Pydantic models. Images are sent as base64 data URLs.
  - A stub test asserts the exact URL, deployment and request body.
- **Model binding:** before any Live call, the endpoint and deployment are verified against Azure's control plane. The check confirms the Foundry account behind the endpoint is in Switzerland North and the deployment is gpt-5.1 `2025-11-13` with SKU `Standard`.
  - **Locally,** the evaluation and recording scripts and `dev.py` resolve the account and deployment from the azd environment (subscription, resource group, account and deployment names). They take the endpoint from the account itself.
  - **In Azure,** Bicep passes the account's resource ID to the app as `HUB_MODEL_ACCOUNT_ID`. At startup the app reads the account and deployment with its managed identity, whose inference role includes `Microsoft.CognitiveServices/*/read`. It compares them with `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_DEPLOYMENT_NAME`. The resource ID is never logged.
  - The backend builds its client only from the verified configuration, in `hub_api/model.py`. On a mismatch Live is disabled, while Replay and Offline keep working. Locally, `dev.py --live` runs the same check.
  - U5 adds the check, U10 adds it to the release gate in `infra/rollout.py` and verifies it on a deployed cold start, and tests use mocked control-plane responses. A mismatched endpoint, region, SKU or model fails closed.
  - After the public sign-in challenge, the release gate reads the new revision's startup log. It requires `MODEL_BINDING_VERIFIED` and the app's account and deployment settings to match the ones it verified; otherwise it restores the previous image internally.
- **Bicep changes:** only the capacity value and the account's resource ID in the app's settings.

**Monthly cost (HUB-016):** No new service, so only tokens add cost. Prices from the [Azure OpenAI price list](https://azure.microsoft.com/pricing/details/azure-openai/) on 2026-12-23:

- gpt-5.1 Global costs USD 1.25 per million input tokens and USD 10 per million output tokens.
- As a conservative bound for Standard regional, assume USD 1.40 and USD 11, as regional prices of comparable models run about 10% higher.

| Item | Estimate per month |
| --- | --- |
| Twenty Live walk-throughs of cases A, C and D, each with both alternatives, the C5b replacement and eight language or perspective switches: about 130,000 input and 35,000 output tokens, or USD 0.60, each | USD 12 |
| Evaluation and recording during the build: three rounds of the Live evaluation, the image set and the Replay recording | USD 15, in build months only |
| Remote builds: about 30 ACR Tasks runs of a few minutes at USD 0.0001 per vCPU second | USD 1 |
| Container Apps during presentations: within the monthly free grant; zero replicas cost nothing when idle | USD 0 |
| Foundation's existing fixed cost: Container Registry Basic (USD 0.17 a day) and small Log Analytics ingestion | about USD 6 |
| **Hub total with UC-001** | **about USD 20 to 35**, under 4% of the CHF 1'000 maximum |

A per-session limit stops Live calls well before an unbounded loop could matter. Replay and Offline cost nothing. The owner's monthly review compares this estimate with actual spend. Measured in U5 on 2026-12-23: a vision call uses about 2,440 input and 240 output tokens (case A about 480), under USD 0.01 at the bound above. All of U5's tuning and evaluation, about 80 calls, cost under USD 1.

## Data and contracts

### Synthetic fixtures

The fixtures cover every row of the spec's [Synthetic data to prepare](../../use-cases/uc-001-line-blockage-response.md#synthetic-data-to-prepare). All names, places, trains, paths and IDs are fictional. Each fixture folder's README states how its content was made and that no domain expert reviewed it (HUB-001, HUB-019). Runtime and evaluation data live in separate subtrees, so the build allowlist can admit the first and exclude the second.

| File or folder | Contract |
| --- | --- |
| `uc-001/runtime/network.json` | Lines, stations, the Brunnwil – Felsbach segment, line kilometres and access points, and the fixture version. One fixed travel-time table for crews, drivers, passengers and buses, used in every mode. |
| `uc-001/runtime/timetable.json`, `duties.json` | The three trains in the conflict window, NSC 47650, the base-tunnel passenger trains at :34 and :49 and the free paths BT-P-1432, BT-G-1638 and BT-G-1752. The nine duties with timed parts, places, last sign-off, next sign-on and qualifications, exactly as in the spec. |
| `uc-001/runtime/crews.json`, `buses.json`, `skills.json` | Crews with bases, skills and availability per case. The Felsbach depot, two buses, timings and bays A to D. The skill table of processing step 4. |
| `uc-001/runtime/roles.json` | The demo roles with their fictional people, companies and perspectives. Which role approves which event-package field moved to `shared/events-0117.json` with UC-002's fixtures. |
| `uc-001/runtime/packages.json` | The English wording of the event-package contract: line names and the suspected and confirmed cause phrases. |
| `uc-001/runtime/cases/A`, `C`, `D` | Alert record, approved still (JPEG, labelled AI-made) and device fixture with `videoRetainedOnDevice`. Case A also has presets for closure CL-0113-01, field report FR-0113-01, the scripted rejection reason and the package prefix, and a script with the worked example's scenario times. |
| `uc-001/runtime/replay/`, `offline/` | The [Replay manifest](#modes) and the pre-authored Offline output for the same branches. |
| `uc-001/evaluation/image-set/` | About 20 generated stills in day, night, snow, rain and partial occlusion. Each has the ground truth from its scene description (obstruction or not, object, what is hidden), annotated regions, the device's own result and a recorded check that it shows no people. |
| `uc-001/evaluation/expected/` | The worked example's cards, R1 to R7 values, bundle states and Case B. The check tests at the limits, the approval tests and a device fixture with a raw video file for the boundary test. |
| `shared/events-0117.json` | Golden payloads PKG-0117-1 to PKG-0117-3 with their approvers, shared with UC-002. Tests only until UC-002 replays them. |

[U1](#u1) adds `!data/synthetic/uc-001/runtime/**/*.json` and `!data/synthetic/uc-001/runtime/**/*.jpg` to the root allowlist (`.dockerignore`) and a Dockerfile `COPY` to `/app/fixtures/`, outside the web root. A test of `infra/rollout.py`'s staging shows that runtime files are included and evaluation files excluded. The backend reads the fixture root from configuration and validates every fixture with Pydantic at startup.

### Incident event log

The browser keeps one ordered log per case and mode, and every route receives it. A shared reducer in `uc001/incident.py` replays the log in order, so `/plan`, `/explain` and `/state` derive the same incident.

- **Envelope:** each request carries `caseId`, `mode`, the fixture version and `events[]`. Each event has a sequence number, a kind, a scenario time and a typed payload.
- **People's actions:** the demo role, such as `trainController` or `freightDispatcher`, the target and the proposal revision the person reviewed.
  - Kinds: `closeSegment`, `markContacted`, `enterFieldReport`, `accept`, `reject` (with a reason), `askAlternative`, `signOff`, `confirm`, `approvePlan`, `assignBay` and `approvePackage`.
  - `approvePackage` names the package draft and its revision. Any change to a draft invalidates its pending approvals.
  - Demo roles only decide which buttons a step offers. They are separate from the Entra `Presenter` role, which every request still needs.
- **Result events:** `visionResult` and `planResult` record the revision they were computed for, their mode and their run.
- **Rejections:** the reducer rejects the first event that breaks a gate, names the wrong role for its target, reviews an outdated revision, or arrives as a result for an outdated revision. A planning request before the closure is also rejected. The frontend offers only allowed actions and discards late responses after a reset.

```json
{ "seq": 14, "kind": "reject", "at": "14:12", "role": "resourceDispatcher", "target": "C5", "revision": 3, "reason": "Corina bleibt Reserve für die Talstrecke" }
```

### API

All routes are relative to `/api/uc-001`, require `Presenter` through the foundation's middleware and return `Cache-Control: no-store`. A signed-out or expired session gets Easy Auth's redirect to sign-in, or 401 for a request without a browser session. The demo's client uses `redirect: "manual"` like the shell's catalog. On `opaqueredirect` or 401 it clears the incident and starts sign-in; 403 stays distinct. Case IDs and keys resolve against the fixtures, never as paths. Request bodies reject unknown fields and are size-limited.

Errors carry only a code, never request content: 404 `unknownCase`, 413 `requestTooLarge` (over 256 KiB), 422 `invalidRequest` for a malformed envelope or a `caseId` that differs from the route, 409 `fixtureVersionMismatch`, and 409 `eventRejected` with the `seq`, `kind` and `code` of the first rejected event. The snapshot route returns 404 when a case has no approved still. The rejection codes are listed once, in `uc001/incident.py`.

The AI routes add `liveCalls`, the tab's count of Live calls in this session, to the envelope with `language` and `perspective`. They answer 409 `visionLocked` once a crew was contacted or the segment closed, 503 `liveUnavailable` when the model binding failed, 503 `snapshotUnavailable` without the approved still, 429 `sessionLimit` from the 60th Live call, and 404 `notRecorded` for a Replay step without a recording.

- **Vision:** a model failure is not an HTTP error. The result carries the failure, and the record fallback applies.
- **Plan:** `/plan` first checks the request against the reducer's gates, so a request the log would reject answers 409 `eventRejected` before any model call. A failed Live run answers 502 `planFailed` with its `failure` (`timeout`, `limit`, `refused`, `invalidOutput` or `unavailable`) and the trace, never with Replay or Offline output. A failed initial run also returns the rule-only cards as `preview`, without status or reason.

| Method and route | Request | Response |
| --- | --- | --- |
| `GET /cases` | None | Cases A, C and D with detector, time, scenario date, the snapshot's size and the fixture version. No expected results. |
| `GET /cases/{caseId}` | None | The case sheet: the alert record, roles with person names, crews with base, skills and absence at the alert minute, stations, segments, companies, drivers with their company and planned duty (sign-on, sign-off and parts, for the duty drawers on cards), the presets for the closure, field report, scripted reasons and bay assignments, and the worked example's step times. Whether the still is available. No expected results. |
| `GET /cases/{caseId}/snapshot` | None | The approved still (JPEG). Nothing else from the device. |
| `POST /cases/{caseId}/vision` | Envelope, `language`, `perspective` | A `visionResult`:<br>• the typed verdict, with observations and unknowns carrying code-assigned IDs and record values, or the record fallback with its reason;<br>• the run: a Live run ID, the recorded run ID, or `preAuthored`;<br>• the trace. |
| `POST /cases/{caseId}/plan` | Envelope, `language`, `perspective`, `request` (`initial` or `alternative`) and, for an alternative, `answers`: the number of the `reject` or `askAlternative` event it answers | `{plan, trace}`. The `plan` is language-neutral:<br>• `request`, `answers` and the structured `constraint` taken from the reason;<br>• `choices`: per conflict, the chosen option ID, the agent's `reliefOrder` of valid relief options and a `reason` code for every pick below solver rank 1;<br>• the `mode` and `run`: a Live run ID, the recorded run ID, `preAuthored`, or `solver` for an alternative that needed no model call.<br>The `trace` lists steps as `{step, code, values}`: `model` turns with tokens and duration, `tool` calls with their argument IDs and result counts, `replay` or `offline`, `validation` and `ids`. The frontend logs the plan as a `planResult` event with the request as target, bound to the current revision. |
| `POST /cases/{caseId}/explain` | Envelope, `language`, `perspective` | `{explanations, trace}`. The `explanations` hold:<br>• the `revision`, `language`, `perspective` and `mode`;<br>• the `run`: a Live run ID or `preAuthored`, none in Replay, where each text has its own;<br>• a `failure` code if the Live call failed;<br>• `cards`: per card with a valid text its ID, content `key` (the card ID and the option it shows, such as `C5b OPT-3415-R2`), `run` and `text`.<br>A card without a text keeps its template on screen. Never changes a choice. |
| `POST /cases/{caseId}/state` | Envelope | The incident as codes and values, with the current revision and beat; the frontend renders the text:<br>• validated observations with evidence links, and crews with reasons;<br>• conflicts, cards and bundles with states, R1 to R7 values and plan-check results;<br>• plan status;<br>• package drafts with revision, changed fields, sources and required approvers, and the approved package snapshots;<br>• the rule-only plan and its comparison. |

### Stored data

Nothing on the server. The tab holds the event log, approved package snapshots and traces. Reset, switching case or mode, sign-out, session expiry and reload clear them, and ending a Live session clears its trace. Logs contain only reason codes and durations, never request bodies, prompts, outputs, presenter text or principal data (HUB-018). Agent Framework and OpenTelemetry export stay off.

## AI design

### Language and perspective

Every AI route takes `language` and `perspective` explicitly, and every prompt states both and names the reviewing role. Vision and planning results are typed and language-neutral and record the language and perspective they were made with. Only explanations are written in the selected language. A switch therefore calls only `/explain`, as in the sister hub's first demo.

### Vision check (steps 1 to 3)

1. The device boundary builds the request from the alert record and the approved still only. Raw video never leaves the device fixture, and the boundary test proves it for requests, traces and logs.
2. One Chat Completions call with instructions, the record as data and the image. The strict schema allows only:
   - the spec's observation types, unknown items and verdicts;
   - for each observation, a typed object such as `tree`, `branch`, `rock` or `unknownObject`, which drives the crew skills rather than the detector's `objectClass`;
   - a record field name or null, and a pixel region or null;
   - a confidence level.

   The model writes no screen text and no IDs.
3. Code checks that every cited field exists in the record and every region lies inside the image with a positive area. Then it assigns the IDs O1, O2 and so on in a stable order and copies the record values.
   - Any invalid citation, a refusal, a timeout or `cannotTell` switches to the record fallback with a visible reason.
   - Templates render every observation and unknown in the selected language.
   - Each opens its evidence, as the spec's first acceptance criterion describes. Field report FR-0113-01 later marks O1 confirmed and O2 resolved.

### Crews and closure (steps 4 to 6)

Rules only: the skill table, availability at the alert time, ranking by skills covered and then travel time to the access point, and template reasons. Uncovered skills read "No available crew covers: …". The demo never suggests closing or reopening the line.

### Solver and checks (steps 7, 8 and 10)

- **Conflicts:** code finds the trains whose run through the closed segment starts in the conflict window.
- **Path options:** per conflict, code lists the feasible options: reroute onto a free path, short-turn with an extra train back, buses, or cancellation. Each has fixed costs for delay, lost stops and vehicles, a unique path and a hold on proposed paths.
- **Relief eligibility:** checked separately from the path options. Code checks R1 to R7 for every changed duty and relief candidate through the duty's sign-off.
  - An option whose driver has no passing candidate stays a valid path option with its duty marked "open: no valid relief" and every candidate's failed checks, such as C4 with an open C6.
  - Missing data gives «not verified», never a pass.
  - The screen calls R1 to R7 demo checks, not a compliance determination.
- **Plan check:** runs when every card of a bundle is accepted. It checks the bundle against every accepted and signed-off bundle: times (nothing a card changes starts before the card was first accepted, so re-accepting an unchanged card after its bundle reopened never makes it late), no path or driver used twice, R1 to R7 for every duty these bundles touch, and valid holds. It doesn't require every conflict to be solved.
- **Final plan check:** adds completeness: every conflict has a runnable disposition and every bundle is runnable.
- **Failed checks and withdrawal:** a failed check withdraws the sign-offs and confirmations of the bundles it affects, and so does replacing a card, as the spec's bundle states define.
- **Path changes:** confirming BT-G-1752 releases the hold on BT-G-1638.
- **Rule-only plan:** takes the solver's top valid option per conflict. The comparison counts the conflicts where the agent's choice or relief ranking differs from solver rank 1, and how many of those choices dispatchers accepted.
- **Rules U3 derived where the spec leaves details open** (in `hub_api.uc001.planning` and `checks`; they reproduce every value of the worked example and Case B):
  - *Costs:* the `solverWeights` in `network.json`. 1 per minute of the larger of departure and arrival delay (never below 0), 30 per lost stop, 20 per extra train, 300 per cancellation. Options rank by cost; equal costs keep the listing order. IDs and ranks are numbered before options whose takeover has passed drop out, so a card's option keeps its ID over time.
  - *Options:* a train whose closed leg starts at its origin can be rerouted onto a free path of the same kind, origin and destination that departs no earlier than planned, with takeover (departure − 10 min) not before now, or cancelled. Any other train short-turns at the start of its closed leg after the station's turnaround and runs back as an extra train with the company's next extra-train number.
  - *Relief candidates:* drivers of the same company, except the planned drivers of all conflicts. Valid candidates rank by the relief preference (reserve, mixed, train duty), then by name. Relief option IDs number the valid drivers of a conflict across its path options, before any constraint.
  - *R6 and R7:* travel starts now, or at the planned sign-on if that is later. The driver's state and place come from the duty part at that moment: a standby or break place, the sign-on place before the duty starts, or the destination of the train they are driving, from its arrival. An unknown place gives R7 «not verified». «Earlier sign-on» applies when the takeover needs a sign-on before the planned one: takeover − 8 min − travel from the sign-on place, never before now. Off duty after the sign-off; busy when another of their trains overlaps the task. The planned driver is at the train's origin, or arrives with the train at the short-turn station. A driver without a duty gets R1 measured to the travel start, R2 to R4 «not applicable», R6 off duty, and R7 from home with the fixed driver travel table.
  - *Changed duty:* a driver who ends away from the sign-off place returns as a passenger on the first regular service at least `minConnectionMinutes` (5) after arrival. Without such a service the new sign-off is unknown, so R1 to R4 are «not verified». The sign-off stays unless the return is later; then it is the return plus the company's sign-off time. A break the task displaces takes the kind of the part before it and moves, same length, to the return at the sign-off place, unless it would end after sign-off or clash with another train.
  - *Relieved planned driver:* passenger trains: standby with unchanged times; freight: parks the train in the sidings at the takeover station (`afterPlace`) within the unchanged duty.
  - *Cards and alternatives:* path cards first (passenger conflicts in time order, the bus card, freight), then driver cards; a changed duty without relief stays on its path card (C2). An alternative for a driver card excludes the current driver, the drivers of the conflict's rejected cards and every constraint taken from the conflict's rejections. For a path card it takes the next option by rank whose path no other conflict holds, and replaces the driver card, or withdraws it when the new option needs no driver (a cancellation). No cards means the solver has no further alternative.
  - *Buses:* the first bus leaves the depot when available, boards and departs from the station next to the depot; the next bus follows one headway later. Each turns after the minimum turn time and runs until `serviceUntil`.

### Planning agent (steps 9, 11 and 12)

- **Run:** an Agent Framework `Agent` gets the conflicts and calls the read-only tools `list_options`, `check_relief` and `explain_failed_checks` (`uc001/agent.py`).
  - The tools read the solver at the plan's scenario time, which the backend takes from the script exactly as the frontend's `scenarioTime` stamps the `planResult` event. An unknown ID returns an error code to the model.
  - Its instructions keep solver rank 1 unless another conflict's choice already uses that path. A duty that stays open without a valid relief doesn't make an option invalid; the dispatcher sees it and can ask for an alternative.
  - It returns one option ID per conflict, its ranking of valid reliefs, and a reason code (`pathNeededElsewhere`, `noValidRelief`, `lessDelay` or `fewerLostStops`) for any pick below solver rank 1.
  - Code drops choices for unknown or repeated conflicts and a reason code on a rank-1 pick, each with a trace step. The reducer drops unknown IDs, repeated paths or drivers, and picks outside the returned options, and shows a note for each dropped card.
- **Alternatives:** an alternative answers either a `reject` or an `askAlternative` event, as in Case B.
  - After a rejection with a reason, one structured call without tools turns the person's reason into a structured constraint, such as excluding a driver or a path by fixture ID. It gets the rejected card, the drivers of the train's company and the free paths of the train's kind as data, and its schema allows only those IDs.
  - Code validates the constraint and asks the solver again.
  - An alternative without a reason asks for the next valid option. It makes no model call in any mode, and its run is `solver`.
  - The frontend asks for the alternative right after logging the `reject` or `askAlternative`. While it is missing, for example after «not recorded in Replay» or a failed Live run, the card offers a retry and, as long as the request is the last step in the log, its withdrawal.
- **Reason text:** spec step 11 lets the agent interpret the reason the dispatcher gives, as set out in [decision 0012](../decisions/0012-typed-presenter-text.md):
  - The field takes free text of up to 300 characters, the API limit, and offers the scripted «Corina bleibt Reserve für die Talstrecke» as a one-click preset.
  - In Live, the reason goes to the agent as quoted data in the user message, with its language: the preset's, or the presenter's selected language for typed text. The agent turns it into a structured constraint, such as excluding a driver or a path by fixture ID, or into none. Code validates the constraint. A reason without a valid constraint leads to the next valid option, with a note that the reason set no constraint (trace codes `noConstraint` and `invalidConstraint`).
  - Azure's prompt shield refuses jailbreak-style text before the model answers. The route then answers `planFailed` with `refused`.
  - Replay and Offline recognise only the preset, which has a recorded run and pre-authored output. For other text, Replay shows «not recorded in Replay» and Offline gives the rule-only next valid option, each with a note that only Live interprets typed reasons (trace code `reasonNotInterpreted`).
  - The reason is shown as entered, marked untranslated, and stays out of logs.
- **Field report:** the person enters the text and its structured confirmations, such as O1 confirmed and O2 resolved. Code uses only the confirmations, and the text never reaches a model, as only steps 2, 9 and 11 use one.
- **Cards and bundles:** code builds the before → after values, bundles dependent cards and assigns the card IDs (C1, C5b and so on). The agent's text only explains.

### Explanations

One structured call per language, perspective and revision writes a short explanation per card from the chosen option, the trade-off and the check results (`uc001/explain.py`). It changes no choice and no state.

- **Perspectives:** Transport explains each proposed or accepted card to the dispatcher who reviews it. Infrastructure explains only the cards that change a train, path changes and extra trains, to the train controller.
- **Prompt:**
  - The card's values, with stations, people and companies by name instead of ID. A driver card leaves out the duty's later parts and the full checks of drivers not proposed, keeping their failed checks; a bus card sums up each rotation.
  - The conflict's options by kind, delay and lost stops, without IDs or times.
  - The agent's reason code for its pick.
  - For a replacement card, the driver it replaces and the preset reason the previous card was rejected for. A typed reason never reaches this call.
  - No card status, because a text is reused for the same card at later revisions.
  - A glossary of R1 to R7 and the codes.
  - Instructions for umlauts and `ss` in German, the railway terms of each language, neutral statements, times as HH:MM and delays in minutes.
- **Output:** a strict schema with one text per card ID in scope; code limits a text to 400 characters.
- **Validation:** code drops a text that cites an ID, a train (with or without its category), a clock time (as 14:33, 14.33 or 14h33) or a driver that isn't on its card; a replacement card may also name the driver it replaces. The trace records each dropped text as `textRejected` with its rule, or `missing`, and the screen keeps that card's template. The same checks run on Replay and Offline texts.
- **Screen:** the frontend asks once per language, perspective and set of cards in scope, after the log settles, beside the person's actions, and keeps the answers until a reset. A rejection only narrows the set, so it reuses an answer that has a text for every remaining card. Each card in scope, and in Infrastructure each confirmation row, shows the text marked as AI output with its run. Until the text arrives, or when a card has none, it shows a template: the solver rank and the check result. The agent panel states how many cards have a text, or the failure with a retry.
- **Reasoning effort:** `none`, gpt-5.1's default ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning), checked 2026-12-23). In U6, `low` took up to 30 s per call and about twice the output tokens, and the texts were no better.

### Modes

- **Live** calls the model and shows a new run ID.
- **Replay** plays a manifest of recorded Live runs, without inference.
  - **Keys:** case, branch and step. Explanations are recorded per card: the branch is the card's content key, such as `C5b OPT-3415-R2`, and the key adds the language and perspective, so one text serves every revision that shows the card.
  - **Branches:** the scenario path, the rejection of C5 with the scripted reason, the alternative for B-47612, and the replacement of C5b after plan approval.
  - **Plan steps:** the initial plan is keyed `(A, scenario, plan)`. A preset reason's constraint uses the preset's ID as its branch: `(A, RSN-C5-01, constraint)`. The alternative for B-47612 and the replacement of C5b have no reason, so the solver answers them in every mode and only their explanations need a recording.
  - **Recording:** a script drives these branches through the service layer in Live mode on a developer machine, from synthetic inputs only, never from a presenter session.
  - **Unrecorded steps:** a branch that isn't in the manifest, such as a typed reason other than the scripted one, shows «not recorded in Replay». It never reuses another result or calls the model. A card without a recorded explanation keeps its template, and only when no card has one does `/explain` answer «not recorded».
- **Offline** shows pre-authored output for the same branches in four languages and both perspectives, labelled «pre-authored». Alternatives come from the rule-only next valid option. `runtime/offline/plan.json` holds case A's initial choices, equal to the rule-only plan, and the preset reason's constraint. `runtime/offline/explanations.json` holds 52 hand-written texts: per card content key of the three scripted revisions, perspective and language.

Rules run in every mode. A stub model endpoint in tests proves that Replay and Offline make no call.

Presenters start in Replay. It answers at once with recorded Live runs, while in U5 and U6 a Live vision call took up to 28 s, an agent run up to 6 s and an explanation call up to 51 s (see [Evaluation](#evaluation)). Live stays one switch away, and the session limit of 60 Live requests covers several walk-throughs.

**Failures in Live:**

- A failed initial planning run offers a retry and a rule-only preview labelled as such, without review actions. The preview never stands in for cards a person reviewed.
- A failed alternative keeps the reviewed cards. The card offers a retry and the withdrawal of its request.
- A failed explanation falls back to template text and changes no choice.

### Guardrails

The model never closes or reopens a line, moves a train, assigns a driver, alerts a crew, forecasts a reopening, creates an option or fills an unknown fact. Its output has no side effect: every change needs a person's action, which the reducer checks against the gates. Prompts treat record values and reasons as data, not instructions, and contain no presenter identity.

### Limits

| Call | Limit |
| --- | --- |
| Vision | One call per case, at most 1,500 output tokens, 60-second deadline, one retry on throttling. |
| Planning agent | At most 8 model turns and 16 tool calls per run, 2,000 output tokens per turn, 90-second deadline, one retry on throttling. Agent Framework's `max_iterations` is 7 because it adds one final turn without tools; from the 16th tool call it also forces that turn. A run that still asks for tools fails with `limit`. |
| Rejection reason | One structured call per rejection with a reason, at most 2,000 output tokens, 90-second deadline, one retry on throttling. |
| Explanations | One call per language, perspective and revision, at most 1,500 output tokens, 60-second deadline, one retry on throttling, reasoning effort `none`. |
| Live session | At most 60 Live requests, counted in the tab and enforced per request; an agent run counts once. After that the screen suggests Replay. |

All deadlines stay below the 240-second ingress timeout. On a limit, timeout, refusal or invalid output, the screen shows a translated retry and the rule-only result, never Replay or Offline answers in Live mode. Reasoning effort starts at `low` and is set from the evaluation. The vision step stays at `low`: in U5, `medium` took up to 50 s, hit the 60-second deadline once and answered no better. The planning agent and the reason call stay at `low` too: in U6 every run passed at `low` (see [Evaluation](#evaluation)). Explanations use `none` (see [Explanations](#explanations)).

## Evaluation

- **CI, offline:** no Azure access.
  - Rules, the reducer and packages against `expected/`.
  - Vision validation with synthetic model outputs.
  - The agent against a scripted stub endpoint that also returns bad IDs, repeated conflicts, over-long runs, refusals, throttling and late answers, and the reason call with typed, over-long and invalid reasons (`tests/test_uc001_plan.py`).
  - The explanations against the stub: one call per request, the checks on IDs, trains, times and drivers, fallbacks, failure codes, reasons in the prompt, and Replay and Offline coverage of every card (`tests/test_uc001_explain.py`).
  - Mode, boundary, endpoint and log tests.
- **Live, on a developer machine:** the same service layer with `DefaultAzureCredential` and the operator's inference role.
  - Run A, C and D three times from a clean state and compare types, verdicts and IDs, not sentences.
  - Run the image set once and report the results without a pass mark.
  - Record the Replay manifest from a final passing run.
  - `uv run --locked python evaluate.py --rounds 3 --record` in `src/backends/hub-api/` sends A, C and D through the `/vision` route, compares them with `expected/`, reports regions, tokens and latency, and records Replay from the last run of each case whose every round passed.
  - `uv run --locked python evaluate.py --plan --rounds 3 --record` plays case A's script through the `/plan` route: the initial plan, the alternative after C5's rejection with the scripted reason, and the alternative the freight dispatcher asks for on C4. It compares cards and the constraint with `expected/case-a.json` and `expected/case-b.json`, reports turns, tool calls, tokens and latency, and records the initial plan and the constraint for Replay when every round passed. The vision step isn't under test there; its pre-authored output stands in.
  - `uv run --locked python evaluate.py --explain --rounds 3 --record` plays case A's script with the rule-only plan and asks `/explain` at each of the three revisions, in four languages and both perspectives. A call passes when every card in scope gets a text that passes the checks. `--record` records each card's last passing text per language and perspective. Calls are paced 8 s apart, because calls back to back exceed the deployment's 30,000 tokens per minute.
  - `uv run --locked python evaluate.py --image-set` sends each image-set still once, with its own record, through the vision step's service layer: the same prompt, model client and validation as `/vision`, which serves only cases. It counts false alarms, missed obstructions and "cannot tell" answers against the ground truth, next to the device's own counts, and lists regions and hidden items without comparing them.
  - Measured again in the local verification on 2026-12-24: vision 17 of 18 in two evaluations of three rounds. Once, case A left out `clearanceNotVisible`; the second evaluation passed 9 of 9. The `/plan` evaluation passed 9 of 9 steps: 3 agent runs, 3 reason calls and 3 solver alternatives. Explanations passed 68 of 72: three calls hit the 60-second deadline, and the checks dropped one C4 text, so all four kept their templates. An answered explanation call took a median of 4.9 s and at most 39.8 s.
  - Measured for the image set on 2026-12-24, once: the model raised no false alarm and missed no obstruction, answered "cannot tell" exactly on the 3 stills that can't be judged, and gave the expected verdict on 20 of 20. The device alone raised 4 false alarms and missed 2 obstructions. A call took 3.8 to 15.6 s, median 10.1 s, with about 2,440 input and 90 to 580 output tokens. Its regions lie near the ground truth's but are often larger. On IS-04 and IS-07 it also listed what an object in the wires hides, which the ground truth leaves out; on IS-19 it named no hidden item; and on IS-17 it called the branch a tree.
  - Measured for the explanations in U6 on 2026-12-23, in three rounds: 70 of 72 calls passed. One call hit the 60-second deadline, and one text for C4b cited an ID that isn't on the card and was dropped; both kept their templates. A Transport call took 12 to 51 s, median 16 s, with about 2,800 to 3,100 input and 380 to 470 output tokens. An Infrastructure call took 5 to 42 s, median 8 s, with about 1,600 input and 200 to 260 output tokens. Earlier probes wrote German without umlauts, station codes, delays without units and raw codes such as `baseTunnel`; the prompt now names stations, people and companies and asks for umlauts and units.
  - Measured in U6 on 2026-12-23, in two evaluations of three rounds: 18 of 18 steps passed in German, French and Italian and from both perspectives. Every agent run took 3 turns and 6 tool calls, 3.2 to 5.6 s, with about 4,190 input and 270 to 360 output tokens. The reason call took 0.9 to 1.6 s, with about 560 input and 40 to 48 output tokens. Typed reasons checked once by hand: French and English reasons naming a driver gave that driver's exclusion, an unrelated Italian remark gave none, and a German jailbreak attempt was refused by Azure's prompt shield.
  - Measured in U5 on 2026-12-23, after tuning: 18 of 18 runs passed in German, French and Italian. A model call took 13 to 28 s for case A and 4 to 10 s for C and D. The first call of a run, always case A, took up to 28 s. Tuning regenerated case A's still, so that the spruce visibly hangs in the wires above free rails, and gave the prompt a definition of each type, item and cited field. Because a still has no depth, hanging branches count as `clearanceNotVisible`, never `objectInClearance`.
- **Deployed:** a walk-through in the deployed app with an assigned presenter, after the local verification passes. Signing in needs the owner's interactive sign-in.

| Case | Expected result | How we check |
| --- | --- | --- |
| A: fallen tree | Verdict `discrepancies` with `objectOnOverheadLine` (tree) and the unknowns of the spec's O2 to O5, citing only existing fields. FO-FB-1 and FL-BR-1 suggested, FO-FB-2 and FL-BR-2 excluded, FS-VD-1 not needed. Bundles B-3412, B-3415, B-BUS and B-47612 with the spec's values. | Live three times. Tune prompt and still until three runs in a row give these types; the Replay run is one of them. Rules and the reducer in CI. |
| B: no valid relief | C4 holds BT-G-1638 while C6 stays open with R3 10 h 45 (Fabio Locatelli), R1 10 h 55 (Livia Rossi) and R5 (Thomas Kälin). The alternative C4b on BT-G-1752 with C6b passes R1 12 h 05 / 15 h 00, R2 9 h 00, R3 8 h 30 and R4 53 %, and confirming it releases BT-G-1638. | CI; Live alternative request. |
| C: cannot tell | An actual `cannotTell` with `trackNotVisible` and `overheadLineNotVisible`, the record fallback and "No available crew covers: track clearance". No cards. | Live three times. A malformed answer is tested separately in CI. |
| D: no discrepancy | `noDiscrepancyVisible` and «no discrepancy visible in this snapshot». | Live three times. |
| Image set | False alarms and missed obstructions against each still's ground truth, "cannot tell" answers, and the same counts for the device alone. | Live once; reported in the parent issue. |
| Rule limits | Exactly 12 h rest and 10 h working time pass, breaks at 40 % and 60 % pass, missing break data gives «not verified», a complete duty without a qualifying break fails R4, and a duty after midnight is checked through its sign-off. | CI. |
| Approvals | Case A to the approved plan with all three dispatchers' approvals. Replacing C5b then withdraws B-3415's sign-off, the confirmation of BT-P-1432 and the plan approval, and keeps the other bundles. A cross-bundle failure withdraws only the affected bundles. B-BUS is runnable without a confirmation. Outdated revisions and wrong roles are rejected. | CI and browser tests. |
| Packages | PKG-0117-1 before plan approval, from the regular timetable and without bus facts. PKG-0117-2 after both required approvals. A bay-only PKG-0117-3 approved by the replacement-bus dispatcher alone. Earlier approved payloads stay unchanged, and each equals the golden fixture. | CI. |
| Boundary, modes and endpoint | No raw video in requests, traces or logs. No model call in Replay or Offline, and no routing request in any mode. Only the verified endpoint and deployment are called. Text the presenter types appears in no log, field report text in no model request, and no identity in logs. A typed reason reaches the model only in Live, and only as quoted data in the user message. | CI with the stub endpoint. |
| Invalid output or unavailable model | Unknown option ID, a field the record lacks, a region outside the image, a refusal, a timeout and a late answer after reset: no invented content, a visible fallback or retry. | CI; one Live check with an exhausted deadline. |

## Work packages

Each row becomes one `uc-001` Task and one pull request. U5 and U6 land in two pull requests each and U8 in three, because their later parts depend on other packages: U5's Live runs need the U2 stills, U8's Reject and Alternative need U6's `/plan` and its explanations need `/explain`, and U6's first part ships `/plan` while its second adds `/explain`. U8's first part ships the card board against the `/plan` contract above, mocked in tests, its second Reject, Alternative and the Replay default, and its third the explanations. Each issue stays open until its last part is merged. Every package keeps the image deployable; the catalog entry stays unpublished until [U10](#u10). Publishing and the deployed check happen together. Only the owner is an assigned presenter (HUB-011), so nobody else sees the entry before U10 passes, and other presenters are assigned only afterwards.

| # | Work package | Done when | Issue |
| --- | --- | --- | --- |
| <a name="u1"></a>U1 | Network, timetable and duty fixtures | The runtime and evaluation JSON fixtures above exist with READMEs, except stills, `replay/` and `offline/`. This includes the shared golden packages and the expected values for cases A and B. A fixture test validates schemas and cross-references, and a staging test shows the allowlist admits only the runtime subtree. | [#22](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/22) |
| <a name="u2"></a>U2 | Snapshots and image set | The stills for A, C and D and about 20 image-set stills are generated and converted to JPEG. Each is labelled AI-made in the README, listed with its prompt in the [asset register](../assets/README.md), checked for people with the result recorded, and annotated with ground truth and regions. | [#23](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/23) |
| <a name="u3"></a>U3 | Planning rules | Conflicts, path options with costs and holds, relief eligibility, R1 to R7 and the rule-only plan reproduce the worked example and Case B exactly, including C4 with an open C6. They pass the limit tests. Pure Python, no model. | [#24](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/24) |
| <a name="u4"></a>U4 | Incident reducer, gates and packages | `/cases`, `/snapshot` and `/state` with the event log, revisions, the bundle and plan state machine, both plan checks, withdrawals, crew matching, package drafts with revision-bound approvals, immutable approved snapshots and the rule-only comparison. CI covers the approval and package rows of the evaluation, case C's missing crew, and alternatives after both `reject` and `askAlternative`. | [#25](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/25) |
| <a name="u5"></a>U5 | Model client and vision check | First, capacity is set to 30, the control-plane model binding check passes and fails closed on mismatches, and a budget-checked smoke call succeeds with the operator's identity. Then the shared model client, the device boundary and `/vision` work in all three modes, with validation and the record fallback. Stub, boundary, endpoint and invalid-output tests pass. Live A, C and D pass three times. Their Replay and Offline entries exist, and the measured token use is reported. | [#26](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/26) |
| <a name="u6"></a>U6 | Planning agent and explanations | `/plan` and `/explain` work with the Agent Framework agent, tools, limits, trace and all three modes. Stub tests cover bad IDs, constraints, limits and typed reasons: quoted only in the user message, over-long text rejected, and an invalid constraint falling back. Live A with both alternatives passes three times. The recording script produces the full Replay manifest, and Offline covers the same branches in four languages and both perspectives. | [#27](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/27) |
| <a name="u7"></a>U7 | Incident frame and Infrastructure view | Using `frontend-design` and the shared components:<br>• case, mode and beat controls;<br>• the alarm with the snapshot and evidence highlighting for O1 to O5;<br>• crews, closure, field report, confirmations and packages;<br>• notices, reviewer and action.<br>The frontend registration exists. The backend lists UC-001 only when the local preview setting of `dev.py --presenter` is on. Unit, browser, keyboard and automated accessibility tests pass in four languages and both themes. | [#28](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/28) |
| <a name="u8"></a>U8 | Transport view, agent panel and rule-only comparison | The card board shows:<br>• bundles with Accept, Reject with reason and Alternative, sign-off and plan approval;<br>• evidence links from card values to duty and option;<br>• the agent panel with the trace;<br>• the rule-only comparison with reorder and acceptance counts;<br>• explanations from `/explain`, with template text until they arrive or when a card has none;<br>• Replay as the presenter's default mode.<br>Browser tests cover beats 3 to 5 of case A, case B, the C5b replacement and «not recorded in Replay», with the same accessibility checks as U7. | [#29](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/29) |
| <a name="u9"></a>U9 | Local verification | Every acceptance criterion passes locally in the real shell with `dev.py --presenter` and the preview setting, in Live and Replay. Screenshots cover German and French, both perspectives and both themes. The Live evaluation and the image-set report have run. Sanitised evidence is posted in the parent issue. | [#30](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/30) |
| <a name="u10"></a>U10 | Deployment and publication | The release gate verifies the model binding. The ACR-built image is deployed with UC-001 published, and the app identity's Live vision and agent calls succeed. The catalog lists UC-001 with both perspectives, its deep link works, and signing out mid-incident clears it. A deployed walk-through with the owner's sign-in passes, and the deferred HUB-011 checks in #19 pass. | [#31](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/31) |

## Verification

Walk through the [scenario](../../use-cases/uc-001-line-blockage-response.md#demo-scope) in German and French, from both perspectives, in Live and Replay, then case C. Test the screens in all four languages at 1366 × 768 and 1920 × 1080 in both themes. Post the model version, run IDs, check results and sanitised screenshots in the parent issue, not traces or user identifiers.

| Acceptance criterion | How we check |
| --- | --- |
| Evidence: O1 to O5, card values, package fields; missing information shown as unknown, `null` or «not verified» | Click every item of case A in both views. Browser tests assert the opened field, the highlighted region, «no record field» for O3 and «no record field or image region» for O4 and O5. |
| Perspective, mode, synthetic data and review notice on every screen | Screenshots of every screen, including errors, «not recorded in Replay» and the empty case C. |
| Reviewer and review action per AI result and perspective | Switch perspective on observations, crews and cards, and check that names and actions change together. |
| Language changes templates and model output and keeps approvals; typed text stays, marked untranslated | Cycle DE, FR, IT and EN mid-approval in Live and Replay; only `/explain` is called. |
| Switching perspective keeps the incident, beat and approvals | Browser test at each beat. |
| R1 to R7 values equal the fixtures; «not verified» and R4 failures | CI limit tests and a comparison of every value shown on the board with `expected/`. |
| Gates: runnable only after acceptance, plan check, sign-off and confirmation; plan approval only after the final plan check; rejecting C5 returns C1 to proposed; alternatives only from the solver | CI and browser tests that try every blocked action. |
| Replacing C5b after plan approval withdraws only B-3415's sign-off, its confirmation and the plan approval | CI and browser test. |
| The bus card shows only reachable departures with the rotation | Compare with the spec's bus times. |
| Case C and Case D results | Live and Replay. |
| Device boundary; image fixtures checked for people | CI boundary test and U2's recorded checks. |
| Golden packages and approvers | CI equality and history tests. |
| Modes, run IDs, trace cleared, same travel-time table without routing | CI stub test; browser check of run IDs and of a cleared trace after ending a Live session. |
| Rule-only view with solver rank, agent choice and reorder count | Browser test; compare with the agent's picks. |
| Nothing changes without a person; nothing is sent outside the demo | Review of side effects; browser test that AI results alone never change a state. |

Repeat the [foundation checks](hub-foundation.md#verification) that the first demo closes, including the deferred HUB-011 checks in [#19](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/19), with keyboard and automated accessibility checks on the demo's own screens. Mark those requirements Implemented only after verification.

## Risks

- **The rules do most of the work.** As the [critique](../../use-cases/uc-001-line-blockage-response.md#critique) says, the rule-only comparison stays visible, and the agent panel shows which steps are code. Presenters credit the AI only with comparing record and still, its choices and its explanations.
- **Spec arithmetic.** U3 recomputes every number in the worked example. If one is inconsistent, fix the spec in the same pull request where the change only corrects a calculation. Ask the product owner where it would change what the demo shows.
- **Variable model output.** Validation drops anything not backed by the solver or the record, and Replay gives presenters a predictable run. Re-record Replay after any prompt or model change.
- **Latency.** A Live vision call or explanation call may take tens of seconds. Show progress and keep the limits above. Presenters start in Replay (see [Modes](#modes)), and cards show their template text until a Live explanation arrives.
- **Presenter text.** A typed reason could try to steer the agent. It reaches the model only as quoted data, and code validates every constraint against the fixtures and the solver, so a reason can narrow the options but never add one (see [Reason text](#planning-agent-steps-9-11-and-12)). Azure's prompt shield also refuses jailbreak-style text.
- **Generated stills.** A generated image proves nothing about real detection, so the image set reports results without a pass mark. The coding agent generates the stills with its image tool from synthetic scene descriptions, outside the hub's Azure resources, and no demo data is processed there.
- **Dependency churn.** Agent Framework releases often. Lock versions with uv and recheck Microsoft Learn before upgrading.
- **Size.** Two views with many states. U7 and U8 share the incident frame and event log, and each view has its own browser tests.

## Open points

None.
