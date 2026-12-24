"""Loopback-only entry point. Not part of the application package or image."""

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from starlette.middleware.trustedhost import TrustedHostMiddleware

from hub_api.access import Claim, Principal
from hub_api.main import create_app
from hub_api.model import Model, connect

FRONTEND = Path(__file__).resolve().parents[2] / "frontends" / "hub" / "dist"
DATA = Path(__file__).resolve().parents[3] / "data" / "synthetic"
UC001 = DATA / "uc-001" / "runtime"
UC002 = DATA / "uc-002" / "runtime"
SHARED = DATA / "shared"


def local_model() -> Model | None:
    """Resolve the deployment from the azd environment, verified as in Azure.

    The endpoint comes from the account itself. Without azd, a sign-in or a
    matching deployment, Live stays off and Replay and Offline still work.
    """
    azd = shutil.which("azd")
    if azd is None:
        print("MODEL_BINDING_FAILED AZD_NOT_FOUND")
        return None
    result = subprocess.run(
        [azd, "env", "get-values", "--output", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print("MODEL_BINDING_FAILED AZD_ENVIRONMENT_UNAVAILABLE")
        return None
    values = json.loads(result.stdout)
    keys = (
        "AZURE_SUBSCRIPTION_ID",
        "AZURE_RESOURCE_GROUP",
        "AZURE_AI_ACCOUNT_NAME",
        "AZURE_OPENAI_DEPLOYMENT_NAME",
    )
    if any(not values.get(key) for key in keys):
        print("MODEL_BINDING_FAILED AZD_VALUES_MISSING")
        return None
    subscription, group, account, deployment = (values[key] for key in keys)
    from azure.identity import DefaultAzureCredential

    account_id = (
        f"/subscriptions/{subscription}/resourceGroups/{group}"
        f"/providers/Microsoft.CognitiveServices/accounts/{account}"
    )
    # The operator's sign-in, even on a machine with its own managed identity.
    credential = DefaultAzureCredential(exclude_managed_identity_credential=True)
    return connect(account_id, deployment, credential)


def local_app(
    *, presenter: bool, model: Model | None = None, preview: bool = False
) -> FastAPI:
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
        uc002=UC002,
        shared=SHARED,
        model=model,
        preview=preview,
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--presenter", action="store_true")
    parser.add_argument(
        "--live",
        action="store_true",
        help="verify the azd environment's model deployment and allow Live calls",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="list demos that are still being built, such as UC-001",
    )
    arguments = parser.parse_args()
    uvicorn.run(
        local_app(
            presenter=arguments.presenter,
            model=local_model() if arguments.live else None,
            preview=arguments.preview,
        ),
        host="127.0.0.1",
        port=8000,
        proxy_headers=False,
        access_log=False,
    )
