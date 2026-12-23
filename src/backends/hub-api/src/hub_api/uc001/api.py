"""HTTP routes of UC-001 under /api/uc-001.

The foundation's middleware already requires the Presenter role and sets
`Cache-Control: no-store`. Case IDs resolve against the fixtures, never as
paths. Request bodies are size-limited and reject unknown fields, and errors
return codes only, so nothing the presenter typed is echoed or logged.
"""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError

from .checks import Result
from .events import Envelope
from .fixtures import Fixtures, Minute
from .incident import Rejected, replay

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024


class CaseSummary(Result):
    id: str
    detector: str
    raised_at: Minute
    snapshot_bytes: int | None
    fixture_version: str


def _error(code: int, reason: str, **extra: object) -> JSONResponse:
    return JSONResponse({"code": reason, **extra}, status_code=code)


def router(fixtures: Fixtures, root: Path) -> APIRouter:
    routes = APIRouter(prefix="/api/uc-001")
    version = fixtures.network.fixture_version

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

    @routes.get("/cases/{case_id}/snapshot")
    def snapshot(case_id: str) -> FileResponse:
        path = still(case_id)
        if path is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(path, media_type="image/jpeg")

    @routes.post("/cases/{case_id}/state")
    async def state(case_id: str, request: Request) -> JSONResponse:
        if case_id not in fixtures.cases:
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
            incident = replay(fixtures, envelope)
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
        result = incident.state(version)
        return JSONResponse(result.model_dump(mode="json", by_alias=True))

    return routes
