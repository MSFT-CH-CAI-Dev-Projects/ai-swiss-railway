# Shared fixtures

Synthetic data that more than one demo uses. Every company, place, person and ID is fictional.

## `events-0117.json`: golden event packages

The three approved event packages of the fictional closure CL-0113-01 on 13.01.2027, in the event package contract frozen between [UC-001](../../../use-cases/uc-001-line-blockage-response.md) and [UC-002](../../../use-cases/uc-002-disruption-passenger-information.md).

| Package | Approved | Changes |
| --- | --- | --- |
| PKG-0117-1 | 14:10 by the train controller | Suspected cause, closure, service segment with the base-tunnel through service, no forecast, no buses. |
| PKG-0117-2 | 14:50 by the train controller and the replacement-bus dispatcher | Cause confirmed by field report FR-0113-01, buses from bay B from 15:00. |
| PKG-0117-3 | 16:35 by the replacement-bus dispatcher alone | Bay B until 16:40, bay D from 16:40. Only bus facts change. |

- **Perspectives:** `infrastructure` and `transport`, shared.
- **How it was made:** An AI coding agent copied the payloads verbatim from the two specs in December 2026. A backend test (`src/backends/hub-api/tests/test_uc001_fixtures.py`) fails if the file and the specs' JSON blocks differ, or if a package's `approvedBy` doesn't match the roles its changed fields need (`uc-001/runtime/roles.json`). Change the contract in both specs and this file together.
- **Consumed by:** UC-001 tests, which check that the packages the demo builds equal these payloads. UC-002 will ingest them once it is built. The file isn't part of the build image.
- **Expert review:** No railway expert has reviewed this data (HUB-019). If one does, record the role and date here, never the name.
