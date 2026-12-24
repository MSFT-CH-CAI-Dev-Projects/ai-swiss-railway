import json
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hub_api.main import create_app, shared_fixtures
from hub_api.uc001.api import MAX_BODY_BYTES
from hub_api.uc001.fixtures import Fixtures, load_fixtures
from tests.test_access import HEADER, IDP, principal
from tests.test_uc001_incident import RUNTIME, SHARED_ROOT, Harness

PRESENTER = {
    HEADER: principal(("tid", "demo"), ("roles", "Presenter")),
    IDP: "aad",
}
VERSION = "uc-001-fixtures-1"


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def app_client(frontend: Path, uc001: Path) -> TestClient:
    (frontend / "index.html").write_text("<main>Hub</main>")
    return TestClient(
        create_app(
            tenant="demo",
            frontend=frontend,
            audience="demo",
            uc001=uc001,
            shared=SHARED_ROOT,
        )
    )


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    with app_client(tmp_path, RUNTIME) as client:
        yield client


def test_uc001_needs_the_shared_package_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    app = create_app(tenant="demo", frontend=tmp_path, preview=True, uc001=RUNTIME)
    with TestClient(app) as client:
        assert client.get("/api/demos", headers=PRESENTER).json() == []
        assert client.get("/api/uc-001/cases", headers=PRESENTER).status_code == 404
    monkeypatch.setenv("HUB_SHARED_FIXTURES", str(tmp_path / "missing"))
    monkeypatch.setenv("CONTAINER_APP_NAME", "hub")
    assert shared_fixtures() is None
    assert caplog.messages == ["SHARED_FIXTURES_UNAVAILABLE"]
    monkeypatch.setenv("HUB_SHARED_FIXTURES", str(SHARED_ROOT))
    assert shared_fixtures() == SHARED_ROOT


def envelope(harness: Harness, case: str = "A", **extra: object) -> dict:
    events = [e.model_dump(mode="json", by_alias=True) for e in harness.events]
    return {
        "caseId": case,
        "mode": "replay",
        "fixtureVersion": VERSION,
        "events": events,
        **extra,
    }


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/uc-001/cases"),
        ("GET", "/api/uc-001/cases/A"),
        ("GET", "/api/uc-001/cases/A/snapshot"),
        ("POST", "/api/uc-001/cases/A/state"),
        ("POST", "/api/uc-001/cases/A/plan"),
    ],
)
def test_routes_need_a_signed_in_presenter(
    client: TestClient, method: str, path: str
) -> None:
    assert client.request(method, path).status_code == 401
    reader = principal(("tid", "demo"), ("roles", "Reader"))
    headers = {HEADER: reader, IDP: "aad"}
    assert client.request(method, path, headers=headers).status_code == 403


def test_cases_list_the_three_cases_without_expected_results(
    client: TestClient,
) -> None:
    response = client.get("/api/uc-001/cases", headers=PRESENTER)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    cases = response.json()
    assert [c["id"] for c in cases] == ["A", "C", "D"]
    assert cases[0] == {
        "id": "A",
        "detector": "TSD-FB-07",
        "raisedAt": "2027-01-13T13:57",
        "snapshotBytes": (RUNTIME / "cases" / "A" / "tsd-fb-07-1357.jpg")
        .stat()
        .st_size,
        "fixtureVersion": VERSION,
    }


def test_case_sheet_holds_the_facts_a_screen_shows(client: TestClient) -> None:
    response = client.get("/api/uc-001/cases/A", headers=PRESENTER)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    sheet = response.json()
    assert sheet["start"] == "2027-01-13T13:57"
    assert sheet["fixtureVersion"] == VERSION
    assert sheet["alert"]["alertId"] == "TSD-FB-07-20270113-1357"
    assert sheet["snapshotAvailable"] is True
    people = {r["id"]: (r["person"], r["company"]) for r in sheet["roles"]}
    assert people["trainController"] == ("Jonas Imhof", "VTB Infrastruktur")
    crews = {c["id"]: c for c in sheet["crews"]}
    assert crews["FO-FB-2"]["awayUntil"] == "2027-01-13T15:00"
    assert (crews["FL-BR-2"]["awayPlace"], crews["FL-BR-2"]["awayUntil"]) == (
        "Seewil",
        "2027-01-13T17:00",
    )
    assert crews["FO-FB-1"]["base"] == "Felsbach"
    assert crews["FO-FB-1"]["awayUntil"] is None
    assert {"id": "BRW-FB", "from": "Brunnwil", "to": "Felsbach"} in sheet["segments"]
    assert {"id": "VD", "name": "Valdora"} in sheet["stations"]
    assert sheet["presets"]["closure"]["id"] == "CL-0113-01"
    assert {"id": "BFA", "name": "Busbetrieb Felsbach AG"} in sheet["companies"]
    drivers = {d["id"]: d for d in sheet["drivers"]}
    lino = drivers["lino-baertschi"]
    assert (lino["name"], lino["company"]) == ("Lino Bärtschi", "VTB Personenverkehr")
    assert lino["duty"]["id"] == "D-29"
    assert lino["duty"]["parts"][0] == {
        "kind": "work",
        "from": "2027-01-13T07:40",
        "to": "2027-01-13T11:40",
        "place": None,
    }
    assert drivers["daniel-frei"]["duty"] is None
    first = sheet["steps"][0]
    assert first == {
        "at": "2027-01-13T13:57",
        "kind": "visionResult",
        "role": None,
        "target": "TSD-FB-07-20270113-1357",
    }
    # The device's still name and raw video never leave the backend.
    assert "approvedStill" not in response.text
    assert "rawVideo" not in response.text

    sheet_c = client.get("/api/uc-001/cases/C", headers=PRESENTER).json()
    assert (sheet_c["presets"], sheet_c["steps"]) == (None, [])
    assert {c["id"] for c in sheet_c["crews"] if c["awayUntil"]} == {
        "FO-FB-1",
        "FO-FB-2",
    }
    response = client.get("/api/uc-001/cases/X", headers=PRESENTER)
    assert (response.status_code, response.json()) == (404, {"code": "unknownCase"})


def test_snapshot_serves_only_the_approved_still(
    fixtures: Fixtures, tmp_path: Path
) -> None:
    runtime = tmp_path / "runtime"
    shutil.copytree(RUNTIME, runtime)
    still = runtime / "cases" / "A" / fixtures.cases["A"].device.approved_still
    (runtime / "cases" / "C" / fixtures.cases["C"].device.approved_still).unlink()
    (tmp_path / "web").mkdir()
    with app_client(tmp_path / "web", runtime) as client:
        response = client.get("/api/uc-001/cases/A/snapshot", headers=PRESENTER)
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/jpeg"
        assert response.content == still.read_bytes()
        cases = client.get("/api/uc-001/cases", headers=PRESENTER).json()
        assert cases[0]["snapshotBytes"] == still.stat().st_size
        assert cases[1]["snapshotBytes"] is None
        for case in ("C", "X", "..", "A%2F..%2Fnetwork.json"):
            path = f"/api/uc-001/cases/{case}/snapshot"
            assert client.get(path, headers=PRESENTER).status_code == 404


def test_state_replays_the_scripted_path(
    client: TestClient, fixtures: Fixtures
) -> None:
    harness = Harness(fixtures)
    harness.script()
    response = client.post(
        "/api/uc-001/cases/A/state", json=envelope(harness), headers=PRESENTER
    )
    assert response.status_code == 200
    state = response.json()
    expected = harness.incident.state(VERSION).model_dump(mode="json", by_alias=True)
    assert state == expected
    assert state["beat"] == "after"
    assert [p["packageId"] for p in state["packages"]["approved"]] == [
        "PKG-0117-1",
        "PKG-0117-2",
    ]


def test_state_of_an_empty_log_offers_the_first_actions(
    client: TestClient, fixtures: Fixtures
) -> None:
    for case in ("A", "C", "D"):
        body = envelope(Harness(fixtures, case), case)
        response = client.post(
            f"/api/uc-001/cases/{case}/state", json=body, headers=PRESENTER
        )
        assert response.status_code == 200
        assert response.json()["beat"] == "normal"


def test_state_names_the_first_rejected_event(
    client: TestClient, fixtures: Fixtures
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "closeSegment"})
    body = envelope(harness)
    body["events"].append({**body["events"][-1], "seq": len(body["events"]) + 1})
    response = client.post("/api/uc-001/cases/A/state", json=body, headers=PRESENTER)
    assert response.status_code == 409
    assert response.json() == {
        "code": "eventRejected",
        "rejected": {
            "seq": len(body["events"]),
            "kind": "closeSegment",
            "code": "alreadyDone",
        },
    }


@pytest.mark.parametrize(
    ("case", "change", "status", "code"),
    [
        ("A", {"fixtureVersion": "uc-001-fixtures-0"}, 409, "fixtureVersionMismatch"),
        ("A", {"caseId": "C"}, 422, "invalidRequest"),
        ("A", {"mode": "offline", "unknown": 1}, 422, "invalidRequest"),
        ("X", {}, 404, "unknownCase"),
    ],
)
def test_state_refuses_mismatched_or_invalid_envelopes(
    client: TestClient,
    fixtures: Fixtures,
    case: str,
    change: dict,
    status: int,
    code: str,
) -> None:
    body = {**envelope(Harness(fixtures)), **change}
    path = f"/api/uc-001/cases/{case}/state"
    response = client.post(path, json=body, headers=PRESENTER)
    assert (response.status_code, response.json()) == (status, {"code": code})


@pytest.mark.parametrize("at", ["2027-01-13T13:57+01:00", "2027-01-13T13:57:30"])
def test_state_refuses_zoned_or_sub_minute_times(
    client: TestClient, fixtures: Fixtures, at: str
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "closeSegment"})
    body = envelope(harness)
    body["events"][0]["at"] = at
    response = client.post("/api/uc-001/cases/A/state", json=body, headers=PRESENTER)
    assert (response.status_code, response.json()) == (422, {"code": "invalidRequest"})


def test_state_refuses_malformed_and_oversized_bodies(client: TestClient) -> None:
    path = "/api/uc-001/cases/A/state"
    headers = {**PRESENTER, "content-type": "application/json"}
    secret = "presenter typed this"
    response = client.post(path, content=f'{{"caseId": "{secret}"', headers=headers)
    assert (response.status_code, response.json()) == (422, {"code": "invalidRequest"})
    assert secret not in response.text
    big = json.dumps({"caseId": "A", "pad": "x" * MAX_BODY_BYTES})
    response = client.post(path, content=big, headers=headers)
    assert (response.status_code, response.json()) == (413, {"code": "requestTooLarge"})


def test_missing_fixtures_leave_the_routes_out(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<main>Hub</main>")
    with TestClient(
        create_app(tenant="demo", frontend=tmp_path, audience="demo")
    ) as client:
        response = client.get("/api/uc-001/cases", headers=PRESENTER)
        assert response.status_code == 404
