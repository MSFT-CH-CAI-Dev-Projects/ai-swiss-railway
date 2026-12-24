# UC-002 fixtures: passenger information during disruption

Synthetic data for [UC-002](../../../use-cases/uc-002-disruption-passenger-information.md), as listed in its [implementation plan](../../../docs/implementation/uc-002-disruption-passenger-information.md#synthetic-fixtures). Every company, place, situation number, note and text is fictional. No message comes from a real customer information system, and the catalogue sentences are synthetic adaptations of the public V580 sentence families, not approved industry wording.

- **Perspective:** `transport` (the customer information editor).
- **How it was made:** An AI coding agent wrote the runtime files and `evaluation/expected/` by hand in December 2026, from the values in the UC-002 spec and the shared golden packages, then derived the values the spec leaves open (listed below). The texts in German, French, Italian and English were written by the same agent; no translator reviewed them. `evaluation/build.py` generated the files marked *generated* below from the hand-written claim lexicon and proposals in the script.
- **Expert review:** No railway or customer information expert has reviewed this data (HUB-019). If one does, record the role and date here, never the name.

## Layout

The build image receives only `runtime/` (JSON files), copied to `/app/fixtures/uc-002/`. `evaluation/` stays out of the image and is used by tests and Live evaluation runs only. The golden packages PKG-0117-1 to PKG-0117-3 and the approver table are in [`../shared/events-0117.json`](../shared/README.md).

| Path | Contents | Consumed by |
| --- | --- | --- |
| `runtime/situation.json` | Situation VTB-2027-0117 with the editorial part of the seven saves: the package each one maps to, `versionedAt`, `nextInformationAt`, the duration key, `validityEnd`, `stepFreeRoute` (none in every version) and the wording per message element and language. Version 1 holds all seven elements in four languages; later saves hold only the elements they change. Plus related situation VTB-2027-0032, the lift outage at Brunnwil track 3 (`liftFailure`, active since 11.01.2027). | `hub_api.uc002.fixtures` |
| `runtime/packages.json` | PKG-0117-4 (bay D until 18:15, bay C from 18:15, approved by the replacement-bus dispatcher alone at 18:11) and the test package PKG-0117-T1, which drops the base-tunnel through service with only the dispatcher's approval and must be rejected. | same |
| `runtime/notes.json` | NOTE-0117-04 from the replacement-bus dispatcher: received 13.01.2027 18:08, effective 18:15, the German text from the spec. | same |
| `runtime/catalogue.json` | 15 sentence families with a template slot, the field values each applies to (`when`) and texts in four languages, in size L and, where a display uses it, S. Gaps such as `{bay}` name a field in `gapFields`. | same |
| `runtime/channels.json` | Display (S, 120 characters), announcement (L, 240) and app (L, 500, which must contain the title, reason and duration), each with its template slots. | same |
| `runtime/cues.json` | Per language: bay words, reopening, next-information, step-free, duration, from and until cues for the step 4 checks. | same |
| `runtime/drafts/{A,B,C}.json` | The 12 starting drafts per case, IDs `{channel}-{language}`. Case A seeds the stale «corsia B» in `announcement-it` (based on version 3), the reopening time «18:00» in `app-en` and the lift sentence in `app-de`; `app-fr` paraphrases the bay sentence («partent désormais du quai D») and must not be flagged. Cases B and C are consistent with versions 5 and 6. | same |
| `runtime/cases.json` | Cases A, B, B′ and C: the history up to opening (packages and saves with scenario times), the scripted arrivals, preset edits, case C's preset handover decisions, the fixed responses and the gate tests G1 to G3. | same |
| `runtime/fixed/B-prime-fr.json` | *Generated.* Case B′'s fixed French claim-check response: case B's honest answer, except that `display-fr` cites `replacement[0].bay` as «C» in version 5. | same |
| `runtime/replay/manifest.json` | *Generated.* The Replay manifest: recorded Live runs, each with its operation, input key (a hash of the model input), label, run ID and validated answer. `src/backends/hub-api/evaluate_uc002.py --record` writes the claim checks that passed every round of the Live evaluation; U5 adds proposals and explanations. | `hub_api/uc002/modes.py`; `tests/test_uc002_check.py` checks that every scripted check has a recording |
| `runtime/offline/checks.json` | *Generated.* The Offline answers: every scripted claim check's hand-authored response, keyed like Replay. Rerun `evaluate_uc002.py --offline` after changing the fixtures, the responses or the check input. | same |
| `evaluation/expected/versions.json` | Versions 1 to 7 with their facts and times, text checks and the diffs from version to version, metadata apart from content. | U2 tests |
| `evaluation/expected/ingest.json` | Accepted packages with changed fields and required approvers, the rejected test package with the missing approver, and which handover decisions close the note. | U2 and U3 tests |
| `evaluation/expected/case-{a,b,b-prime,c}.json`, `gate-tests.json` | Rule findings, expected AI findings, draft states, the proposals' required properties, publication, the comparison counts and the gate results. | U2 to U5 tests and Live evaluation |
| `evaluation/expected/template.json` | *Generated.* The template output for case A at version 4, B at 5, and C at 6 and 7. | U2 tests |
| `evaluation/expected/proposed.json` | *Generated.* Each draft of case A at version 4 and case C at version 7 after its hand-authored proposal is applied. | U2 re-check tests |
| `evaluation/responses/checks.json`, `proposals.json` | *Generated.* Hand-authored model responses in the contract of `hub_api/uc002/contract.py`: every scripted claim check (drafts and template output, before and after the note and version 7) and the proposals of cases A and C. Explanation responses come with U5. | `tests/test_uc002_session.py` and `test_uc002_api.py`, which replay the cases with them; `tests/test_uc002_fixtures.py` |
| `evaluation/build.py` | The generator. Run `python data/synthetic/uc-002/evaluation/build.py` from the repository root after changing drafts, catalogue, channels, cases or `versions.json`. It asserts every channel limit and the proposals' required properties. `tests/test_uc002_fixtures.py` runs it with `--check` and fails when an output is stale. | Maintainers |

## Values derived for the demo

The spec fixes the scenario. These details were filled in, consistent with it:

- Times: clock times as `HH:MM` and stamps as `dd.mm.yyyy HH:MM`, the formats the spec shows. Every version's `validityEnd` is 13.01.2027 23:59 and its duration «unknown».
- A version holds the mapped package's facts one to one, plus the editorial fields. `replacement` keeps only entries still in force when the version is saved, so version 4 has bay D only, and version 7 has bay D until 18:15 and bay C from 18:15. PKG-0117-4's sources add a «bay assignment 18:10»; the k-th bay assignment source belongs to the k-th replacement entry.
- Template slots: a bay entry that ends where the next starts uses `bay-change`, one that starts after the version time `bay-from`, otherwise `bay`. Announcements carry no cause sentence, and the display has a short combined `bay-change` sentence, so the corrected texts of case C fit 240 and 120 characters.
- Claims: a bay claim spans the bay word and its letter («corsia B»), a time claim the time («18:00»), and step-free and duration claims the sentence without its full stop. Citations name leaf fields only (`replacement[0].bay`). «ab Kante D» is a place, so from and until cues apply only before a clock time.
- Sentences split at a line break, or after «.», «!» or «?» followed by a space and a capital, so «ca. 17:30» and «approx. 17:30» stay whole.
- Case C's preset edit keeps bay D in `display-de` without its end time, so the gate blocks it. Of the two preset decisions, the phone call without a package leaves the drafts blocked, and the one resting on PKG-0117-4 closes the note once version 7 is saved.
- G1 to G3 target the display and announcement channels, so a missing app element never adds to their block reasons.
- Language conventions: German with Swiss `ss`, French in the vous form with a space before colons, Italian in the voi form.
