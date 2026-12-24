"""HTTP routes of UC-002 under /api/uc-002.

The foundation's middleware already requires the Presenter role and sets
`Cache-Control: no-store`. Case IDs resolve against the fixtures, never as
paths. Request bodies are size-limited and reject unknown fields, and errors
return codes only, so nothing the presenter typed is echoed or logged. The
claim check, proposals and explanations arrive with U4 and U5; until then
their routes answer with a code instead of the catch-all page's 405.
"""

import logging

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from ..shared import Contract, EventPackage, PackageApproval
from .events import Envelope
from .fixtures import (
    Case,
    Catalogue,
    Channels,
    Draft,
    Fixtures,
    GateTest,
    Language,
    Note,
    PresetDecision,
    PresetEdit,
    Related,
    Save,
    Step,
)
from .session import Rejected, Session, replay

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024


class CaseSummary(Contract):
    id: str
    title_key: str
    scenario_date: str
    opens_at: str
    fixture_version: str


class CaseSheet(Contract):
    """Everything the screen shows of a case before any event; no expected
    results."""

    id: str
    title_key: str
    scenario_date: str
    situation_number: str
    operator: str
    opens_at: str
    fixture_version: str
    history: list[Step]
    script: list[Step]
    packages: list[EventPackage]
    package_approval: list[PackageApproval]
    saves: list[Save]
    related: list[Related]
    notes: list[Note]
    drafts: list[Draft]
    catalogue: Catalogue
    channels: Channels
    preset_edits: list[PresetEdit]
    preset_decisions: list[PresetDecision]
    gate_tests: list[GateTest]
    test_fixtures: list[Language]


def case_sheet(fx: Fixtures, case: Case) -> CaseSheet:
    steps = case.history + case.script
    named = {s.package for s in steps if s.package} | {
        d.package for d in case.preset_decisions if d.package
    }
    versions = {s.version for s in steps if s.version}
    notes = {s.note for s in steps if s.note}
    return CaseSheet(
        id=case.id,
        title_key=case.title_key,
        scenario_date=fx.cases.scenario_date,
        situation_number=fx.situation.situation_number,
        operator=fx.situation.operator,
        opens_at=case.opens_at,
        fixture_version=fx.cases.fixture_version,
        history=case.history,
        script=case.script,
        packages=[
            p
            for p in fx.golden.packages + fx.packages.packages
            if p.package_id in named
        ],
        package_approval=fx.golden.package_approval,
        saves=[s for s in fx.situation.saves if s.version in versions],
        related=fx.situation.related,
        notes=[n for n in fx.notes.notes if n.id in notes],
        drafts=fx.drafts[case.drafts].drafts,
        catalogue=fx.catalogue,
        channels=fx.channels,
        preset_edits=case.preset_edits,
        preset_decisions=case.preset_decisions,
        gate_tests=[t for t in fx.cases.gate_tests if t.case == case.id],
        test_fixtures=case.fixed_responses,
    )


def _error(code: int, reason: str, **extra: object) -> JSONResponse:
    return JSONResponse({"code": reason, **extra}, status_code=code)


def router(fixtures: Fixtures) -> APIRouter:
    routes = APIRouter(prefix="/api/uc-002")
    version = fixtures.cases.fixture_version
    cases = {c.id: c for c in fixtures.cases.cases}

    async def session_for(case_id: str, request: Request) -> Session | JSONResponse:
        """Read, check and replay the envelope, or the error response."""
        if case_id not in cases:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_BODY_BYTES:
                return _error(status.HTTP_413_CONTENT_TOO_LARGE, "requestTooLarge")
        try:
            envelope = Envelope.model_validate_json(bytes(body))
        except ValidationError:
            return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalidRequest")
        if envelope.case_id != case_id:
            return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalidRequest")
        if envelope.fixture_version != version:
            return _error(status.HTTP_409_CONFLICT, "fixtureVersionMismatch")
        try:
            return replay(fixtures, envelope)
        except Rejected as rejected:
            logger.info("UC002_EVENT_REJECTED %s", rejected.code)
            return _error(
                status.HTTP_409_CONFLICT,
                "eventRejected",
                rejected={
                    "seq": rejected.seq,
                    "kind": rejected.kind,
                    "code": rejected.code,
                },
            )

    @routes.get("/cases")
    def summaries() -> JSONResponse:
        return JSONResponse(
            [
                CaseSummary(
                    id=case.id,
                    title_key=case.title_key,
                    scenario_date=fixtures.cases.scenario_date,
                    opens_at=case.opens_at,
                    fixture_version=version,
                ).model_dump(mode="json", by_alias=True)
                for case in cases.values()
            ]
        )

    @routes.get("/cases/{case_id}")
    def sheet(case_id: str) -> JSONResponse:
        case = cases.get(case_id)
        if case is None:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        result = case_sheet(fixtures, case)
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    @routes.post("/cases/{case_id}/state")
    async def state(case_id: str, request: Request) -> JSONResponse:
        found = await session_for(case_id, request)
        if isinstance(found, JSONResponse):
            return found
        result = found.state()
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    def unavailable(case_id: str, code: str) -> JSONResponse:
        if case_id not in cases:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        return _error(status.HTTP_501_NOT_IMPLEMENTED, code)

    @routes.post("/cases/{case_id}/check")
    def check(case_id: str) -> JSONResponse:
        return unavailable(case_id, "checkUnavailable")

    @routes.post("/cases/{case_id}/propose")
    def propose(case_id: str) -> JSONResponse:
        return unavailable(case_id, "proposeUnavailable")

    @routes.post("/cases/{case_id}/explain")
    def explain(case_id: str) -> JSONResponse:
        return unavailable(case_id, "explainUnavailable")

    return routes
