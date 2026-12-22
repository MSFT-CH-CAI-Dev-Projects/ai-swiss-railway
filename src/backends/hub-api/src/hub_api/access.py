import logging
import os
from base64 import b64decode
from typing import Literal
from uuid import UUID

from fastapi import Request, status
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Easy Auth may map Entra's short claim names to their URI equivalents.
TENANT_CLAIMS = {"tid", "http://schemas.microsoft.com/identity/claims/tenantid"}
ROLE_CLAIMS = {"roles", "http://schemas.microsoft.com/ws/2008/06/identity/claims/role"}


class Claim(BaseModel):
    typ: str
    val: str


class Principal(BaseModel):
    auth_typ: Literal["aad"]
    claims: list[Claim]


def container_tenant() -> str | None:
    # A local server has no trusted ingress to provide identity headers.
    if not os.getenv("CONTAINER_APP_NAME"):
        return None
    try:
        return str(UUID(os.getenv("AZURE_TENANT_ID", "")))
    except ValueError:
        logger.error("AUTH_CONFIGURATION_INVALID")
        return None


def easy_auth_principal(request: Request) -> Principal | None:
    values = request.headers.getlist("x-ms-client-principal")
    if not values:
        return None
    if len(values) != 1:
        logger.warning("AUTH_PRINCIPAL_INVALID")
        return None
    try:
        return Principal.model_validate_json(b64decode(values[0], validate=True))
    except ValueError:
        # Validation errors include input values. Never log the exception.
        logger.warning("AUTH_PRINCIPAL_INVALID")
        return None


def denial_status(principal: Principal | None, tenant: str | None) -> int | None:
    if not tenant or principal is None:
        return status.HTTP_401_UNAUTHORIZED
    tenants = {c.val.lower() for c in principal.claims if c.typ in TENANT_CLAIMS}
    if len(tenants) != 1 or "" in tenants:
        return status.HTTP_401_UNAUTHORIZED
    if tenant not in tenants:
        return status.HTTP_403_FORBIDDEN
    if not any(c.typ in ROLE_CLAIMS and c.val == "Presenter" for c in principal.claims):
        return status.HTTP_403_FORBIDDEN
    return None
