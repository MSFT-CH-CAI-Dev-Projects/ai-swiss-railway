"""Loopback-only entry point. Not part of the application package or image."""

import argparse
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from starlette.middleware.trustedhost import TrustedHostMiddleware

from hub_api.access import Claim, Principal
from hub_api.main import create_app

FRONTEND = Path(__file__).resolve().parents[2] / "frontends" / "hub" / "dist"
UC001 = (
    Path(__file__).resolve().parents[3] / "data" / "synthetic" / "uc-001" / "runtime"
)


def local_app(*, presenter: bool) -> FastAPI:
    if os.getenv("CONTAINER_APP_NAME"):
        raise RuntimeError("LOCAL_ENTRY_POINT_DISABLED")

    def local_principal(request: Request) -> Principal | None:
        if not presenter or not request.client or request.client.host != "127.0.0.1":
            return None
        return Principal(
            auth_typ="aad",
            claims=[Claim(typ="tid", val="local"), Claim(typ="roles", val="Presenter")],
        )

    app = create_app(
        tenant="local",
        frontend=FRONTEND,
        principal_for=local_principal,
        uc001=UC001,
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--presenter", action="store_true")
    uvicorn.run(
        local_app(presenter=parser.parse_args().presenter),
        host="127.0.0.1",
        port=8000,
        proxy_headers=False,
        access_log=False,
    )
