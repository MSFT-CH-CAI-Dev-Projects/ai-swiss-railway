# Implementation plan: UC-002 Passenger information during disruption

**Status:** Approved (review agent under decision 0010, 2026-12-24)

**Spec:** [UC-002: Passenger information during disruption](../../use-cases/uc-002-disruption-passenger-information.md) (Scoped)

**Parent issue:** [#50](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/50)

**Hub requirements:** [HUB-001 to HUB-021](../hub-requirements.md#overview). Builds on the Implemented [hub foundation](hub-foundation.md) and on what [UC-001's plan](uc-001-line-blockage-response.md) added: the verified model client, the release gate's startup check and the catalog's `PUBLISHED` set.

**Decisions:** [0003 stack](../decisions/0003-react-and-fastapi-stack.md), [0004 hosting](../decisions/0004-azure-container-apps-hosting.md), [0005 AI and region](../decisions/0005-switzerland-north-and-ai-services.md), [0006 sign-in](../decisions/0006-sign-in-with-entra-id-and-user-assignment.md), [0009 remote builds](../decisions/0009-remote-container-builds.md), [0010 delegated reviews](../decisions/0010-delegated-reviews-and-reserved-decisions.md), [0011 tool-calling agents](../decisions/0011-tool-calling-agents-in-the-hub-backend.md) and [0012 typed presenter text](../decisions/0012-typed-presenter-text.md). No new decision: everything here affects only this demo.

## Summary

One closure, three cases and a set of gate tests, in the Transport view. Plain code ingests the approved event packages from UC-001, maps them to event message versions, computes the diff and checks bays, time meanings, step-free claims, durations and lengths. gpt-5.1 checks every claim of the 12 channel drafts against the current version, the lift outage and open dispatcher notes, proposes corrections where the fields support them and explains each finding in the interface language. Code validates every citation, sets the draft states, re-checks proposals and edits, and runs the publish gate before the mock channel. The browser holds the session as an event log, and the backend recomputes it on every request and stores nothing.

## Architecture

```mermaid
flowchart TB
    subgraph Browser["New UC-002 route in the shared React shell (Transport only)"]
        Frame["Case frame: case, mode, scenario clock, reset"]
        Intake["Package intake and version mapping"]
        Board["Review board: diff, drafts, findings, sources, proposals, approvals"]
        Extra["Handover, gate tests, publication log, template comparison"]
        Log["Tab memory: session event log and traces"]
        Frame --> Intake & Board & Extra
        Board <--> Log
        Extra <--> Log
    end
    subgraph API["New /api/uc-002 routes behind the foundation's Presenter guard"]
        Cases["Cases and case sheets"]
        Check["Claim check per language group"]
        Propose["Proposals per language group"]
        Explain["Explanations in the interface language"]
        Reducer["Session reducer: ingest, versions, diff, rules, merge, states, approvals, gate, log, comparison"]
        Recorded["Replay manifest and Offline output"]
        Fixtures["Runtime fixtures in the image, with the shared golden packages"]
        Check & Propose --> Reducer
        Reducer --> Fixtures
        Cases --> Fixtures
    end
    Log -->|"events, request"| Check & Propose & Explain & Reducer
    Check & Propose & Explain <-->|"Live"| Model["Shared regional gpt-5.1 (existing)"]
    Check & Propose & Explain -->|"Replay, Offline"| Recorded
```

The [foundation](hub-foundation.md#architecture) supplies hosting, sign-in, the shell with language and the perspective indicator, the themes and shared components. UC-001 supplies the verified model client `hub_api/model.py` and the mode pattern. UC-002 adds:

- a route in `src/frontends/hub/src/uc-002/`, registered in the shell, with the perspective indicator for Transport (one perspective, so no switch);
- a package `src/backends/hub-api/src/hub_api/uc002/`, its router included before the shell's catch-all page route;
- fixtures in `data/synthetic/uc-002/`, plus the shared package contract described below.

No new Azure resource, database, storage, retrieval service or tracing backend. Azure Translator stays out of scope; the spec lists it only as an optional later comparison.

## Azure services

Checked **2026-12-24** against Microsoft Learn. UC-001 already calls the same deployment from the app identity, so no smoke test is needed before the claim check.

| Service | Purpose in this demo | Region and availability (checked on) | Authentication |
| --- | --- | --- | --- |
| [Azure OpenAI in Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure), existing gpt-5.1 `2025-11-13` deployment | Steps 5 and 7, and the explanations: Chat Completions with strict [structured outputs](https://learn.microsoft.com/azure/foundry/openai/how-to/structured-outputs) (a JSON schema in `response_format` with `strict: true`). Strict mode takes no type-specific keywords such as `pattern`, `minLength`, `minimum` or `minItems`, and only `anyOf` unions (rechecked 2026-12-24), so `uc002/contract.py` checks those constraints in code, and a test keeps them out of the schema. No tools, no images. | Switzerland North, Standard (regional), capacity 60 (60,000 tokens and 600 requests per minute) since U4, see [Limits](#limits); checked 2026-12-24. The release gate verifies the binding at every rollout. No HUB-015 exception and no Global or Data Zone fallback. | Entra token via `DefaultAzureCredential`, existing account-scoped inference role of the app identity. |
| Azure Container Apps and ACR Tasks, existing | Serve the new routes; build the image with the runtime fixtures. | Existing foundation resources. | Existing Easy Auth, `Presenter` role and identity-based pull. |

**Capacity:** Azure counts a request's input and its output-token limit against the tokens per minute. One claim check is four calls, one per language group, each reserving about 7,000 tokens in the pacer (its input estimate plus the 3,000-token output limit), so a check alone stays under 30,000 tokens per minute, but checks back to back don't. U4 therefore raised the capacity to 60. UC-002's own limiter keeps several of its requests within the budget, and Azure's limit stays authoritative (see [Limits](#limits)).

**Monthly cost (HUB-016):** No new service, so only tokens add cost. Prices as in [UC-001's plan](uc-001-line-blockage-response.md#azure-services): a conservative bound of USD 1.40 per million input and USD 11 per million output tokens for regional Standard gpt-5.1 ([price list](https://azure.microsoft.com/pricing/details/azure-openai/), checked 2026-12-23).

| Item | Estimate per month |
| --- | --- |
| Twenty Live walk-throughs of cases A, B, the broken-citation variant and C, each with the template comparison and two language switches: about 50 calls, 150,000 input and 45,000 output tokens, or USD 0.75, each | USD 15 |
| Evaluation and recording during the build: three rounds of the Live evaluation and one recording run, about 200 calls | USD 4, in build months only |
| Remote builds: about 20 more ACR Tasks runs | under USD 1 |
| Container Apps: within the monthly free grant; zero replicas when idle | USD 0 |
| **UC-002 adds** | **about USD 20** |
| **Hub total with UC-001 and UC-002** | **about USD 40 to 55**, under 6% of the CHF 1'000 maximum |

Replay and Offline cost nothing. A per-session limit (see [Limits](#limits)) stops Live calls well before a loop could matter. The owner's monthly review compares this estimate with actual spend.

## Data and contracts

### Synthetic fixtures

The fixtures cover every row of the spec's [Synthetic data to prepare](../../use-cases/uc-002-disruption-passenger-information.md#synthetic-data-to-prepare). All names, places, IDs and texts are fictional; catalogue sentences are synthetic adaptations of V580 sentence families, not approved industry wording. Each fixture folder's README states how its content was made and that no domain expert reviewed it (HUB-001, HUB-019). Runtime and evaluation data live in separate subtrees, as for UC-001.

| File or folder | Contract |
| --- | --- |
| `shared/events-0117.json` (exists) | Golden payloads PKG-0117-1 to PKG-0117-3, the one fixture that tests both specs. U1 moves the approver-by-field table (which role approves which protected field, with its label) from `uc-001/runtime/roles.json` into this file, and UC-001 reads it from there with unchanged results. U1 also adds the file to the build allowlist and copies it to `/app/fixtures/shared/`. Both demos read it from a shared fixture root (`HUB_SHARED_FIXTURES`, default `fixtures/shared`; `dev.py` passes the repository folder) through `hub_api/shared.py`. In the container, a missing file logs `SHARED_FIXTURES_UNAVAILABLE`, which the release gate's startup check rejects. |
| `uc-002/runtime/situation.json` | Event VTB-2027-0117: the editorial part of each scripted save (versions 1 to 7), such as `nextInformationAt`, the duration key, `validityEnd`, `stepFreeRoute` (none in every version) and the wording presets per message element and language. The approved facts come only from packages. Plus related situation VTB-2027-0032 (lift outage at Brunnwil, `liftFailure`, active since 11.01.2027). |
| `uc-002/runtime/packages.json` | PKG-0117-4 in the shared package schema (bay D until 18:15, bay C from 18:15, approved by the replacement-bus dispatcher alone at 18:11), and the test package that changes the service segment with only the dispatcher's approval. |
| `uc-002/runtime/drafts/A.json`, `B.json`, `C.json` | The 12 starting drafts per case (ID `{channel}-{language}`, channel, language, version based on, text; the size comes from the channel profile), with the seeded issues of case A. Case B′ uses case B's drafts. One of case A's consistent drafts, `app-fr`, paraphrases a catalogue sentence instead of quoting it and must not be flagged. |
| `uc-002/runtime/notes.json` | NOTE-0117-04: received 18:08, effective 18:15, the German text from the spec. |
| `uc-002/runtime/catalogue.json`, `channels.json`, `cues.json` | 15 sentence families in four languages, each with a template slot, the field values it applies to and gaps that name fields. They come in the sizes the channels use, S for displays and L for announcements and the app; no demo channel uses M. The channel limits and required elements. The cue lists per language from processing step 4. All derived for the demo. |
| `uc-002/runtime/cases.json` | Per case: the start state (current version, published drafts), the scripted arrivals (packages, versions, the note) with their scenario times, the preset edits (`app-de` in case A, `display-de` in case C), case C's two preset handover decisions (a phone call without a package, and PKG-0117-4) and the gate tests G1 to G3 with their origins. Case B′ is case B with the broken-citation fixture `runtime/fixed/B-prime-fr.json`: a fixed model response for the French group in which `display-fr` cites `replacement[0].bay` as «C» in version 5, labelled «test fixture» on screen. |
| `uc-002/runtime/replay/`, `offline/` | The [Replay manifest](#modes) and pre-authored Offline output for the same branches. |
| `uc-002/evaluation/expected/` | `versions.json` (versions 1 to 7, text checks and diffs), `ingest.json` (accepted and rejected packages, and which handover decisions close the note), `case-{a,b,b-prime,c}.json` (rule findings, expected claims, draft states, the proposals' required properties, publication and the comparison counts for regeneration alone and after the shared AI review), `gate-tests.json`, and the generated `template.json` and `proposed.json` (each draft after its hand-authored proposal, for the re-check). |
| `uc-002/evaluation/responses/` | Hand-authored model responses for every scripted check (`checks.json`: drafts and template output of cases A, B and C, before and after the note and version 7) and proposal (`proposals.json`), in the result contract of `hub_api/uc002/contract.py`. CI stubs answer with them, so U2 and U3 can test the board before any Live call. Explanation responses come with U5. |
| `uc-002/evaluation/build.py` | Expands the hand-written claim lexicon and proposals into `responses/`, composes `expected/template.json`, writes the B′ fixture, and asserts every channel limit and the proposals' required properties. A test runs it with `--check` and fails when an output is stale. Standard library only. |

U1 adds `!data/synthetic/uc-002/runtime/**/*.json` and `!data/synthetic/shared/events-0117.json` to the root allowlist (`.dockerignore`), and Dockerfile `COPY` lines to `/app/fixtures/uc-002/` and `/app/fixtures/shared/`. The staging test shows runtime files included and evaluation files excluded. U1 delivers the validating loader (`hub_api/uc002/fixtures.py`) and U3 calls it at startup: the backend validates every fixture and the Replay manifest with Pydantic at startup, logs `UC002_FIXTURES_UNAVAILABLE` if the folder is missing, and an invalid fixture stops the app before it serves a request, as for UC-001.

### Session event log

The browser keeps one ordered log per case and mode; every route receives it, and a reducer in `uc002/session.py` replays it.

- **Envelope:** `caseId`, `mode`, the fixture version, the tab's session `epoch` and `events[]`. Each event has a sequence number, a kind, a scenario time (`HH:MM` on the scenario date, never earlier than the previous event or the case's opening time) and a typed payload.
- **Scripted steps:** `ingestPackage` (package ID), `receiveNote` (note ID) and `saveVersion` are the case script's steps. Each must be the next step of the script, at its scripted time, and no other event may come later than a pending step, so arrivals apply before any later check, approval or publication. A new note makes every earlier check result outdated, so steps 3 to 8 run again.
- **Editor actions:** each names the draft revision it acted on; an accept or edit creates the next one.
  - `saveVersion`: names the package and the `base` version it builds on, and may carry `wording`, the adjusted text per message element and language (at most 500 characters each, typed presenter text). The facts come from the last accepted package, carried forward with their provenance; `nextInformationAt`, the duration key, the validity end and `stepFreeRoute` come from the scripted save, and the wording starts from the scripted preset. The event has no field for a fact, so a save can't change one. Step 4 checks every adjusted text against the version it would save, and any finding rejects the save. The first accepted package gets the situation number and becomes version 1.
  - `acceptProposal` and `rejectProposal` act on the pending proposal for the draft's current revision; only a proposal that passed the re-check can be accepted. `editDraft` carries the final text (at most 500 characters, typed presenter text under [decision 0012](../decisions/0012-typed-presenter-text.md)) and must change it.
  - `recordDecision`: the note, the bay, the time it applies from and the package it rests on, or none. The reducer checks it when it is recorded and keeps the reason it fails, if any (see [Rules](#rules-steps-1-to-4-6-8-10-and-11)). A decision that holds closes the note once the version mapped from its package is saved, whether the save comes before or after the decision.
  - `approveDrafts` lists each draft's ID and revision, as the confirmation listed them. A draft that is unchecked, in «handover» or in «cannot verify» can't be approved. Several drafts in one event must all be without findings; a draft with findings can be approved on its own, and the gate decides at publication.
  - `publish` sends every draft with a current approval that isn't published yet through the gate and logs its revision, origin, final text, source snapshot and gate codes; only passing drafts reach the mock channel. `runGateTests` runs G1 to G3 in the case they belong to.
- **Result events:** `checkResult` and `proposalResult` carry a report: the target (drafts or template output), the language group, the snapshot it was computed for (version, open notes, and the revision of each of the group's drafts; none for template output), mode, run, epoch, and the answer in the model contract or a failure code. Every request carries the tab's session epoch, which a reset or a change of case or mode renews; the frontend discards any response for another epoch, revision or source snapshot before logging it, and the reducer rejects one that slips through. Case B′'s French group must carry its test fixture's answer with the run `testFixture`. The reducer re-validates every logged result on every request (see [Claim check](#claim-check-steps-5-and-6)), so draft states never come from the browser.
- **Draft states:** from the latest check result for the draft's current revision and snapshot, «no contradictions found», «findings», «handover» or «cannot verify». Without one, a received draft is «unchecked», and a revision a person made (an accepted proposal or an edit) shows its rules-only re-check: «re-checked» when it passes, otherwise «findings» or «handover». The re-check never clears «handover» or «cannot verify»: if the latest check result for the draft at this snapshot left it in one of them, a later revision keeps that state, with the check's rejected output, until a check result for the new revision arrives. Template output has the same states, except «re-checked».
- **Binding:** an approval holds for one draft revision against one source snapshot (version, related situations, open notes). A new revision, version or note withdraws it, and the draft goes back to review.
- **Rejections:** the reducer rejects the first event that breaks a rule, for example a save before its package was accepted, an approval of an outdated revision or of a draft whose state blocks it, a result for an outdated snapshot or revision or another session, or a publication without a current approval. The rejection codes are listed once, in `uc002/session.py`.

```json
{ "seq": 9, "kind": "editDraft", "at": "16:52", "draftId": "app-de", "revision": 1, "text": "… Bitte folgen Sie der Signalisation zum Abfahrtsort des Ersatzverkehrs." }
```

Edits and adjusted version wording are re-checked and gated by rules only (steps 2, 8 and 10). A later claim check or proposal, for example after a new note, reads each draft's current revision and the current version, so typed text can reach the model under decision 0012: quoted as data in the user message, in its own language, capped at 500 characters, with the result validated in code. Typed text is shown as entered, marked untranslated, and stays out of logs and traces.

### API

All routes are relative to `/api/uc-002`, require `Presenter` through the foundation's middleware and return `Cache-Control: no-store`. The client handles sign-out and expiry like UC-001's: on a redirect or 401 it clears the session and starts sign-in. Requests reject unknown fields and are limited to 256 KiB. `perspective` must be `transport`. Errors carry only a code: 404 `unknownCase`, 413 `requestTooLarge`, 422 `invalidRequest` (also for a `caseId` that differs from the route), 409 `fixtureVersionMismatch`, 409 `eventRejected` (with `seq`, `kind` and `code`), 503 `liveUnavailable`, 429 `sessionLimit` and 404 `notRecorded`.

| Method and route | Request | Response |
| --- | --- | --- |
| `GET /cases` | None | Cases A, B, B′ and C with title key, scenario date, opening time and the fixture version. No expected results. |
| `GET /cases/{caseId}` | None | The case sheet: packages with the approver table, the scripted saves, related situations, notes, starting drafts, catalogue, channel profiles, the history and scripted steps with their times, the preset edits and decisions, the gate-test texts and which language groups answer from a test fixture. No expected results. |
| `POST /cases/{caseId}/state` | Envelope | The session as codes and values; the frontend renders the text: ingest results with the missing approver, the version list and mapping, the diff (metadata apart from content), the next scripted step, per draft the rule findings, the merged findings with sources (each field with its provenance) and origin (rules, AI or both), the rejected model output with its reason, the state, proposals with their re-check, approvals, gate results, the publication log, open notes with their conflicts, decisions with their reasons, the template output with its review, and the comparison counts. |
| `POST /cases/{caseId}/check` | Envelope, `target` (`drafts` or `template`), `language`, `perspective` | `{results, trace, calls}`: one `checkResult` per language group with its typed claims, run and failure code, if any; `calls` counts the Live model calls made, retries included, for the tab's limit. Reads each draft's current revision and the current source snapshot. In Replay or Offline, a group without an entry answers 404 `notRecorded` with the missing `groups`. |
| `POST /cases/{caseId}/propose` | Envelope, `target`, `language`, `perspective` | `{results, trace}`: one `proposalResult` per draft with confirmed findings whose correction the fields support: the proposed text, the sentences changed and the re-check. |
| `POST /cases/{caseId}/explain` | Envelope, `language`, `perspective` | `{explanations, trace}`: one text per finding in scope in the selected interface language, with its run. Reads only the retained findings and their evidence, never an edited text. A finding without a valid text keeps its template. Never changes a state; the frontend discards a late answer for another language or an earlier session. |

### Stored data

Nothing on the server. The tab holds the event log, results and traces. Reset, switching case or mode, sign-out, session expiry and reload clear them. Logs contain only codes, counts and durations (HUB-018).

## AI design

### Language and perspective

Every AI route takes `language` and `perspective` explicitly. Claims and proposals are language-neutral with respect to the interface: a proposal is always in its draft's language and size. Only explanations follow the interface language, so a language switch calls only `/explain`, and every accept, edit, reject and approval stays. The prompts name the Transport perspective and the customer information editor as the reviewer.

### Rules (steps 1 to 4, 6, 8, 10 and 11)

Plain code in `uc002/rules.py`, `diff.py`, `gate.py` and `template.py`:

- **Ingest (step 1):** validate the package against the shared schema. Its protected fields are cause, cause status, cause basis, closed track section, service segment, reopening forecast and `replacement`; `sources`, `approvedAt` and `approvedBy` are provenance. As in UC-001's package builder, changed fields are compared with the last *accepted* package, and on the first package a field counts only if it is set (not null and not empty). Each changed field needs its owner from the approver table in `shared/events-0117.json`. A rejected package names the missing approver and creates no version. The golden packages pass unchanged through both demos' code.
- **Versions (steps 1 and 2):** a version is the last accepted package's facts, one to one, plus the editorial fields of the save, except that `replacement` keeps only the entries still in force when the version is saved: an entry whose `until` is at or before `versionedAt` is dropped. So version 4 (16:40) holds only bay D from 16:40 at `replacement[0]`, its diff reads `replacement[0].bay B → D, from 15:00 → 16:40` as in the spec, and version 7 (18:12) holds both time-qualified entries. Passenger text uses only the service segment; the closed track section stays internal. The scripted saves reproduce versions 1 to 7 of `expected/`, including the wording-only versions 3 and 6.
- **Diff (step 3):** field by field between the new and the previous version, with metadata listed apart from content. Load related situations for the affected stops and every open note.
- **Checks (step 4):** split text into sentences; find bay letters after the bay words, clock times and step-free cues from `cues.json`; classify each time's meaning by the sentence's cues; then apply the spec's bay, time-meaning, step-free, duration, required-element and length rules.
  - A bay claim is compared by stop and validity interval: it passes when a `replacement` entry for that stop names the bay for the time the sentence refers to, and names the entry's end or later start time where the spec requires it. A claim is `stale` only when it fails and equals a value of an earlier version.
  - A note's bay sentence is checked the same way against the version, which yields the handover in case C: bay C from 18:15 against bay D with no end time.
- **Handover resolution:** a note closes only when the editor records a decision that rests on an accepted package changing the same fact (here `replacement` at Brunnwil, Bahnhof) for the note's effective time, approved by its owner, with the recorded value and interval equal to that package's, and saves the version mapped from it. A decision without such a package, with an unrelated package, or with a value or interval the package doesn't state, leaves the drafts blocked. Bay D until 18:15 and bay C from 18:15 then pass; an unqualified bay D is blocked.
- **Validation and merge (step 6):** see [Claim check](#claim-check-steps-5-and-6).
- **Re-check (step 8):** step 4 on every proposal and every edit. A failing proposal can't be accepted unchanged. A passing re-check resolves a finding the editor acted on, but never clears «handover» or «cannot verify»; nor does rejecting a proposal.
- **Gate (step 10):** step 4 on the exact final text of every approved draft against the sources current at publish time. Drafts in handover or cannot verify, and drafts whose approval no longer matches their revision and source snapshot, are blocked. The gate-test panel runs G1 to G3 through the same gate as approved final texts with their origins, so they fail for their rule reasons, not for a missing approval.
- **Template (step 11):** regenerate all 12 drafts from the current fields with catalogue sentences, then score it as described under [Template comparison](#template-comparison).

Where the spec leaves a detail open, U2 derives the rule, records it here and reproduces every rule result of the worked example. The rules U2 derived:

- **Text:** sentences split at line breaks, then after «.», «!» or «?» followed by a space and a capital, so «ca. 17:30» stays whole. Cues match without regard to case at the start of a word, so «stufenfrei» covers «Stufenfreier». A bay letter is a capital letter right after a bay word («Kante D»); a from or until cue counts only before a clock time, so «ab Kante D» is a place.
- **Claims:** a bay claim spans the bay word and letter, a time claim the time, and step-free and duration claims the sentence without its full stop. A time's meaning is reopening if the sentence has a reopening cue, else next update with a next-update cue, else bay with a bay claim, else other.
- **Bay:** a bay claim passes when an entry of the current version names the letter and the sentence names the entry's end, if it has one, and its start, if it starts after the version was saved. Codes: `bayNotInForce` (no entry names the letter) and `bayTimeMissing`. A bay time that isn't an entry's start or end gets `bayTimeNotBoundary`.
- **Times:** `reopeningWithoutForecast` when a reopening time has no forecast (status unsupported, missing fact `times.reopeningForecast`); `validityEndInText` for the validity end, whatever the meaning; `timeMeaningMismatch` for the information time outside a next-update sentence, a next-update time other than the information time, or a reopening time other than the forecast; `timeWithoutSource` for any other time no field states.
- **Stale:** a failing claim is `stale` when it would pass against an earlier version, citing the latest such version, so «corsia B» equals version 3 and an unqualified «Kante D» at version 7 equals version 6. Other failures are contradictions.
- **Step-free:** with an active lift outage, only the filled catalogue sentence about no step-free access passes; anything else gets `stepFreeWithoutRoute` (no `stepFreeRoute`) and `stepFreeDuringOutage`, citing the outage. Related situations are those active on the version's date at the segment's stations or the bus stops.
- **Duration and draft rules:** a duration sentence must equal a size of the catalogue duration sentence that applies (`durationMismatch`). App drafts must contain the current version's title, reason and duration text in their language (`missingElement`), and every draft must fit its channel (`tooLong`).
- **Notes:** a note states a bay only in a clause that names it with a from or until time. It conflicts when the version's entry in force from that from time, or just before that until time, names another bay. A draft's bay claim whose entry covers the note's time with another bay becomes `sourceConflict`, and the draft goes to «handover».
- **Decisions:** checked in this order: `noPackage`; `packageNotAccepted`; `packageUnrelated` (approved before the note arrived, or not changing `replacement`); `valueNotInPackage` (the package's bay at the note's time differs); `intervalNotInPackage` (that entry starts at another time). A decision that passes closes the note when the version mapped from its package is saved.
- **Versions:** a save maps the last accepted package. Ingest compares changed fields with `hub_api/shared.py`, the same code UC-001's package builder uses.
- **Comparison by code alone:** per draft, an issue is a rule finding other than a handover, or a draft rule. Regeneration avoids an issue when the template's draft for the same channel and language has none. A gate block is any gate code on the candidate text, which is gated as if approved, and a handover is a draft with a source conflict.

### Claim check (steps 5 and 6)

- **Call:** one structured call per language group (the display, announcement and app drafts of one language), so four per check, in `uc002/claims.py`. The prompt gets the drafts with IDs and versions they were based on, the current version's fields and that language's texts, earlier values of each changed field, the diff, the related situations and each open note with ID, time received and full text. Each draft also lists the spans and claim types the rules detected, without their verdicts, so the model covers every rule claim. Fields are flattened to leaf paths, as citations name them, and version metadata isn't citable. Values are data, not instructions.
- **Output:** a strict schema: per draft, every claim with its verbatim span, claim type (`bay`, `time`, `duration`, `route`, `stepFree`, `other`), the time's meaning (`reopening`, `nextInformation`, `bay`, `validityEnd`, `other` or none), status (`supported`, `contradiction`, `stale`, `unsupported`, `sourceConflict`), one or more citations (a field path, version and value; a related situation and field; or a note ID and verbatim passage) and the missing fact as a field path, or none. Citations name leaf fields only, such as `replacement[0].bay`, so every cited value is a string or none and the schema stays strict. No free text and no IDs the code doesn't know.
- **Validation:** code re-runs it on every request for every logged result.
  - The answer must list each draft of its group exactly once; a missing draft gets «cannot verify».
  - Every span must occur in its draft and every passage in its note. Every cited field must exist in the cited version or situation with the stated value, and fit the claim type: a bay claim cites a `replacement` entry for that stop or a note passage, a time claim the field of its meaning, a step-free claim `stepFreeRoute` or the related situation. A `stale` claim cites the current field and the earlier version it equals. A missing fact is either a field of the current version that is empty, such as `times.reopeningForecast`, or, for a source conflict, the fact and time window in conflict, which code derives from the validated conflict (in case C, the bay for departures from 18:15). A source-conflict claim must cite the passage of a note clause the rules found in conflict, so the model can't invent a conflict. A source that couldn't be loaded is a failure, not a missing fact. The reason codes are listed in `uc002/claims.py`.
  - Code attaches each field citation's provenance (the version's package and its UC-001 `sources`); the model never supplies it.
  - Rule and model findings merge by overlapping span and the same claim type, and are marked as raised by rules, AI or both. A rule-detected claim the model doesn't cover keeps its rule finding, marked «rules only», with the sources the rules used. A finding only the model raised is marked «AI only».
  - **Coverage:** every claim the rules detect (each bay, clock time, step-free cue and the duration sentence) must be covered by a validated model claim before a draft can show «no contradictions found». A detected claim the rules pass but the model leaves out, or a draft returned with no claims, gets «cannot verify».
- **States:** a draft gets
  - «cannot verify» if a citation is invalid, a source is missing, its group's call failed, or rules and model disagree on a time's meaning. The screen shows the rejected output and its reason code, never drops it, and never turns it into «no contradictions found»;
  - «handover» if two sources state different values for the same fact and time window, by the rules or the model, with no proposal for that sentence;
  - «findings» for any contradiction, stale or unsupported claim. A rule finding stands even if the model calls the claim supported; the screen shows that only the rules raised it;
  - «no contradictions found» only when every check ran and passed, with the list of fields checked.
- **Template output:** the same call and validation run on the template's drafts when the comparison asks for the shared AI review.

### Proposals (step 7)

One structured call per language group with confirmed findings whose correction the current fields support (`uc002/proposals.py`), for drafts or template output alike. It gets the draft, quoted as data under decision 0012 when it contains typed text, the findings, the current fields with their meanings and the catalogue sentences for the draft's language and size. Each change it returns is one of:

- a deletion of a sentence, the only change allowed for an unsupported claim's value;
- an insertion or replacement with a catalogue sentence by ID, each gap naming a current field; code fills the values;
- a rewording of an affected sentence, in which every time, bay, place and step-free statement is a placeholder naming a current field with the matching meaning; code fills it. A literal time, bay letter, place name or step-free cue in the model's wording rejects the change.

A deletion may be paired with a grounded insertion, as in case A's English draft: the reopening sentence is deleted, and the next-update catalogue sentence is inserted with `times.nextInformationAt`. Code applies the changes, rejects any other change visibly with its reason, re-checks the text (step 8) and shows the result. Only a draft in «findings» gets a proposal, so none is requested for a handover or cannot-verify sentence. A deletion or replacement must target a whole sentence that holds a finding, a catalogue sentence must apply to the current fields, and each gap must name the field the catalogue declares for it. One rejected change rejects the draft's whole proposal; the reason codes are listed in `uc002/proposals.py`.

### Explanations

One structured call per interface language and set of findings in scope (`uc002/explain.py`). It gets each retained finding's codes, values, citations and missing fact, never the draft's edited text, plus a glossary of the statuses and fields and the language conventions (German `ss`, French spaces before colons, Italian voi form). It returns one text per finding, at most 300 characters. Code drops a text that mentions a time, bay letter, place, version or note not present in the finding's evidence; the screen keeps the finding's template text, and the text is labelled as an AI explanation of the finding, not as a source. Reasoning effort `none`, as for UC-001's explanations.

### Modes

- **Live** calls the model and shows a new run ID.
- **Replay** plays a manifest of recorded Live runs without inference. Each entry is keyed by the operation and a hash of its full canonical input: for checks and proposals the target, language group and the model's quoted input (draft revisions and texts, version content, related situations and open notes) and, for proposals, the finding set; for explanations every finding's claim, status, missing fact and evidence, and the interface language, so two findings with the same evidence never share a text. The scenario time isn't part of a check's key: the check input doesn't depend on the clock beyond the versions and notes that have arrived, which are in it. An input without a recording shows «not recorded in Replay» and never reuses a nearby result or calls the model. A recording script (`evaluate_uc002.py --record`, which keeps only steps that passed every round) drives every scripted step through the service layer in Live mode on a developer machine, from synthetic inputs only: case A before and after the DE edit and the language switch, case B, case C before and after the note and after version 7, and both template scores per case. A coverage test lists those steps and fails if one has no recording.
- **Offline** shows pre-authored output for the same branches, with explanations in four languages, labelled «pre-authored». `evaluate_uc002.py --offline` writes it from the hand-authored responses, keyed like Replay.
- **Test fixture:** case B′'s French group answers from its fixture in every mode, labelled as a test fixture.

Rules run in every mode, and a stub endpoint in tests proves that Replay and Offline make no call. Presenters start in Replay; Live is one switch away.

**Failures in Live:** a failed group call sets its drafts to «cannot verify» with a retry; a failed proposal call leaves the findings without proposals, with a retry; a failed explanation keeps the template text.

### Guardrails

The model never sets, estimates or rounds a reopening time, never reuses the information time or the validity end as one, never chooses between conflicting sources, never invents bays, routes or step-free alternatives, and never decides on closure, reopening, replacement service or compensation. Its output has no side effect: approvals and publication need the editor's actions, which the reducer checks, and the gate runs on every final text whatever its origin. A dispatcher note can only cause a handover; facts change only through an approved package (step 1).

### Limits

| Call | Limit |
| --- | --- |
| Claim check | Four calls per check, at most two at a time, each with at most 3,000 output tokens and a 90-second deadline. Reasoning effort starts at `low` and is set from the evaluation. |
| Proposals | One call per language group with findings, through the same pacer, at most 1,500 output tokens and a 60-second deadline. |
| Explanations | One call per interface language and set of findings, at most 1,500 output tokens, 60-second deadline, reasoning effort `none`. |
| Pacing | A limiter in `uc002/` reserves each UC-002 call's estimated input plus its output-token limit against the deployment's tokens per minute and runs at most four calls at a time, so a check's four groups run together. It is best-effort: it counts only its own process, not UC-001's calls or a second replica. Azure's limit stays authoritative: a throttled call retries once, and every call ends within its request's end-to-end deadline of 200 seconds, or fails with `limit`. The evaluation and recording scripts run one check at a time and never during a presentation. |
| Live session | At most 120 Live model calls per tab, counted in the tab and sent with each request, as for UC-001. It is a guard against loops in a presenter's session, not an enforced quota; failed calls and retries count too. After that the screen suggests Replay. |

All deadlines keep a request under the 240-second ingress timeout. U4 measures the scripted Live pace at capacity 30. If it throttles, U4 checks the quota and raises `HUB_MODEL_CAPACITY` to 60: a Standard deployment has no fixed charge per capacity unit, and the estimate above already prices the walk-throughs it allows.

### Template comparison

Per case and against the same source snapshot, the comparison shows the existing drafts beside the template's regenerated drafts:

- **Regeneration alone:** code steps 3, 4, 6 and 10 without model output: issues in the existing drafts that regeneration avoids, rule findings in the template output, gate blocks and handovers.
- **After the shared AI review:** steps 5 to 8 on both, with the same `/check` and `/propose` routes, re-check, handover and gate rules. Findings only the model made are listed apart and never credited to regeneration.

Code computes the counts per case from the runtime fixtures and the session; `expected/` is only CI's oracle. The comparison evaluates the gate on both targets' candidate texts without publishing them, so a template draft counts as blocked only for a gate rule, never for a missing approval. The counts are issues in the existing drafts and in the template output, issues regeneration avoids, gate blocks, handovers, and reviewer edits, counting each manually changed draft once; accepting a proposal unchanged isn't an edit. The demo offers no editing of template output, so its edits show «not exercised» rather than zero, and the view says that regeneration drops editors' free text. The shared AI review uses the claim checks of the drafts as received (revision 1) and of the template output at the current snapshot, and shows «not run» until both ran for all 12 drafts. A template is enough when both scorings give the same outcome for both targets and nothing in the template output is blocked or handed over. Case B shows equal outcomes and says a template is enough; case C shows the template's handover at version 6.

## Evaluation

The rule rows run in CI without a model. The AI rows run in the Live evaluation script `src/backends/hub-api/evaluate_uc002.py`, three rounds before recording, with the results and token use reported in the parent issue.

| Case | Expected result | How we check |
| --- | --- | --- |
| Ingest | PKG-0117-1 to PKG-0117-3 accepted unchanged, with the same changed fields as in UC-001; the test package rejected with the missing train controller and no version created | CI |
| A: rules | Exactly «corsia B» (stale), «18:00» (unsupported reopening time) and «Lift» (step-free with an active lift outage); diff with metadata apart | CI against `expected/` |
| A: claim check | The same three findings, each with valid citations and the missing forecast; the other nine drafts supported, including the `app-fr` paraphrase | Live evaluation, three rounds |
| A: proposals | IT «corsia D»; EN deletion plus the next-update sentence at 17:30; DE the no-step-free-access sentence; all pass the re-check; no reopening time or step-free route written | Live evaluation, three rounds; CI for the re-check |
| B | All 12 «no contradictions found», no proposals | CI for rules, Live evaluation for the claim check |
| B′ | `display-fr` «cannot verify» with reason code `citationValueMismatch`, the rejected output shown, no proposal, never publishable | CI |
| C | Every bay-naming draft and the version-6 template in «handover» with both sources and note times; a decision without a package, or with an unrelated one, leaves them blocked; after PKG-0117-4 and version 7, bay D without its end time is blocked, while bay D until 18:15 and bay C from 18:15 pass | CI with the hand-authored responses; Live evaluation for the claim check |
| G1 to G3 | Blocked with their reasons whatever the origin | CI |
| Approvals | A new version or note withdraws approvals; bulk approval lists its drafts; only approved drafts are published | CI |
| Comparison | Counts per case equal `expected/`, with regeneration alone and the shared AI review apart; equal outcomes in B; the template's handover in C at version 6 | CI |
| Explanations | One valid text per finding in DE, FR, IT and EN; dropped texts fall back to the template | Live evaluation, one round per language |

## Work packages

Each row becomes one `uc-002` Task and one pull request. Every package keeps the image deployable. The catalog lists UC-002 only with `dev.py --preview` until [U9](#u9) adds it to `PUBLISHED`; the preview tolerates a partial Replay manifest, the published catalog doesn't.

| # | Work package | Done when | Issue |
| --- | --- | --- | --- |
| <a name="u1"></a>U1 | Fixtures and shared contract | The runtime and evaluation fixtures above exist with READMEs, including the hand-authored check and proposal responses, except `replay/`, `offline/` and the explanation responses. The approver table lives in `shared/events-0117.json`, both demos read it from the shared fixture root, and all UC-001 tests pass unchanged in outcome. A fixture test validates schemas and cross-references, and a staging test shows the image admits the UC-002 runtime subtree and the golden fixture, and no evaluation data. | [#51](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/51) |
| <a name="u2"></a>U2 | Rules, gate and template | Ingest with approvals by changed field, versions from packages and editorial saves, the diff, the step 4 checks with bay validity intervals, handover detection and resolution, the re-check, the gate and the template reproduce `expected/` for cases A, B and C, the ingest test (golden packages accepted, test package rejected, an unrelated package not closing the note), G1 to G3 and the comparison's code-only counts. Pure Python, no model. | [#52](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/52) |
| <a name="u3"></a>U3 | Session reducer and API | `/cases`, `/cases/{caseId}` and `/state` with the event log: arrivals at their scenario times, versions, merge and states from re-validated results, proposals with re-check, accept, edit and reject, handover decisions that need a matching package, approvals bound to revision and source snapshot with bulk confirmation, publication with the gate and the log, and the comparison. CI covers every rule, approval and gate row of the evaluation, case B′, case A publishing all 12 approved final texts, a late result after a reset, adjusted version wording that can't change a fact, and a decision citing PKG-0117-4 with the wrong bay or time, using the hand-authored responses. | [#53](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/53) |
| <a name="u4"></a>U4 | Claim check and pacing | `/check` works in all three modes for drafts and template output, with the schema, validation, the shared pacer, limits and trace. Stub tests cover a missing draft, a draft without claims, a detected claim the model leaves out, invalid or irrelevant citations and passages, a failed group, rule and model disagreement, typed edits quoted only in the user message, and that Replay and Offline make no call. The Live evaluation of A, B and C passes three times, and the scripted pace at capacity 30 is measured. Replay and Offline entries exist for every scripted check; the proposal and explanation steps may still answer «not recorded». | [#54](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/54) |
| <a name="u5"></a>U5 | Proposals, explanations and recording | `/propose` and `/explain` work in all three modes with the change rules, re-check, validation, limits and trace. Hand-authored explanation responses exist for the stubs. Stub tests cover a rejected change, a literal value in a rewording, a dropped explanation and two findings with the same evidence getting separate recordings. The Live evaluation of the proposals passes three times and the explanations once per language. The recording script produces the full manifest, the coverage test passes, and Offline covers every scripted step with explanations in four languages. At startup the app logs `UC002_READY` only when the fixtures and both manifests validate and cover every scripted step. | [#55](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/55) |
| <a name="u6"></a>U6 | Intake, board and review | Using `frontend-design` and the shared components: case, mode and clock; package intake with the version mapping, the wording review before each save, and the rejected test package; the diff; the board with draft states; each finding with its sources and provenance, missing fact, origin, explanation and proposal; accept, edit and reject with the re-check; approvals with the bulk confirmation; publication and the log. The frontend registration exists, and the backend lists UC-002 only with the preview setting. Browser, keyboard and automated accessibility tests cover cases A and B, the DE → FR switch after accept, edit, reject and approval, and «not recorded in Replay», in four languages and both themes. | [#56](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/56) |
| <a name="u7"></a>U7 | Handover, gate tests and comparison | Case C's handover with both sources and note times, the blocked decision without a matching package, PKG-0117-4 and version 7; the gate-test panel for G1 to G3; case B′; and the template comparison. Browser tests cover case C, the gate tests, case B′ and the comparison with the same accessibility checks as U6. | [#57](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/57) |
| <a name="u8"></a>U8 | Local verification | Every acceptance criterion passes locally in the real shell with `dev.py --presenter --preview --live`, in Live, Replay and Offline. Screenshots cover German and French in both themes. The Live evaluation has run. Sanitised evidence is posted in the parent issue. | [#58](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/58) |
| <a name="u9"></a>U9 | Deployment and publication | `uc-002` is in `PUBLISHED`, and the published catalog lists it only after `UC002_READY`. The release gate's startup check requires `UC002_READY` and no `UC002_FIXTURES_UNAVAILABLE` (U1 already rejects `SHARED_FIXTURES_UNAVAILABLE`), and its unsigned challenge covers `/api/uc-002/cases`; gate tests show that a candidate failing either is rolled back. The protected rollout deploys the ACR-built image and passes. A deployed walk-through with the owner's sign-in passes: the catalog lists UC-002 with the Transport perspective, its deep link works, a Live check succeeds, and signing out mid-session clears it. | [#59](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/59) |

## Verification

Walk through the [scenario](../../use-cases/uc-002-disruption-passenger-information.md#demo-scope) in German and French, in Live and Replay, then cases B′ and C. Test the screens in all four languages at 1366 × 768 and 1920 × 1080 in both themes. Post the model version, run IDs, check results and sanitised screenshots in the parent issue, not traces or user identifiers.

| Acceptance criterion | How we check |
| --- | --- |
| Every finding opens each of its sources; missing information shown as missing | Click every citation of cases A and C; browser tests assert the opened field and version, the related situation, the note passage and the empty forecast shown as missing. |
| Perspective, synthetic data and review notice on every screen | Screenshots of every screen, including errors and «not recorded in Replay», with the translated unreviewed-content disclosure (HUB-019) and the AI-output, pre-authored and test-fixture labels. |
| Language: explanations follow DE → FR, decisions stay, `announcement-it` and its proposal stay Italian | Browser test mid-review in Live and Replay; only `/explain` is called. |
| Case A diff, states and the three findings raised by both | CI against `expected/`; browser test of the board. |
| G1 to G3 blocked whatever the origin; case A's seeded claims never reach the mock channel | CI and the gate-test panel; publication log after case A. |
| Case B: 12 «no contradictions found», no proposals | CI and browser test. |
| Case B′: «cannot verify» with the rejected output and its reason, no proposal, not publishable | CI and browser test. |
| Case C: handover with both sources, no bay proposal, publishing blocked; a decision without a package stays blocked | CI and browser test. |
| Case C: PKG-0117-4 and version 7 close the note; the gate blocks bay D without its end time | CI and browser test with an edit that keeps bay D. |
| Only approved drafts are published; bulk approval lists its drafts | CI and browser test. |
| Ingest of the golden packages; the test package rejected with its missing approver | CI equality test against `shared/events-0117.json`. |
| Template comparison per case, regeneration alone apart from the shared AI review | CI against `expected/`; browser test of the comparison. |

Repeat the deployed access checks with UC-002's routes: an unsigned request to the page and to `/api/uc-002/cases` is challenged by the release gate. The checks with an unassigned or removed account belong to HUB-011 and stay in [#19](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/19).

UC-002 adds no new release evidence beyond this; the parent issue links the existing evidence: the presenter denial checks of HUB-011 in #19, the fail-closed model binding (`tests/test_model.py` and the release gate's startup check), scale-to-zero and the replica limits (checked by the release gate on every rollout) and the 80% budget alert (foundation evidence in [#1](https://github.com/MSFT-CH-CAI-Dev-Projects/ai-swiss-railway/issues/1)). U3 and U4 add tests that typed text and principals never appear in logs or traces.

## Risks

- **A template may be enough.** As the [critique](../../use-cases/uc-002-disruption-passenger-information.md#critique) says, the comparison stays visible and case B says so. Regeneration is never credited with findings only the model made.
- **Rules carry the safety-relevant part.** The board marks each finding's origin, and presenters credit the AI only with paraphrase detection, reading notes, explanations and drafting.
- **Brittle cue lists.** Rule and model disagreement on a time's meaning gives «cannot verify», and the demo claims no gate coverage beyond its fixtures.
- **Model drift in FR and IT.** The `app-fr` paraphrase must stay unflagged in every Live round; proposals use catalogue sentences where they fit and pass the re-check.
- **Variable model output and latency.** Validation drops anything the sources don't back, and Replay gives presenters a predictable run. Re-record Replay after any prompt or model change. A check may take tens of seconds; the board shows progress per language group.
- **Throttling.** Four calls per check against 60,000 tokens per minute; see [Capacity](#azure-services).
- **UC-001 boundary.** The golden fixture and the shared contract file are the only coupling. A change to the contract changes both specs, the shared files and both demos' tests together.

## Open points

None.
