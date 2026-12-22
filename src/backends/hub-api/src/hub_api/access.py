import logging
import os
from base64 import b64decode
from uuid import UUID

from fastapi import Request, status
from pydantic import BaseModel, PrivateAttr, ValidationError, field_validator

logger = logging.getLogger(__name__)

ENTRA_PROVIDERS = {"aad", "azureactivedirectory"}
OTHER_EASY_AUTH_PROVIDERS = {"facebook", "github", "google", "twitter", "x", "apple"}
GENERIC_AUTH_TYPES = {"", "federation", "authenticationtypes.federation"}

# Easy Auth may map Entra's short claim names to their URI equivalents.
TENANT_CLAIMS = {"tid", "http://schemas.microsoft.com/identity/claims/tenantid"}
ROLE_CLAIMS = {"roles", "http://schemas.microsoft.com/ws/2008/06/identity/claims/role"}


class Claim(BaseModel):
    typ: str
    val: str


class Principal(BaseModel):
    auth_typ: str | None = None
    claims: list[Claim]
    _entra_header: bool = PrivateAttr(default=False)

    def values(self, types: set[str]) -> set[str]:
        return {claim.val for claim in self.claims if claim.typ in types}

    def identifies_entra(self, *, issuer: bool, audience: bool) -> bool:
        scheme = (self.auth_typ or "").strip().lower()
        if scheme in OTHER_EASY_AUTH_PROVIDERS:
            return False
        if scheme in ENTRA_PROVIDERS:
            return True
        if scheme in GENERIC_AUTH_TYPES:
            return self._entra_header or issuer
        # An unfamiliar handler name is not provider evidence. Require two
        # independent matches from Easy Auth, including the provider or issuer.
        return (issuer and audience) or (self._entra_header and (issuer or audience))

    @field_validator("claims", mode="before")
    @classmethod
    def access_claims(cls, value: object) -> object:
        if not isinstance(value, list):
            return value

        claims: list[object] = []
        for claim in value:
            # Leave malformed entries and already constructed claims to Pydantic.
            if (
                not isinstance(claim, dict)
                or not isinstance(claim.get("typ"), str)
                or "val" not in claim
            ):
                claims.append(claim)
                continue
            kind = claim["typ"]
            # Non-authorisation values such as timestamps need not be strings.
            if kind in ROLE_CLAIMS and isinstance(claim.get("val"), list):
                claims.extend({"typ": kind, "val": role} for role in claim["val"])
            elif kind in TENANT_CLAIMS or kind in ROLE_CLAIMS or kind in {"iss", "aud"}:
                claims.append(claim)
        return claims


def container_identity() -> tuple[str | None, str | None]:
    # A local server has no trusted ingress to provide identity headers.
    if not os.getenv("CONTAINER_APP_NAME"):
        return None, None
    try:
        tenant = UUID(os.getenv("AZURE_TENANT_ID", ""))
        audience = UUID(os.getenv("HUB_ENTRA_APP_ID", ""))
    except ValueError:
        logger.error("AUTH_CONFIGURATION_INVALID")
        return None, None
    return str(tenant), str(audience)


def easy_auth_principal(request: Request) -> Principal | None:
    values = request.headers.getlist("x-ms-client-principal")
    if not values:
        return None
    if len(values) != 1:
        logger.warning("AUTH_PRINCIPAL_DUPLICATE")
        return None

    providers = request.headers.getlist("x-ms-client-principal-idp")
    if providers and (
        len(providers) != 1 or providers[0].lower() not in ENTRA_PROVIDERS
    ):
        logger.warning("AUTH_PRINCIPAL_IDP_INVALID")
        return None

    encoded = values[0]
    if "=" not in encoded:
        encoded += "=" * (-len(encoded) % 4)
    try:
        decoded = b64decode(encoded, altchars=b"-_", validate=True)
    except ValueError:
        logger.warning("AUTH_PRINCIPAL_ENCODING_INVALID")
        return None
    try:
        principal = Principal.model_validate_json(decoded)
    except ValidationError as error:
        # Never emit the exception, input, claim names or values.
        first = error.errors(
            include_input=False, include_context=False, include_url=False
        )[0]
        if first["type"] == "json_invalid":
            logger.warning("AUTH_PRINCIPAL_JSON_INVALID")
        elif first["loc"] == ("auth_typ",):
            logger.warning("AUTH_PRINCIPAL_SCHEME_MALFORMED")
        else:
            logger.warning("AUTH_PRINCIPAL_CLAIMS_INVALID")
        return None
    principal._entra_header = bool(providers)
    return principal


def denial_status(
    principal: Principal | None, tenant: str | None, audience: str | None = None
) -> int | None:
    if not tenant or principal is None:
        return status.HTTP_401_UNAUTHORIZED
    issuers = principal.values({"iss"})
    audiences = principal.values({"aud"})
    if issuers and issuers != {f"https://login.microsoftonline.com/{tenant}/v2.0"}:
        logger.warning("AUTH_PRINCIPAL_ISSUER_INVALID")
        return status.HTTP_401_UNAUTHORIZED
    if audiences and (not audience or audiences != {audience}):
        logger.warning("AUTH_PRINCIPAL_AUDIENCE_INVALID")
        return status.HTTP_401_UNAUTHORIZED

    if not principal.identifies_entra(issuer=bool(issuers), audience=bool(audiences)):
        if principal.auth_typ:
            logger.warning("AUTH_PRINCIPAL_PROVIDER_INVALID")
        else:
            logger.warning("AUTH_PRINCIPAL_PROVIDER_MISSING")
        return status.HTTP_401_UNAUTHORIZED

    tenants = {value.lower() for value in principal.values(TENANT_CLAIMS)}
    if len(tenants) != 1 or "" in tenants:
        logger.warning("AUTH_PRINCIPAL_TENANT_INVALID")
        return status.HTTP_401_UNAUTHORIZED
    if tenant not in tenants:
        return status.HTTP_403_FORBIDDEN
    if "Presenter" not in principal.values(ROLE_CLAIMS):
        return status.HTTP_403_FORBIDDEN
    return None
