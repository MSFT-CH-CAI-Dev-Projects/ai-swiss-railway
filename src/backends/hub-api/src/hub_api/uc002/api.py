"""HTTP routes of UC-002 under /api/uc-002.

The foundation's middleware already requires the Presenter role and sets
`Cache-Control: no-store`. Case IDs resolve against the fixtures, never as
paths. Request bodies are size-limited and reject unknown fields, and errors
return codes only, so nothing the presenter typed is echoed or logged.

The claim check answers one result per language group, which the browser logs
as `checkResult` events; the reducer re-validates them on every request.
Proposals and explanations arrive with U5; until then their routes answer with
a code instead of the catch-all page's 405.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import Field, ValidationError

from ..model import Model, ModelFailure
from ..shared import Contract, EventPackage, PackageApproval
from .claims import DraftInput, call_check, check_input, check_messages, review_group
from .contract import CheckAnswer
from .events import TEST_FIXTURE, CheckReport, Envelope, Failure, Target
from .fixtures import (
    LANGUAGES,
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
from .modes import PRE_AUTHORED, Recordings, input_key
from .pacing import Pacer
from .session import Rejected, Session, replay

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024
MAX_LIVE_CALLS = 120
REQUEST_DEADLINE = 200.0


class AiRequest(Envelope):
    """An envelope plus what every AI route takes explicitly."""

    language: Language
    perspective: Literal["transport"]
    live_calls: int = Field(default=0, ge=0, le=10_000)


class CheckRequest(AiRequest):
    target: Target


class TraceStep(Contract):
    step: Literal["model", "replay", "offline", "fixture", "validation"]
    group: Language
    code: str
    values: dict[str, int | str | bool] = Field(default_factory=dict)


@dataclass(frozen=True)
class GroupInput:
    """One language group's claim-check input and its key."""

    language: Language
    drafts: list[DraftInput]
    data: dict[str, Any]
    key: str
    fixed: CheckAnswer | None


def group_input(session: Session, target: Target, language: Language) -> GroupInput:
    drafts = session.check_drafts(target, language)
    data = check_input(session.context, language, drafts)
    return GroupInput(
        language=language,
        drafts=drafts,
        data=data,
        key=input_key("check", target, language, data),
        fixed=session.fixed_answer(target, language),
    )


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


def _validation(
    session: Session, target: Target, group: GroupInput, report: CheckReport
) -> TraceStep:
    """Step 6 on the new result, as counts; the reducer repeats it when logged."""
    texts = {d.id: d.text for d in group.drafts}
    checks = {d: session.rule_check(d, text) for d, text in texts.items()}
    reviews, stray = review_group(
        session.context, texts, checks, report.answer, report.failure is not None
    )
    states = [r.state for r in reviews.values()]
    values: dict[str, int | str | bool] = {
        state: states.count(state)
        for state in ("noContradictions", "findings", "handover", "cannotVerify")
    }
    values["rejected"] = len(stray) + sum(len(r.rejected) for r in reviews.values())
    return TraceStep(
        step="validation", group=group.language, code=target, values=values
    )


def router(
    fixtures: Fixtures,
    root: Path | None = None,
    model: Model | None = None,
    recordings: Recordings | None = None,
) -> APIRouter:
    routes = APIRouter(prefix="/api/uc-002")
    version = fixtures.cases.fixture_version
    cases = {c.id: c for c in fixtures.cases.cases}
    if recordings is None:
        assert root is not None, "Replay and Offline need the runtime folder."
        recordings = Recordings(root, version)
    recorded = recordings
    pacer = Pacer(model.capacity * 1000) if model else None

    async def session_for[T: Envelope](
        case_id: str, request: Request, kind: type[T]
    ) -> tuple[T, Session] | JSONResponse:
        """Read, check and replay the envelope, or the error response."""
        if case_id not in cases:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_BODY_BYTES:
                return _error(status.HTTP_413_CONTENT_TOO_LARGE, "requestTooLarge")
        try:
            envelope = kind.model_validate_json(bytes(body))
        except ValidationError:
            return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalidRequest")
        if envelope.case_id != case_id:
            return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalidRequest")
        if envelope.fixture_version != version:
            return _error(status.HTTP_409_CONFLICT, "fixtureVersionMismatch")
        try:
            return envelope, replay(fixtures, envelope)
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
        found = await session_for(case_id, request, Envelope)
        if isinstance(found, JSONResponse):
            return found
        result = found[1].state()
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    async def live_group(
        group: GroupInput, until: float, trace: list[TraceStep]
    ) -> tuple[CheckAnswer | None, Failure | None, int]:
        """The group's answer or failure, and the calls it took with retries."""
        assert model is not None and pacer is not None
        try:
            completion, waited = await call_check(
                model, pacer, check_messages(group.data), until
            )
        except ModelFailure as failure:
            logger.info("UC002_CHECK_FAILED %s", failure.code)
            trace.append(
                TraceStep(step="model", group=group.language, code=failure.code)
            )
            return None, failure.code, 1  # type: ignore[return-value]
        trace.append(
            TraceStep(
                step="model",
                group=group.language,
                code="answered",
                values={
                    "inputTokens": completion.input_tokens,
                    "outputTokens": completion.output_tokens,
                    "durationMs": completion.duration_ms,
                    "waitedMs": round(waited * 1000),
                    "attempts": completion.attempts,
                },
            )
        )
        return completion.output, None, completion.attempts

    @routes.post("/cases/{case_id}/check")
    async def check(case_id: str, request: Request) -> JSONResponse:
        found = await session_for(case_id, request, CheckRequest)
        if isinstance(found, JSONResponse):
            return found
        body, session = found
        groups = [group_input(session, body.target, lang) for lang in LANGUAGES]
        asked = [g for g in groups if g.fixed is None]
        trace: list[TraceStep] = []
        outcome: dict[str, tuple[str, CheckAnswer | None, Failure | None]] = {}
        calls = 0
        match body.mode:
            case "live":
                if model is None:
                    return _error(
                        status.HTTP_503_SERVICE_UNAVAILABLE, "liveUnavailable"
                    )
                if body.live_calls + len(asked) > MAX_LIVE_CALLS:
                    return _error(status.HTTP_429_TOO_MANY_REQUESTS, "sessionLimit")
                run = f"live-{uuid4().hex[:12]}"
                until = time.monotonic() + REQUEST_DEADLINE
                answers = await asyncio.gather(
                    *(live_group(g, until, trace) for g in asked)
                )
                for g, (answer, failure, attempts) in zip(asked, answers, strict=True):
                    outcome[g.language] = (run, answer, failure)
                    calls += attempts
            case "replay":
                runs = {g.language: recorded.recorded_check(g.key) for g in asked}
                missing = [lang for lang, r in runs.items() if r is None]
                if missing:
                    return _error(
                        status.HTTP_404_NOT_FOUND, "notRecorded", groups=missing
                    )
                for lang, r in runs.items():
                    assert r is not None
                    outcome[lang] = (r.run, r.answer, None)
                    trace.append(TraceStep(step="replay", group=lang, code="recorded"))
            case "offline":
                authored = {g.language: recorded.authored_check(g.key) for g in asked}
                missing = [lang for lang, a in authored.items() if a is None]
                if missing:
                    return _error(
                        status.HTTP_404_NOT_FOUND, "notRecorded", groups=missing
                    )
                for lang, a in authored.items():
                    assert a is not None
                    outcome[lang] = (PRE_AUTHORED, a.answer, None)
                    trace.append(
                        TraceStep(step="offline", group=lang, code=PRE_AUTHORED)
                    )
        for g in groups:
            if g.fixed is not None:
                outcome[g.language] = (TEST_FIXTURE, g.fixed, None)
                trace.append(
                    TraceStep(step="fixture", group=g.language, code=TEST_FIXTURE)
                )
        reports = []
        for g in groups:
            run, answer, failure = outcome[g.language]
            report = CheckReport(
                target=body.target,
                language=g.language,
                snapshot=session.snapshot(body.target, g.language),
                mode=body.mode,
                run=run,
                epoch=body.epoch,
                answer=answer,
                failure=failure,
            )
            reports.append(report)
            trace.append(_validation(session, body.target, g, report))
        order = {lang: i for i, lang in enumerate(LANGUAGES)}
        trace.sort(key=lambda t: order[t.group])
        return JSONResponse(
            {
                "results": [r.model_dump(mode="json", by_alias=True) for r in reports],
                "trace": [t.model_dump(mode="json", by_alias=True) for t in trace],
                "calls": calls,
            }
        )

    def unavailable(case_id: str, code: str) -> JSONResponse:
        if case_id not in cases:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        return _error(status.HTTP_501_NOT_IMPLEMENTED, code)

    @routes.post("/cases/{case_id}/propose")
    def propose(case_id: str) -> JSONResponse:
        return unavailable(case_id, "proposeUnavailable")

    @routes.post("/cases/{case_id}/explain")
    def explain(case_id: str) -> JSONResponse:
        return unavailable(case_id, "explainUnavailable")

    return routes
