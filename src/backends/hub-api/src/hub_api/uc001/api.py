"""HTTP routes of UC-001 under /api/uc-001.

The foundation's middleware already requires the Presenter role and sets
`Cache-Control: no-store`. Case IDs resolve against the fixtures, never as
paths. Request bodies are size-limited and reject unknown fields, and errors
return codes only, so nothing the presenter typed is echoed or logged.
"""

import logging
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import Field, ValidationError

from ..model import Model
from .checks import Result
from .events import Envelope
from .fixtures import Case, Fixtures, Language, Minute, Perspective
from .incident import Incident, Rejected, replay
from .modes import PRE_AUTHORED, Recordings
from .sheet import case_sheet
from .vision import BoundaryError, TraceStep, device_request, live, report

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024
MAX_LIVE_CALLS = 60


class AiRequest(Envelope):
    """An envelope plus what every AI route takes explicitly."""

    language: Language
    perspective: Perspective
    live_calls: int = Field(default=0, ge=0, le=10_000)


class CaseSummary(Result):
    id: str
    detector: str
    raised_at: Minute
    snapshot_bytes: int | None
    fixture_version: str


def _error(code: int, reason: str, **extra: object) -> JSONResponse:
    return JSONResponse({"code": reason, **extra}, status_code=code)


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

    @routes.post("/cases/{case_id}/plan")
    def plan(case_id: str) -> JSONResponse:
        """Until the planning agent ships (U6), say so instead of a generic failure."""
        if case_id not in fixtures.cases:
            return _error(status.HTTP_404_NOT_FOUND, "unknownCase")
        return _error(status.HTTP_501_NOT_IMPLEMENTED, "planUnavailable")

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
