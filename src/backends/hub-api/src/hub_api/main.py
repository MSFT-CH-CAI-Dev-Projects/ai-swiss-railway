import logging
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.base import RequestResponseEndpoint

from .access import Principal, container_identity, denial_status, easy_auth_principal

logger = logging.getLogger(__name__)


class Demo(BaseModel):
    id: str = Field(pattern=r"^uc-[0-9]{3}$")
    perspectives: set[Literal["infrastructure", "transport"]] = Field(min_length=1)


def create_app(
    *,
    tenant: str | None,
    frontend: Path,
    audience: str | None = None,
    principal_for: Callable[[Request], Principal | None] = easy_auth_principal,
) -> FastAPI:
    app = FastAPI(
        docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False
    )

    @app.middleware("http")
    async def require_presenter(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        principal = principal_for(request) if tenant else None
        denied = denial_status(principal, tenant, audience)
        if denied is not None:
            response = Response(status_code=denied)
        else:
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/demos")
    async def demos() -> list[Demo]:
        # Register a demo only when both its route and its workflow are available.
        return []

    assets = frontend / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets))

    @app.api_route("/{path:path}", methods=["GET", "HEAD"])
    def page(path: str) -> FileResponse:
        first = path.partition("/")[0]
        if first in {"api", "assets", ".auth", "docs", "redoc"} or (
            "." in path and path != "index.html"
        ):
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        index = frontend / "index.html"
        if not index.is_file():
            logger.error("FRONTEND_UNAVAILABLE")
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE)
        return FileResponse(index)

    return app


tenant, audience = container_identity()
app = create_app(tenant=tenant, audience=audience, frontend=Path("static"))
