"""HTTP routes of UC-001 under /api/uc-001.

The foundation's middleware already requires the Presenter role and sets
`Cache-Control: no-store`. Case IDs resolve against the fixtures, never as
paths. Request bodies are size-limited and reject unknown fields, and errors
return codes only, so nothing the presenter typed is echoed or logged.
"""

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import Field, ValidationError

from ..model import Model
from . import agent, explain
from .agent import AgentPlan, PlanFailure, PlanStep, ReasonConstraint
from .checks import Result
from .events import Envelope, Event, PlanReport
from .explain import ExplainFailure, ExplainStep, Explanations
from .fixtures import Case, Fixtures, Language, Minute, Perspective
from .incident import Incident, Rejected, replay
from .modes import PRE_AUTHORED, Recordings
from .planning import Card, Planner
from .sheet import case_sheet
from .vision import BoundaryError, TraceStep, device_request, live, report

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024
MAX_LIVE_CALLS = 60
SOLVER = "solver"


class AiRequest(Envelope):
    """An envelope plus what every AI route takes explicitly."""

    language: Language
    perspective: Perspective
    live_calls: int = Field(default=0, ge=0, le=10_000)


class PlanRequest(AiRequest):
    """An initial plan, or an alternative that answers a reject or askAlternative."""

    request: Literal["initial", "alternative"]
    answers: int | None = Field(default=None, ge=1)


class CaseSummary(Result):
    id: str
    detector: str
    raised_at: Minute
    snapshot_bytes: int | None
    fixture_version: str


def _error(code: int, reason: str, **extra: object) -> JSONResponse:
    return JSONResponse({"code": reason, **extra}, status_code=code)


def scenario_time(case: Case, clock: datetime | None, request: str) -> datetime:
    """The plan's time, as the frontend's `scenarioTime` sets it on the event."""
    floor = clock or case.alert.raised.replace(second=0)
    steps = case.script.steps if case.script else []
    found = next(
        (
            s.at
            for s in steps
            if s.kind == "planResult"
            and s.role is None
            and s.target == request
            and s.at >= floor
        ),
        None,
    )
    return found or floor


def _rejected(code: str, seq: int, kind: str) -> JSONResponse:
    return _error(
        status.HTTP_409_CONFLICT,
        "eventRejected",
        rejected={"seq": seq, "kind": kind, "code": code},
    )


def _size(root: Path, case: Case) -> tuple[int, int] | None:
    """The still's size for region checks; recorded regions need the still."""
    try:
        device = device_request(root, case)
    except BoundaryError:
        return None
    return device.width, device.height


def router(
    fixtures: Fixtures,
    root: Path,
    model: Model | None = None,
    recordings: Recordings | None = None,
) -> APIRouter:
    routes = APIRouter(prefix="/api/uc-001")
    version = fixtures.network.fixture_version
    recorded = recordings or Recordings(root, version)

    async def incident_for[T: Envelope](
        case_id: str, request: Request, kind: type[T]
    ) -> tuple[T, Incident] | JSONResponse:
        """Read, check and replay the envelope, or the error response."""
        if case_id not in fixtures.cases:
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
            logger.info("UC001_EVENT_REJECTED %s", rejected.code)
            return _error(
                status.HTTP_409_CONFLICT,
                "eventRejected",
                rejected={
                    "seq": rejected.seq,
                    "kind": rejected.kind,
                    "code": rejected.code,
                },
            )

    def still(case_id: str) -> Path | None:
        case = fixtures.cases.get(case_id)
        if case is None:
            return None
        path = root / "cases" / case.id / case.device.approved_still
        return path if path.is_file() else None

    @routes.get("/cases")
    def cases() -> JSONResponse:
        summaries = [
            CaseSummary(
                id=case.id,
                detector=case.alert.detector,
                raised_at=case.alert.raised.replace(second=0),
                snapshot_bytes=path.stat().st_size
                if (path := still(case.id))
                else None,
                fixture_version=version,
            ).model_dump(mode="json", by_alias=True)
            for case in fixtures.cases.values()
        ]
        return JSONResponse(summaries)

    @routes.get("/cases/{case_id}")
    def sheet(case_id: str) -> JSONResponse:
        case = fixtures.cases.get(case_id)
        if case is None:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        result = case_sheet(fixtures, case, still(case_id) is not None)
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    @routes.get("/cases/{case_id}/snapshot")
    def snapshot(case_id: str) -> FileResponse:
        path = still(case_id)
        if path is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(path, media_type="image/jpeg")

    @routes.post("/cases/{case_id}/state")
    async def state(case_id: str, request: Request) -> JSONResponse:
        found = await incident_for(case_id, request, Envelope)
        if isinstance(found, JSONResponse):
            return found
        _, incident = found
        result = incident.state(version)
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    def live_refusal(body: AiRequest) -> JSONResponse | None:
        if model is None:
            return _error(status.HTTP_503_SERVICE_UNAVAILABLE, "liveUnavailable")
        if body.live_calls >= MAX_LIVE_CALLS:
            return _error(status.HTTP_429_TOO_MANY_REQUESTS, "sessionLimit")
        return None

    def plan_failed(
        code: str, trace: list[PlanStep], preview: list[Card] | None = None
    ) -> JSONResponse:
        """A failed Live run: the frontend offers a retry, never another mode.

        A failed initial run also returns the rule-only cards as a preview, which
        the screen labels as such and never offers for review.
        """
        extra = {}
        if preview is not None:
            extra["preview"] = [
                c.model_dump(mode="json", by_alias=True) for c in preview
            ]
        return _error(
            status.HTTP_502_BAD_GATEWAY,
            "planFailed",
            failure=code,
            trace=[t.model_dump(mode="json", by_alias=True) for t in trace],
            **extra,
        )

    async def initial(
        body: PlanRequest,
        incident: Incident,
        case: Case,
        now: datetime,
        trace: list[PlanStep],
    ) -> PlanReport | JSONResponse:
        assert incident.closure and case.script
        planner = Planner(fixtures, incident.closure, case.script.conflict_window)
        output: AgentPlan | None
        match body.mode:
            case "live":
                if refusal := live_refusal(body):
                    return refusal
                assert model is not None
                run = f"live-{uuid4().hex[:12]}"
                try:
                    output = await agent.plan(
                        model, planner, now, body.language, body.perspective, trace
                    )
                except PlanFailure as failure:
                    preview = planner.rule_only_plan(now).cards
                    return plan_failed(failure.code, trace, preview)
            case "replay":
                entry = recorded.recorded_plan(case.id)
                if entry is None:
                    return _error(status.HTTP_404_NOT_FOUND, "notRecorded")
                trace.append(PlanStep(step="replay", code="recorded"))
                output, run = entry.output, entry.run
            case "offline":
                output = recorded.offline_plan(case.id)
                if output is None:
                    return _error(status.HTTP_404_NOT_FOUND, "notRecorded")
                trace.append(PlanStep(step="offline", code=PRE_AUTHORED))
                run = PRE_AUTHORED
        return agent.initial_report(output, planner, now, body.mode, run, trace)

    async def alternative(
        body: PlanRequest, incident: Incident, case: Case, trace: list[PlanStep]
    ) -> PlanReport | JSONResponse:
        pending = incident.pending
        assert pending and incident.planner
        asked = next(e for e in body.events if e.seq == pending.seq)
        text = asked.reason if pending.kind == "reject" else None

        def solver(code: str, run: str = SOLVER) -> PlanReport:
            trace.append(PlanStep(step="validation", code=code))
            return PlanReport(
                request="alternative", answers=pending.seq, mode=body.mode, run=run
            )

        if text is None:
            return solver("noReason")
        card = incident.cards[pending.target]
        train = incident.planner.trains.get(card.conflict or "")
        drivers = [
            d for d in fixtures.duties.drivers if train and d.company == train.company
        ]
        paths = [
            p for p in fixtures.timetable.free_paths if train and p.kind == train.kind
        ]
        driver_ids, path_ids = [d.id for d in drivers], [p.id for p in paths]
        presets = case.presets.rejection_reasons if case.presets else []
        preset = next(
            (r for r in presets if r.id == text and r.target == pending.target), None
        )
        output: ReasonConstraint | None
        match body.mode:
            case "live":
                if refusal := live_refusal(body):
                    return refusal
                assert model is not None
                run = f"live-{uuid4().hex[:12]}"
                messages = agent.reason_messages(
                    card,
                    preset.text if preset else text,
                    preset.language if preset else body.language,
                    drivers,
                    paths,
                    body.language,
                    body.perspective,
                )
                try:
                    output = await agent.interpret(
                        model, messages, driver_ids, path_ids, trace
                    )
                except PlanFailure as failure:
                    return plan_failed(failure.code, trace)
            case "replay":
                entry = (
                    recorded.recorded_constraint(case.id, preset.id) if preset else None
                )
                if entry is None:
                    return _error(status.HTTP_404_NOT_FOUND, "notRecorded")
                trace.append(PlanStep(step="replay", code="recorded"))
                output, run = entry.output, entry.run
            case "offline":
                output = recorded.offline_constraint(preset.id) if preset else None
                if output is None:
                    return solver("reasonNotInterpreted")
                trace.append(PlanStep(step="offline", code=PRE_AUTHORED))
                run = PRE_AUTHORED
        found = agent.constraint(output, set(driver_ids), set(path_ids), trace)
        return PlanReport(
            request="alternative",
            answers=pending.seq,
            constraint=found,
            mode=body.mode,
            run=run,
        )

    @routes.post("/cases/{case_id}/plan")
    async def plan(case_id: str, request: Request) -> JSONResponse:
        """The planning agent's choices, or a constraint for an alternative.

        The response is the plan report the frontend appends as a `planResult`
        event; code builds the cards from it when the log is replayed.
        """
        found = await incident_for(case_id, request, PlanRequest)
        if isinstance(found, JSONResponse):
            return found
        body, incident = found
        case = fixtures.cases[case_id]
        now = scenario_time(case, incident.clock, body.request)
        seq = incident.applied + 1

        def gate(report: PlanReport) -> str | None:
            event = Event(
                seq=seq,
                kind="planResult",
                at=now,
                target=report.request,
                revision=incident.revision,
                plan=report,
            )
            return incident.gate(event, body.mode)

        try:
            draft = PlanReport(
                request=body.request, answers=body.answers, mode=body.mode, run="draft"
            )
        except ValidationError:
            return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalidRequest")
        if code := gate(draft):
            return _rejected(code, seq, "planResult")
        trace: list[PlanStep] = []
        started = time.monotonic()
        if body.request == "initial":
            result = await initial(body, incident, case, now, trace)
        else:
            result = await alternative(body, incident, case, trace)
        duration = round((time.monotonic() - started) * 1000)
        if isinstance(result, JSONResponse):
            logger.info(
                "UC001_PLAN %s %s %d %dms",
                body.mode,
                body.request,
                result.status_code,
                duration,
            )
            return result
        if code := gate(result):
            return _rejected(code, seq, "planResult")
        logger.info("UC001_PLAN %s %s 200 %dms", body.mode, body.request, duration)
        return JSONResponse(
            {
                "plan": result.model_dump(mode="json", by_alias=True),
                "trace": [t.model_dump(mode="json", by_alias=True) for t in trace],
            }
        )

    @routes.post("/cases/{case_id}/explain")
    async def explanations(case_id: str, request: Request) -> JSONResponse:
        """Texts for the current cards; they explain and never change a choice.

        A card without a valid text falls back to its template on screen.
        """
        found = await incident_for(case_id, request, AiRequest)
        if isinstance(found, JSONResponse):
            return found
        body, incident = found
        language, perspective = body.language, body.perspective
        cards = explain.in_scope(incident, perspective)
        trace: list[ExplainStep] = []
        texts: dict[str, tuple[str, str]] = {}
        run: str | None = None
        failure = None
        started = time.monotonic()
        if cards:
            match body.mode:
                case "live":
                    if refusal := live_refusal(body):
                        return refusal
                    assert model is not None
                    run = f"live-{uuid4().hex[:12]}"
                    messages = explain.messages(incident, cards, language, perspective)
                    try:
                        written = await explain.live(
                            model, messages, [c.id for c in cards], trace
                        )
                        texts = {c: (run, t) for c, t in written.items()}
                    except ExplainFailure as error:
                        failure = error.code
                case "replay":
                    for card in cards:
                        key = explain.content_key(card)
                        entry = recorded.recorded_explanation(
                            case_id, key, language, perspective
                        )
                        if entry is None:
                            trace.append(
                                ExplainStep(
                                    step="replay",
                                    code="notRecorded",
                                    values={"card": card.id},
                                )
                            )
                        else:
                            texts[card.id] = (entry.run, entry.text)
                    if not texts:
                        return _error(status.HTTP_404_NOT_FOUND, "notRecorded")
                    trace.append(ExplainStep(step="replay", code="recorded"))
                case "offline":
                    run = PRE_AUTHORED
                    for card in cards:
                        key = explain.content_key(card)
                        text = recorded.offline_explanation(
                            case_id, key, language, perspective
                        )
                        if text is None:
                            trace.append(
                                ExplainStep(
                                    step="offline",
                                    code="notAuthored",
                                    values={"card": card.id},
                                )
                            )
                        else:
                            texts[card.id] = (PRE_AUTHORED, text)
                    trace.append(ExplainStep(step="offline", code=PRE_AUTHORED))
        kept = explain.validated(texts, cards, incident, trace) if texts else []
        result = Explanations(
            revision=incident.revision,
            language=language,
            perspective=perspective,
            mode=body.mode,
            run=run,
            cards=kept,
            failure=failure,
        )
        duration = round((time.monotonic() - started) * 1000)
        logger.info(
            "UC001_EXPLAIN %s %s %s %d/%d %dms",
            body.mode,
            perspective,
            failure or "ok",
            len(kept),
            len(cards),
            duration,
        )
        return JSONResponse(
            {
                "explanations": result.model_dump(mode="json", by_alias=True),
                "trace": [t.model_dump(mode="json", by_alias=True) for t in trace],
            }
        )

    @routes.post("/cases/{case_id}/vision")
    async def vision(case_id: str, request: Request) -> JSONResponse:
        found = await incident_for(case_id, request, AiRequest)
        if isinstance(found, JSONResponse):
            return found
        body, incident = found
        if incident.vision_locked:
            return _error(status.HTTP_409_CONFLICT, "visionLocked")
        case = fixtures.cases[case_id]
        record = case.alert.model_dump(mode="json", by_alias=True)
        language, perspective = body.language, body.perspective
        trace: list[TraceStep] = []
        started = time.monotonic()
        match body.mode:
            case "live":
                if model is None:
                    return _error(
                        status.HTTP_503_SERVICE_UNAVAILABLE, "liveUnavailable"
                    )
                if body.live_calls >= MAX_LIVE_CALLS:
                    return _error(status.HTTP_429_TOO_MANY_REQUESTS, "sessionLimit")
                try:
                    device = device_request(root, case)
                except BoundaryError as error:
                    return _error(status.HTTP_503_SERVICE_UNAVAILABLE, error.code)
                run = f"live-{uuid4().hex[:12]}"
                result = await live(model, device, run, language, perspective, trace)
            case "replay":
                entry = recorded.recorded_vision(case_id)
                if entry is None:
                    return _error(status.HTTP_404_NOT_FOUND, "notRecorded")
                trace.append(TraceStep(step="replay", code="recorded"))
                result = report(
                    entry.output,
                    record,
                    _size(root, case),
                    "replay",
                    entry.run,
                    language,
                    perspective,
                    trace,
                )
            case "offline":
                trace.append(TraceStep(step="offline", code=PRE_AUTHORED))
                result = report(
                    recorded.offline_vision(case_id),
                    record,
                    _size(root, case),
                    "offline",
                    PRE_AUTHORED,
                    language,
                    perspective,
                    trace,
                )
        outcome = result.failure or result.verdict
        duration = round((time.monotonic() - started) * 1000)
        logger.info("UC001_VISION %s %s %dms", body.mode, outcome, duration)
        return JSONResponse(
            {
                "vision": result.model_dump(mode="json", by_alias=True),
                "trace": [t.model_dump(mode="json", by_alias=True) for t in trace],
            }
        )

    return routes
