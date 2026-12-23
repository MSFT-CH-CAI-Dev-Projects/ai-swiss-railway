# UC-001 fixtures: line-blockage response

Synthetic data for [UC-001](../../../use-cases/uc-001-line-blockage-response.md), as listed in its [implementation plan](../../../docs/implementation/uc-001-line-blockage-response.md#synthetic-fixtures). Every company, place, person, train, path, duty, crew and ID is fictional. No record comes from a real railway, roster, incident or detector.

- **Perspectives:** `infrastructure` (alert, crews, closure, confirmations, packages) and `transport` (timetable, duties, buses, cards, plan approval). Most files serve both.
- **How it was made:** An AI coding agent wrote every file by hand in December 2026 from the values in the UC-001 spec, then derived the values the spec leaves open (listed below). No script generated them, and the agent recalculated every R1 to R4 value in `evaluation/expected/` from the duty times before committing.
- **Expert review:** No railway expert has reviewed this data. The timetable, duty rules, crew skills and R1 to R7 checks are demo material inspired by public Swiss rules, not a compliance determination (HUB-019). If an expert reviews it later, record the role and date here, never the name.

## Layout

The build image receives only `runtime/` (JSON and, from U2, JPEG files). `evaluation/` stays out of the image and is used by tests and Live evaluation runs only.

| Path | Contents | Consumed by |
| --- | --- | --- |
| `runtime/network.json` | Stations, lines, segments with line kilometres, access points, detectors, companies, duty rules per railway undertaking, the relief preference (reserve, mixed, train duty), running times, the Felsbach turnaround, extra-train numbers, the one fixed travel-time table for crews, drivers and buses, the solver weights and the minimum connection time. | `hub_api.uc001.fixtures` |
| `runtime/timetable.json` | RE 3412, RE 3415, NSC 47612 and NSC 47650 with units and duties, the base-tunnel passenger service Valdora → Brunnwil at :34 and :49, and the free paths BT-P-1432, BT-G-1638 and BT-G-1752. | same |
| `runtime/duties.json` | The nine drivers of the spec with timed parts, places, last sign-off, next sign-on and qualifications. Daniel Frei is off duty and has no duty. | same |
| `runtime/crews.json`, `buses.json`, `skills.json` | Five on-call crews with bases, skills and unavailability windows for cases A and C. Busbetrieb Felsbach AG's depot, two buses, boarding, turn and headway, and bays A to D at Brunnwil. The skill table of processing step 4, split into a vision table and a record-fallback table. | same |
| `runtime/roles.json` | The five demo roles with their fictional people, companies and perspectives, and which role approves which event-package field. | same |
| `runtime/packages.json` | The English wording of the event-package contract: line names and the suspected and confirmed cause phrases per observation type and object. | `hub_api.uc001.packages` |
| `runtime/cases/{A,C,D}/` | Alert record and device fixture per case. The device releases only the approved still (added in U2) and never a raw video. Case A adds `presets.json` (closure CL-0113-01, field report FR-0113-01 with structured confirmations, the scripted rejection reason, the 14:48 bay assignment and the package prefix PKG-0117) and `script.json` (conflict window, recovery limit and every scripted step with its scenario time, beat, role and target). | same |
| `runtime/replay/manifest.json` | Recorded Live outputs by case, branch and step, with their run IDs. Empty until the Live evaluation records a passing run; a step without a recording shows «not recorded in Replay». | `hub_api.uc001.modes` |
| `runtime/offline/vision.json` | The pre-authored typed vision output for cases A, C and D, written by hand from the expected results below. Regions stay empty until U2's stills exist. | same |
| `evaluation/expected/case-{a,b,c,d}.json` | The spec's expected results: vision verdicts, observation and unknown IDs, crew lists, conflicts, cards, bundles, R1 to R7 values, relief candidates, the bus rotations, held and released paths, and the final state of case A. | U3 to U5 tests and Live evaluation |
| `evaluation/expected/check-tests.json` | Twelve synthetic duties at the limits of R1 to R4: exactly 12 h rest, 10 h working time, breaks at 40 % and 60 %, one minute either side, missing break data, no break, a short break, and a duty ending after midnight. | U3 tests |
| `evaluation/expected/approval-tests.json` | The scripted path with checkpoints, replacing C5b after plan approval, the bay-only PKG-0117-3, and events that must be rejected. | U4 tests |
| `evaluation/expected/boundary/` | A device fixture with a placeholder raw-video file. Its sentinel text must never appear in a vision request, trace or log. The file holds plain text, not a real video. | Boundary test (U5) |

The golden event packages shared with UC-002 are in [`../shared/events-0117.json`](../shared/README.md).

## Values derived for the demo

The spec fixes the scenario. These details were filled in, consistent with it:

- Line kilometres of the segments other than Brunnwil – Felsbach, and the access points Z-04 (km 4.2, case C) and Z-08 (km 8.1, case D) with crew travel times to them.
- Times: ISO local date-times (`2027-01-13T14:05`) in the planning fixtures. The alert records and golden packages keep the formats the spec shows (`13.01.2027 13:57:12`, `13.01.2027 14:10`).
- NSC 47650 arrives in Valdora at 20:22 (42-minute freight run in the base tunnel). VTB drivers sign on 8 minutes before a takeover, like NSC drivers; the spec only needs this for NSC.
- Yannick Rey's duty is R-05. Fabio Locatelli drives no train other than NSC 47612, and Thomas Kälin drives none in the fixture.
- Crew unavailability windows: FO-FB-2 rests 13.01. 05:00–15:00, FL-BR-2 is at Seewil 08:00–17:00, and both Felsbach forest crews rest 17.01. 23:30 – 18.01. 09:30 (case C).
- Buses board for 2 minutes before their first departure and run until midnight.
- The skill table maps `damageVisible` to track and signalling, so that crew skill has an observation that needs it. Unknowns other than «clearance not visible» need no crew skill, as in the spec.
- Case C's detector and case D's alert time (20.01.2027 10:23) and record values. In case D the record already shows the branch beside the track, so the vision check has nothing to add.
- Event packages are in English, the contract language of the golden packages; UC-002 translates them for passengers. The through-service text names the other line between the segment's end stations that has regular services ("Brunnwil – Valdora via the Hochmatt base tunnel"), and the closed track section reads "{line}, open line between {station} and {station}".
- Option IDs follow `OPT-<train>-P<n>` for paths and `OPT-<train>-R<n>` for reliefs, matching the spec's OPT-3415-R2.
- Solver weights: 1 per delay minute, 30 per lost stop, 20 per extra train, 300 per cancellation. A driver returning as a passenger needs at least 5 minutes to connect. The spec only names cost factors; the planning rules built on these values are listed in the [implementation plan](../../../docs/implementation/uc-001-line-blockage-response.md#solver-and-checks-steps-7-8-and-10).

## How the expected results are compared

- **Live vision runs** compare the verdict, the observation types and objects, the unknown items, their IDs and the cited record fields. Confidence and regions are shown, not compared. `hasRegion: null` or `cannotSee: null` means "not compared".
- **Bus rotations** list each bus's first trips. Later trips repeat every 60 minutes per bus until `serviceUntil`.
- **Planning tests** compare cards as a subset: every expected value must match, `null` also matches a missing value, `failed` lists match per check whatever their order, and `firstTrips` must be the start of the computed trips.
- **Approval tests:** each matcher names a script step by time, kind, role and target, and matches exactly one step. The test harness supplies the current proposal revision; `staleRevision: true` sends the previous one. Rejection codes are indicative, and U4 keeps them in one place. A cross-bundle plan-check failure needs an inconsistent plan that the solver never produces, so U4 builds it in a unit test.
