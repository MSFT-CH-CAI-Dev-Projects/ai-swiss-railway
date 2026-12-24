# Shared fixtures

Synthetic data that more than one demo uses. Every company, place, person and ID is fictional.

## `events-0117.json`: golden event packages and approvers

The three approved event packages of the fictional closure CL-0113-01 on 13.01.2027, in the event package contract frozen between [UC-001](../../../use-cases/uc-001-line-blockage-response.md) and [UC-002](../../../use-cases/uc-002-disruption-passenger-information.md), and `packageApproval`: which role approves which protected package field, with the label packages name in `approvedBy`.

| Package | Approved | Changes |
| --- | --- | --- |
| PKG-0117-1 | 14:10 by the train controller | Suspected cause, closure, service segment with the base-tunnel through service, no forecast, no buses. |
| PKG-0117-2 | 14:50 by the train controller and the replacement-bus dispatcher | Cause confirmed by field report FR-0113-01, buses from bay B from 15:00. |
| PKG-0117-3 | 16:35 by the replacement-bus dispatcher alone | Bay B until 16:40, bay D from 16:40. Only bus facts change. |

| Approving role | Label | Fields |
| --- | --- | --- |
| `trainController` | train controller, VTB Infrastruktur | cause, causeStatus, causeBasis, closedTrackSection, serviceSegment, reopeningForecast |
| `replacementBusDispatcher` | replacement-bus dispatcher, VTB Personenverkehr | replacement |

- **Perspectives:** `infrastructure` and `transport`, shared.
- **How it was made:** An AI coding agent copied the payloads verbatim from the two specs in December 2026, and moved the approver table here from UC-001's `roles.json` when UC-002 was built, unchanged. A backend test (`src/backends/hub-api/tests/test_uc001_fixtures.py`) fails if the file and the specs' JSON blocks differ, or if a package's `approvedBy` doesn't match the roles its changed fields need. `hub_api/shared.py` rejects a field with no approver or two, and an unknown label. Change the contract in both specs and this file together.
- **Consumed by:** `hub_api.shared`, which both demos use. UC-001 reads the approver table at startup and its tests check that the packages the demo builds equal these payloads. UC-002's fixture loader (`hub_api.uc002.fixtures`) reads the packages and the table, which its ingest rules check approvals against. The file is the only shared file in the build image, copied to `/app/fixtures/shared/`; the app logs `SHARED_FIXTURES_UNAVAILABLE` if it is missing.
- **Expert review:** No railway expert has reviewed this data (HUB-019). If one does, record the role and date here, never the name.
