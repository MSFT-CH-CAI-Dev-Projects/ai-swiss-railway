import json
from base64 import b64encode
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from hub_api.access import container_tenant
from hub_api.main import create_app

HEADER = "X-MS-CLIENT-PRINCIPAL"


def principal(*claims: tuple[str, str], provider: str = "aad") -> str:
    payload = {
        "auth_typ": provider,
        "claims": [{"typ": key, "val": val} for key, val in claims],
    }
    return b64encode(json.dumps(payload).encode()).decode()


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/main.js").write_text("export {};")
    with TestClient(create_app(tenant="demo", frontend=tmp_path)) as client:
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
    "header",
    [
        principal(("tid", "demo"), ("roles", "Reader"), ("roles", "Presenter")),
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


def test_tenant_is_required_in_container_apps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = str(uuid4())
    headers = {HEADER: principal(("tid", tenant), ("roles", "Presenter"))}
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    monkeypatch.setenv("AZURE_TENANT_ID", tenant)
    assert container_tenant() is None
    monkeypatch.setenv("CONTAINER_APP_NAME", "hub")
    assert container_tenant() == tenant
    monkeypatch.setenv("AZURE_TENANT_ID", "not-a-tenant-id")
    with TestClient(create_app(tenant=container_tenant(), frontend=tmp_path)) as client:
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
    assert caplog.messages == ["AUTH_PRINCIPAL_INVALID", "FRONTEND_UNAVAILABLE"]
    assert all(record.exc_info is None for record in caplog.records)
