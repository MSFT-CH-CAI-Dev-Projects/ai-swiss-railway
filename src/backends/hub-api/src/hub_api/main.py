import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.base import RequestResponseEndpoint
from uvicorn.logging import DefaultFormatter

from .access import Principal, container_identity, denial_status, easy_auth_principal
from .model import Model, connect
from .uc001.api import router as uc001_router
from .uc001.fixtures import load_fixtures
from .uc002.api import router as uc002_router
from .uc002.fixtures import load_fixtures as load_uc002

logger = logging.getLogger(__name__)

# Demos still being built stay out of the deployed catalog; dev.py --preview lists them.
PUBLISHED = frozenset({"uc-001"})


def show_codes() -> None:
    """Print the backend's log codes next to uvicorn's own lines.

    Without a handler, Python drops INFO codes such as MODEL_BINDING_VERIFIED,
    which the release gate reads from a new revision's startup. The codes never
    carry IDs, URLs, presenter text or model output.
    """
    codes = logging.getLogger("hub_api")
    if not codes.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            DefaultFormatter("%(levelprefix)s %(message)s", use_colors=False)
        )
        codes.addHandler(handler)
        codes.setLevel(logging.INFO)


class Demo(BaseModel):
    id: str = Field(pattern=r"^uc-[0-9]{3}$")
    perspectives: set[Literal["infrastructure", "transport"]] = Field(min_length=1)


def create_app(
    *,
    tenant: str | None,
    frontend: Path,
    audience: str | None = None,
    principal_for: Callable[[Request], Principal | None] = easy_auth_principal,
    uc001: Path | None = None,
    uc002: Path | None = None,
    shared: Path | None = None,
    model: Model | None = None,
    preview: bool = False,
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

    # Invalid fixtures stop the app at startup, never mid-demo. UC-001 builds
    # event packages under the approver table of the shared fixture root.
    uc001_fx = load_fixtures(uc001, shared) if uc001 and shared else None
    # UC-002's routes serve before its frontend exists; U6 lists it as a demo.
    uc002_fx = load_uc002(uc002, shared) if uc002 and shared else None

    @app.get("/api/demos")
    async def demos() -> list[Demo]:
        # Register a demo only when both its route and its workflow are available.
        available = []
        if uc001_fx is not None:
            available.append(
                Demo(id="uc-001", perspectives={"infrastructure", "transport"})
            )
        return [demo for demo in available if preview or demo.id in PUBLISHED]

    if uc001 is not None and uc001_fx is not None:
        app.include_router(uc001_router(uc001_fx, uc001, model))
    if uc002 is not None and uc002_fx is not None:
        app.include_router(uc002_router(uc002_fx, uc002, model))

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


def uc001_fixtures() -> Path | None:
    root = Path(os.getenv("HUB_UC001_FIXTURES", "fixtures/uc-001"))
    if root.is_dir():
        return root
    # Only the container must have them; dev.py passes the repository's folder.
    if os.getenv("CONTAINER_APP_NAME"):
        logger.warning("UC001_FIXTURES_UNAVAILABLE")
    return None


def uc002_fixtures() -> Path | None:
    root = Path(os.getenv("HUB_UC002_FIXTURES", "fixtures/uc-002"))
    if root.is_dir():
        return root
    if os.getenv("CONTAINER_APP_NAME"):
        logger.warning("UC002_FIXTURES_UNAVAILABLE")
    return None


def shared_fixtures() -> Path | None:
    root = Path(os.getenv("HUB_SHARED_FIXTURES", "fixtures/shared"))
    if root.is_dir():
        return root
    if os.getenv("CONTAINER_APP_NAME"):
        logger.warning("SHARED_FIXTURES_UNAVAILABLE")
    return None


def container_model() -> Model | None:
    """The verified model in Azure; Live stays off on any mismatch."""
    if not os.getenv("CONTAINER_APP_NAME"):
        return None
    account = os.getenv("HUB_MODEL_ACCOUNT_ID", "")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "")
    if not (account and endpoint and deployment):
        logger.warning("MODEL_NOT_CONFIGURED")
        return None
    from azure.identity import DefaultAzureCredential

    # AZURE_CLIENT_ID selects the app's user-assigned managed identity.
    return connect(account, deployment, DefaultAzureCredential(), endpoint=endpoint)


show_codes()
tenant, audience = container_identity()
app = create_app(
    tenant=tenant,
    audience=audience,
    frontend=Path("static"),
    uc001=uc001_fixtures(),
    uc002=uc002_fixtures(),
    shared=shared_fixtures(),
    model=container_model(),
)
