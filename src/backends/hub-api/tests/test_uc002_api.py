import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hub_api.main import create_app, uc002_fixtures
from hub_api.uc002.api import MAX_BODY_BYTES
from hub_api.uc002.fixtures import Fixtures, load_fixtures
from tests.test_access import HEADER, IDP, principal
from tests.test_uc002_session import RUNTIME, SHARED, Harness

PRESENTER = {
    HEADER: principal(("tid", "demo"), ("roles", "Presenter")),
    IDP: "aad",
}


@pytest.fixture(scope="module")
def fx() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    app = create_app(
        tenant="demo", frontend=tmp_path, audience="demo", uc002=RUNTIME, shared=SHARED
    )
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/uc-002/cases"),
        ("GET", "/api/uc-002/cases/A"),
        ("POST", "/api/uc-002/cases/A/state"),
        ("POST", "/api/uc-002/cases/A/check"),
        ("POST", "/api/uc-002/cases/A/propose"),
        ("POST", "/api/uc-002/cases/A/explain"),
    ],
)
def test_routes_need_a_signed_in_presenter(
    client: TestClient, method: str, path: str
) -> None:
    assert client.request(method, path).status_code == 401
    reader = principal(("tid", "demo"), ("roles", "Reader"))
    assert (
        client.request(method, path, headers={HEADER: reader, IDP: "aad"}).status_code
        == 403
    )


def test_cases_and_sheets_hold_no_expected_results(
    client: TestClient, fx: Fixtures
) -> None:
    response = client.get("/api/uc-002/cases", headers=PRESENTER)
    assert response.headers["cache-control"] == "no-store"
    assert [c["id"] for c in response.json()] == ["A", "B", "B-prime", "C"]
    assert {c["fixtureVersion"] for c in response.json()} == {fx.cases.fixture_version}

    sheet = client.get("/api/uc-002/cases/C", headers=PRESENTER).json()
    assert [s["kind"] for s in sheet["script"]] == [
        "receiveNote",
        "ingestPackage",
        "saveVersion",
    ]
    assert {p["packageId"] for p in sheet["packages"]} == {
        "PKG-0117-1",
        "PKG-0117-2",
        "PKG-0117-3",
        "PKG-0117-4",
    }
    assert [s["version"] for s in sheet["saves"]] == list(range(1, 8))
    assert [n["id"] for n in sheet["notes"]] == ["NOTE-0117-04"]
    assert len(sheet["drafts"]) == 12 and sheet["gateTests"] == []
    text = response.text + str(sheet)
    for oracle_only in ("ruleFindings", "expected", "states", "recheck"):
        assert oracle_only not in text
    prime = client.get("/api/uc-002/cases/B-prime", headers=PRESENTER).json()
    assert prime["testFixtures"] == ["fr"]
    assert client.get("/api/uc-002/cases/Z", headers=PRESENTER).json() == {
        "code": "unknownCase"
    }


def test_state_replays_the_log(client: TestClient, fx: Fixtures) -> None:
    harness = Harness(fx, "A")
    harness.check("drafts", "A-drafts")
    response = client.post(
        "/api/uc-002/cases/A/state", json=harness.envelope(), headers=PRESENTER
    )
    assert response.status_code == 200
    state = response.json()
    assert state["current"] == 4 and state["epoch"] == "tab-1"
    assert state["nextStep"] == {
        "at": "16:45",
        "kind": "ingestPackage",
        "package": "PKG-0117-T1",
        "version": None,
        "note": None,
    }
    states = {d["id"]: d["review"]["state"] for d in state["drafts"]}
    assert list(states.values()).count("findings") == 3
    assert state["comparison"]["regenerationAlone"]["existingIssues"] == 3


def test_state_rejects_bad_requests_with_codes_only(
    client: TestClient, fx: Fixtures, caplog: pytest.LogCaptureFixture
) -> None:
    def post(case: str, body: object) -> tuple[int, dict]:
        response = client.post(
            f"/api/uc-002/cases/{case}/state", json=body, headers=PRESENTER
        )
        return response.status_code, response.json()

    harness = Harness(fx, "A")
    envelope = harness.envelope()
    assert post("Z", envelope) == (404, {"code": "unknownCase"})
    assert post("B", envelope) == (422, {"code": "invalidRequest"})
    assert post("A", envelope | {"perspective": "transport"}) == (
        422,
        {"code": "invalidRequest"},
    )
    assert post("A", envelope | {"fixtureVersion": "old"}) == (
        409,
        {"code": "fixtureVersionMismatch"},
    )
    typed = "Persönliche Notiz der Präsentatorin"
    events = [
        {
            "seq": 1,
            "kind": "editDraft",
            "at": "16:46",
            "draftId": "app-de",
            "revision": 1,
            "text": typed,
        }
    ]
    with caplog.at_level(logging.INFO, logger="hub_api"):
        assert post("A", envelope | {"events": events}) == (
            409,
            {
                "code": "eventRejected",
                "rejected": {"seq": 1, "kind": "editDraft", "code": "stepPending"},
            },
        )
    assert caplog.messages == ["UC002_EVENT_REJECTED stepPending"]
    assert typed not in caplog.text

    large = client.post(
        "/api/uc-002/cases/A/state",
        content=b" " * (MAX_BODY_BYTES + 1),
        headers=PRESENTER | {"content-type": "application/json"},
    )
    assert (large.status_code, large.json()) == (413, {"code": "requestTooLarge"})


@pytest.mark.parametrize("operation", ["check", "propose", "explain"])
def test_ai_routes_answer_with_a_code_until_they_exist(
    client: TestClient, operation: str
) -> None:
    response = client.post(f"/api/uc-002/cases/A/{operation}", headers=PRESENTER)
    assert (response.status_code, response.json()) == (
        501,
        {"code": f"{operation}Unavailable"},
    )
    missing = client.post(f"/api/uc-002/cases/Z/{operation}", headers=PRESENTER)
    assert missing.status_code == 404


def test_uc002_needs_its_fixtures_and_stays_out_of_the_catalog(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    app = create_app(
        tenant="demo", frontend=tmp_path, preview=True, uc002=RUNTIME, shared=SHARED
    )
    with TestClient(app) as client:
        assert client.get("/api/demos", headers=PRESENTER).json() == []
    without_shared = create_app(tenant="demo", frontend=tmp_path, uc002=RUNTIME)
    with TestClient(without_shared) as client:
        assert client.get("/api/uc-002/cases", headers=PRESENTER).status_code == 404

    monkeypatch.setenv("HUB_UC002_FIXTURES", str(tmp_path / "missing"))
    monkeypatch.setenv("CONTAINER_APP_NAME", "hub")
    assert uc002_fixtures() is None
    assert caplog.messages == ["UC002_FIXTURES_UNAVAILABLE"]
    monkeypatch.setenv("HUB_UC002_FIXTURES", str(RUNTIME))
    assert uc002_fixtures() == RUNTIME
