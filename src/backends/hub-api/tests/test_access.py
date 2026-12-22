import json
from base64 import b64encode, urlsafe_b64encode
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from hub_api.access import container_identity
from hub_api.main import create_app

HEADER = "X-MS-CLIENT-PRINCIPAL"
IDP = "X-MS-CLIENT-PRINCIPAL-IDP"
ISSUER = "https://login.microsoftonline.com/demo/v2.0"


def principal(*claims: tuple[str, object], provider: str | None = "aad") -> str:
    payload: dict[str, object] = {
        "claims": [{"typ": key, "val": val} for key, val in claims]
    }
    if provider is not None:
        payload["auth_typ"] = provider
    return b64encode(json.dumps(payload).encode()).decode()


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/main.js").write_text("export {};")
    with TestClient(
        create_app(tenant="demo", frontend=tmp_path, audience="demo-hub")
    ) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/"),
        ("GET", "/demos/uc-001"),
        ("GET", "/assets/main.js"),
        ("GET", "/api/demos"),
        ("GET", "/api/unknown"),
        ("POST", "/api/demos"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
    ],
)
def test_unsigned_requests_get_no_hub_content(
    client: TestClient, method: str, path: str
) -> None:
    response = client.request(method, path, follow_redirects=False)

    assert response.status_code == 401
    assert response.headers["cache-control"] == "no-store"
    assert not response.content


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("not-base64", 401),
        (b64encode(b"not-json").decode(), 401),
        (principal(("roles", "Presenter")), 401),
        (principal(("tid", "demo"), ("tid", "other"), ("roles", "Presenter")), 401),
        (principal(("tid", "demo"), ("roles", "Presenter"), provider="other"), 401),
        (principal(("tid", ["demo"]), ("roles", "Presenter")), 401),
        (principal(("tid", "demo"), ("roles", ["Presenter", 1])), 401),
        (principal(("tid", "demo"), ("roles", ["presenter", "Reader"])), 403),
        (principal(("tid", "demo"), ("name", "Presenter")), 403),
        (principal(("tid", "other"), ("roles", ["Presenter"])), 403),
        (principal(("tid", "other"), ("roles", "Presenter")), 403),
        (principal(("tid", "demo")), 403),
        (principal(("tid", "demo"), ("roles", "presenter")), 403),
        (principal(("tid", "demo"), ("roles", "Administrator")), 403),
    ],
)
def test_invalid_or_unassigned_principal_cannot_access_any_surface(
    client: TestClient, header: str, expected: int
) -> None:
    for path in ("/demos/uc-001", "/assets/main.js", "/api/demos", "/api/unknown"):
        response = client.get(path, headers={HEADER: header})
        assert response.status_code == expected
        assert not response.content


def test_duplicate_principals_are_not_combined(client: TestClient) -> None:
    value = principal(("tid", "demo"), ("roles", "Presenter"))
    response = client.get("/api/demos", headers=[(HEADER, value), (HEADER, value)])
    assert response.status_code == 401


@pytest.mark.parametrize(
    "auth_type", [None, "", "Federation", "AuthenticationTypes.Federation"]
)
def test_entra_provider_header_or_exact_issuer_identifies_the_provider(
    client: TestClient, auth_type: str | None
) -> None:
    claims = (("tid", "demo"), ("roles", "Presenter"))
    header = principal(*claims, provider=auth_type)
    assert client.get("/", headers={HEADER: header, IDP: "aad"}).status_code == 200
    issued = principal(*claims, ("iss", ISSUER), provider=auth_type)
    assert client.get("/api/demos", headers={HEADER: issued}).json() == []
    assert client.get("/api/demos", headers={HEADER: header}).status_code == 401


@pytest.mark.parametrize(
    ("header", "idp", "status"),
    [
        (principal(("tid", "demo"), ("roles", "Presenter")), "other", 401),
        (
            principal(("tid", "demo"), ("roles", "Presenter"), provider="other"),
            "aad",
            401,
        ),
        (
            principal(("tid", "demo"), ("roles", "Presenter"), ("iss", "other")),
            "aad",
            401,
        ),
        (
            principal(
                ("tid", "demo"),
                ("roles", "Presenter"),
                ("iss", ISSUER),
                ("iss", "other"),
            ),
            "aad",
            401,
        ),
        (principal(("roles", "Presenter"), provider=None), "aad", 401),
        (
            principal(("tid", "other"), ("roles", "Presenter"), provider=None),
            "aad",
            403,
        ),
        (principal(("tid", "demo"), provider=None), "aad", 403),
        (principal(("tid", "demo"), ("roles", "presenter"), provider=None), "aad", 403),
    ],
)
def test_provider_evidence_cannot_override_conflicts_or_replace_a_tenant_and_role(
    client: TestClient, header: str, idp: str, status: int
) -> None:
    response = client.get("/api/demos", headers={HEADER: header, IDP: idp})
    assert response.status_code == status
    assert not response.content


def test_provider_header_alone_or_repeated_is_not_a_principal(
    client: TestClient,
) -> None:
    assert client.get("/", headers={IDP: "aad"}).status_code == 401
    header = principal(("tid", "demo"), ("roles", "Presenter"))
    response = client.get("/", headers=[(HEADER, header), (IDP, "aad"), (IDP, "aad")])
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("evidence", "provider_header"),
    [
        ([("iss", ISSUER), ("aud", "demo-hub")], {}),
        ([("iss", ISSUER)], {IDP: "aad"}),
        ([("aud", "demo-hub")], {IDP: "aad"}),
    ],
)
def test_platform_scheme_is_not_mistaken_for_a_different_provider(
    client: TestClient, evidence: list[tuple[str, str]], provider_header: dict[str, str]
) -> None:
    header = principal(
        ("tid", "demo"), ("roles", "Presenter"), *evidence, provider="platform-scheme"
    )
    headers = {HEADER: header, **provider_header}
    assert client.get("/", headers=headers).text == "<main>Hub</main>"
    assert client.get("/api/demos", headers=headers).json() == []
    assert client.get("/assets/main.js", headers=headers).text == "export {};"


def test_known_foreign_provider_conflicts_even_with_matching_claims(
    client: TestClient,
) -> None:
    header = principal(
        ("tid", "demo"),
        ("roles", "Presenter"),
        ("iss", ISSUER),
        ("aud", "demo-hub"),
        provider="GitHub",
    )
    assert client.get("/", headers={HEADER: header, IDP: "aad"}).status_code == 401


@pytest.mark.parametrize(
    ("evidence", "provider_header", "status"),
    [
        ([("aud", "demo-hub"), ("roles", "Presenter")], {}, 401),
        ([("iss", ISSUER), ("roles", "Presenter")], {}, 401),
        (
            [("iss", "other"), ("aud", "demo-hub"), ("roles", "Presenter")],
            {IDP: "aad"},
            401,
        ),
        ([("iss", ISSUER), ("aud", "other"), ("roles", "Presenter")], {}, 401),
        (
            [
                ("iss", ISSUER),
                ("aud", "demo-hub"),
                ("aud", "other"),
                ("roles", "Presenter"),
            ],
            {},
            401,
        ),
        ([("iss", ISSUER), ("roles", "Presenter")], {IDP: "other"}, 401),
        ([("iss", ISSUER), ("roles", "Reader")], {IDP: "aad"}, 403),
        (
            [("iss", ISSUER), ("tid", "other"), ("roles", "Presenter")],
            {IDP: "aad"},
            401,
        ),
        ([("aud", "demo-hub")], {IDP: "aad"}, 403),
    ],
)
def test_platform_scheme_still_needs_consistent_evidence_and_an_exact_role(
    client: TestClient,
    evidence: list[tuple[str, str]],
    provider_header: dict[str, str],
    status: int,
) -> None:
    header = principal(("tid", "demo"), *evidence, provider="platform-scheme")
    response = client.get("/api/demos", headers={HEADER: header, **provider_header})
    assert response.status_code == status
    assert not response.content


@pytest.mark.parametrize(
    "header",
    [
        principal(("tid", "demo"), ("roles", "Reader"), ("roles", "Presenter")),
        principal(("tid", "demo"), ("iat", 1700000000), ("roles", "Presenter")),
        principal(("tid", "demo"), ("roles", ["Reader", "Presenter"]), provider="AAD"),
        principal(
            ("tid", "demo"), ("roles", "Presenter"), provider="AzureActiveDirectory"
        ),
        principal(
            ("http://schemas.microsoft.com/identity/claims/tenantid", "demo"),
            (
                "http://schemas.microsoft.com/ws/2008/06/identity/claims/role",
                "Presenter",
            ),
        ),
    ],
)
def test_catalog_is_empty_and_access_is_rechecked(
    client: TestClient, header: str
) -> None:
    response = client.get("/api/demos", headers={HEADER: header})
    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/demos").status_code == 401


def test_unpadded_urlsafe_identity_keeps_the_same_access_checks(
    client: TestClient,
) -> None:
    payload = {
        "auth_typ": "aad",
        "claims": [
            {"typ": "tid", "val": "demo"},
            {"typ": "roles", "val": "Presenter"},
            {"typ": "note", "val": "~~~"},
        ],
    }
    header = urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    assert client.get("/api/demos", headers={HEADER: header}).status_code == 200
    assert client.get("/api/demos", headers={HEADER: header + "!"}).status_code == 401


def test_only_page_routes_fall_back_to_the_shell(client: TestClient) -> None:
    client.headers[HEADER] = principal(("tid", "demo"), ("roles", "Presenter"))
    for path in ("/", "/index.html", "/demos/uc-001"):
        assert client.get(path).text == "<main>Hub</main>"
    assert client.get("/assets/main.js").text == "export {};"
    for path in ("/api", "/api/unknown", "/assets/missing.js", "/missing.pdf", "/docs"):
        response = client.get(path)
        assert response.status_code == 404
        assert response.headers["content-type"] == "application/json"
    assert client.post("/api/demos").status_code == 405


@pytest.mark.parametrize("invalid", ["AZURE_TENANT_ID", "HUB_ENTRA_APP_ID"])
def test_container_requires_both_the_tenant_and_the_sign_in_app(
    invalid: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    tenant, audience = str(uuid4()), str(uuid4())
    headers = {HEADER: principal(("tid", tenant), ("roles", "Presenter"))}
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    monkeypatch.setenv("AZURE_TENANT_ID", tenant)
    monkeypatch.setenv("HUB_ENTRA_APP_ID", audience)
    assert container_identity() == (None, None)
    monkeypatch.setenv("CONTAINER_APP_NAME", "hub")
    assert container_identity() == (tenant, audience)
    monkeypatch.setenv(invalid, "invalid-id")
    configured_tenant, configured_audience = container_identity()
    with TestClient(
        create_app(
            tenant=configured_tenant, audience=configured_audience, frontend=tmp_path
        )
    ) as client:
        assert client.get("/api/demos", headers=headers).status_code == 401
    assert caplog.messages == ["AUTH_CONFIGURATION_INVALID"]


def test_diagnostics_have_codes_not_request_data(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with TestClient(create_app(tenant="demo", frontend=tmp_path)) as client:
        invalid = principal(("name", "synthetic-name"), provider="unknown-provider")
        assert client.get("/api/demos", headers={HEADER: invalid}).status_code == 401
        valid = principal(("tid", "demo"), ("roles", "Presenter"))
        assert client.get("/private-path", headers={HEADER: valid}).status_code == 503
    assert caplog.messages == [
        "AUTH_PRINCIPAL_PROVIDER_INVALID",
        "FRONTEND_UNAVAILABLE",
    ]
    assert all(record.exc_info is None for record in caplog.records)


@pytest.mark.parametrize(
    ("header", "code"),
    [
        ("invalid!", "AUTH_PRINCIPAL_ENCODING_INVALID"),
        (b64encode(b"not-json").decode(), "AUTH_PRINCIPAL_JSON_INVALID"),
        (
            b64encode(b'{"auth_typ":42,"claims":[]}').decode(),
            "AUTH_PRINCIPAL_SCHEME_MALFORMED",
        ),
        (
            principal(("tid", "demo"), ("roles", {"private": "value"})),
            "AUTH_PRINCIPAL_CLAIMS_INVALID",
        ),
        (principal(("roles", "Presenter")), "AUTH_PRINCIPAL_TENANT_INVALID"),
        (principal(("tid", "demo"), provider=None), "AUTH_PRINCIPAL_PROVIDER_MISSING"),
        (
            principal(("tid", "demo"), ("iss", "private")),
            "AUTH_PRINCIPAL_ISSUER_INVALID",
        ),
        (
            principal(("tid", "demo"), ("aud", "private")),
            "AUTH_PRINCIPAL_AUDIENCE_INVALID",
        ),
    ],
)
def test_diagnostic_distinguishes_failure_stage_without_values(
    client: TestClient, caplog: pytest.LogCaptureFixture, header: str, code: str
) -> None:
    response = client.get("/api/demos", headers={HEADER: header})
    assert response.status_code == 401
    assert caplog.messages == [code]
    assert all(record.exc_info is None for record in caplog.records)
