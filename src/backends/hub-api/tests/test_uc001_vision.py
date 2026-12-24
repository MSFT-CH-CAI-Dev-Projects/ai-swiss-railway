import json
import logging
import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hub_api.main import create_app
from hub_api.model import Model
from hub_api.uc001.fixtures import Fixtures, load_fixtures
from hub_api.uc001.vision import (
    InvalidOutput,
    VisionOutput,
    cited_fields,
    device_request,
    jpeg_size,
    validate,
)
from tests.model_stub import DEPLOYMENT, ENDPOINT, Stub, jpeg, ok
from tests.test_uc001_api import PRESENTER, VERSION
from tests.test_uc001_incident import EXPECTED, RUNTIME, SHARED_ROOT, Harness, read

BOUNDARY = EXPECTED / "boundary"
OFFLINE = read(RUNTIME / "offline" / "vision.json")["cases"]


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def runtime(tmp_path: Path, fixtures: Fixtures, stills: bool = True) -> Path:
    root = tmp_path / "runtime"
    shutil.copytree(RUNTIME, root)
    for case in fixtures.cases.values():
        still = root / "cases" / case.id / case.device.approved_still
        if stills:
            still.write_bytes(jpeg(640, 480))
        else:
            still.unlink()
    return root


def client_for(tmp_path: Path, root: Path, model: Model | None) -> TestClient:
    web = tmp_path / "web"
    web.mkdir(exist_ok=True)
    (web / "index.html").write_text("<main>Hub</main>")
    app = create_app(
        tenant="demo",
        frontend=web,
        audience="demo",
        uc001=root,
        shared=SHARED_ROOT,
        model=model,
    )
    return TestClient(app)


def body(
    case: str = "A",
    mode: str = "live",
    events: list | None = None,
    **extra: Any,
) -> dict[str, Any]:
    return {
        "caseId": case,
        "mode": mode,
        "fixtureVersion": VERSION,
        "events": events or [],
        "language": "fr",
        "perspective": "infrastructure",
        **extra,
    }


def with_regions(output: dict) -> dict:
    """Case A's pre-authored output with the regions a Live run returns."""
    found = json.loads(json.dumps(output))
    found["observations"][0]["region"] = [300, 40, 200, 160]
    found["cannot_see"][0]["region"] = [250, 300, 300, 120]
    found["cannot_see"][1]["region"] = [320, 60, 120, 80]
    return found


def summary(vision: dict) -> dict:
    """The fields Live runs compare: no confidence, no regions."""
    keys = ("id", "type", "object", "recordField", "recordValue")
    return {
        "verdict": vision["verdict"],
        "observations": [{k: o[k] for k in keys} for o in vision["observations"]],
        "cannotSee": [
            {k: u[k] for k in ("id", "item", "recordField", "recordValue")}
            for u in vision["cannotSee"] or []
        ],
    }


def expected(case: str) -> dict:
    found = read(EXPECTED / f"case-{case.lower()}.json")["vision"]
    keys = ("id", "type", "object", "recordField", "recordValue")
    return {
        "verdict": found["verdict"],
        "observations": [{k: o[k] for k in keys} for o in found["observations"]],
        "cannotSee": [
            {k: u[k] for k in ("id", "item", "recordField", "recordValue")}
            for u in found["cannotSee"] or []
        ],
    }


def test_jpeg_size_reads_the_frame_header() -> None:
    assert jpeg_size(jpeg(1280, 720)) == (1280, 720)
    with pytest.raises(Exception, match="snapshotInvalid"):
        jpeg_size(b"GIF89a")


def test_citeable_fields_exclude_identifiers_times_and_files(
    fixtures: Fixtures,
) -> None:
    record = fixtures.cases["A"].alert.model_dump(mode="json", by_alias=True)
    fields = cited_fields(record)
    assert fields["overheadLineContact"] == "notEvaluated"
    assert fields["gaugeIntrusion"] == "unknown"
    assert fields["conditions.precipitation"] == "wet snow"
    assert not {"alertId", "raisedAt", "snapshot.file", "videoRetainedOnDevice"} & set(
        fields
    )


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"observations": [], "verdict": "discrepancies"}, "verdictMismatch"),
        ({"verdict": "noDiscrepancyVisible"}, "verdictMismatch"),
        (
            {
                "observations": [
                    {
                        "type": "objectOnOverheadLine",
                        "object": "tree",
                        "record_field": "treeHeight",
                        "region": None,
                        "confidence": "high",
                    }
                ]
            },
            "unknownRecordField",
        ),
        (
            {
                "observations": [
                    {
                        "type": "objectOnOverheadLine",
                        "object": "tree",
                        "record_field": None,
                        "region": [600, 400, 100, 100],
                        "confidence": "high",
                    }
                ]
            },
            "regionOutsideImage",
        ),
        (
            {
                "observations": [
                    {
                        "type": "objectOnOverheadLine",
                        "object": "tree",
                        "record_field": None,
                        "region": [10, 10, 0, 10],
                        "confidence": "high",
                    }
                ]
            },
            "regionOutsideImage",
        ),
        (
            {
                "cannot_see": [
                    {"item": "trackNotVisible", "record_field": None, "region": None},
                    {"item": "trackNotVisible", "record_field": None, "region": None},
                ]
            },
            "repeatedUnknown",
        ),
    ],
)
def test_invalid_output_is_refused_as_a_whole(
    fixtures: Fixtures, change: dict, code: str
) -> None:
    output = VisionOutput.model_validate({**OFFLINE["A"], **change})
    record = fixtures.cases["A"].alert.model_dump(mode="json", by_alias=True)
    with pytest.raises(InvalidOutput) as caught:
        validate(output, record, (640, 480))
    assert caught.value.code == code


def test_ids_follow_a_stable_order_whatever_the_model_order(
    fixtures: Fixtures,
) -> None:
    output = with_regions(OFFLINE["A"])
    output["cannot_see"].reverse()
    record = fixtures.cases["A"].alert.model_dump(mode="json", by_alias=True)
    observations, unknowns = validate(
        VisionOutput.model_validate(output), record, (640, 480)
    )
    assert [(o.id, o.type) for o in observations] == [("O1", "objectOnOverheadLine")]
    assert [(u.id, u.item) for u in unknowns] == [
        ("O2", "clearanceNotVisible"),
        ("O3", "wireBehindObject"),
        ("O4", "overheadLineEnergised"),
        ("O5", "trackBeyond60m"),
    ]


@pytest.mark.parametrize("case", ["A", "C", "D"])
def test_offline_gives_the_expected_typed_result_without_a_call(
    tmp_path: Path, fixtures: Fixtures, case: str
) -> None:
    stub = Stub()
    with client_for(tmp_path, RUNTIME, stub.model()) as client:
        response = client.post(
            f"/api/uc-001/cases/{case}/vision",
            json=body(case, "offline"),
            headers=PRESENTER,
        )
    assert response.status_code == 200
    vision = response.json()["vision"]
    assert (vision["mode"], vision["run"]) == ("offline", "preAuthored")
    assert (vision["language"], vision["perspective"]) == ("fr", "infrastructure")
    assert summary(vision) == expected(case)
    assert stub.requests == []


def test_replay_never_borrows_another_result_or_calls_the_model(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    root = runtime(tmp_path, fixtures)
    manifest = {
        "fixtureVersion": VERSION,
        "runs": [
            {
                "case": "A",
                "branch": "scenario",
                "step": "vision",
                "run": "live-0123456789ab",
                "output": with_regions(OFFLINE["A"]),
            }
        ],
    }
    (root / "replay" / "manifest.json").write_text(json.dumps(manifest))
    stub = Stub()
    with client_for(tmp_path, root, stub.model()) as client:
        recorded = client.post(
            "/api/uc-001/cases/A/vision", json=body("A", "replay"), headers=PRESENTER
        )
        missing = client.post(
            "/api/uc-001/cases/C/vision", json=body("C", "replay"), headers=PRESENTER
        )
    assert recorded.status_code == 200
    vision = recorded.json()["vision"]
    assert (vision["mode"], vision["run"]) == ("replay", "live-0123456789ab")
    assert summary(vision) == expected("A")
    assert (missing.status_code, missing.json()) == (404, {"code": "notRecorded"})
    assert stub.requests == []


def test_live_sends_the_record_and_still_and_validates_the_answer(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    root = runtime(tmp_path, fixtures)
    stub = Stub(ok(with_regions(OFFLINE["A"])))
    with client_for(tmp_path, root, stub.model()) as client:
        response = client.post(
            "/api/uc-001/cases/A/vision", json=body(), headers=PRESENTER
        )
    assert response.status_code == 200
    vision, trace = response.json()["vision"], response.json()["trace"]
    assert vision["mode"] == "live" and vision["run"].startswith("live-")
    assert summary(vision) == expected("A")
    assert vision["observations"][0]["region"] == [300, 40, 200, 160]
    [request] = stub.requests
    assert str(request.url) == ENDPOINT + "chat/completions"
    sent = stub.bodies()[0]
    assert sent["model"] == DEPLOYMENT
    assert sent["max_completion_tokens"] == 1500
    system, user = sent["messages"]
    assert "French" in system["content"] and "Infrastructure" in system["content"]
    text, image = user["content"]
    record = json.loads(text["text"].split("\n", 1)[1])
    assert record["overheadLineContact"] == "notEvaluated"
    assert record["conditions.precipitation"] == "wet snow"
    assert "alertId" not in record and "snapshot.file" not in record
    schema = json.dumps(sent["response_format"]["json_schema"]["schema"])
    assert '"conditions.precipitation"' in schema and '"alertId"' not in schema
    assert image["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert [t["step"] for t in trace] == ["boundary", "model", "validation", "ids"]
    model = trace[1]["values"]
    assert (model["inputTokens"], model["outputTokens"]) == (1200, 180)


@pytest.mark.parametrize(
    ("answer", "failure"),
    [
        (ok(None, refusal="No."), "refused"),
        (ok({**OFFLINE["A"], "verdict": "noDiscrepancyVisible"}), "invalidOutput"),
    ],
)
def test_live_failures_give_the_record_fallback(
    tmp_path: Path, fixtures: Fixtures, answer: Any, failure: str
) -> None:
    root = runtime(tmp_path, fixtures)
    with client_for(tmp_path, root, Stub(answer).model()) as client:
        response = client.post(
            "/api/uc-001/cases/A/vision", json=body(), headers=PRESENTER
        )
        vision = response.json()["vision"]
        assert response.status_code == 200
        assert (vision["verdict"], vision["failure"]) == (None, failure)
        event = {
            "seq": 1,
            "kind": "visionResult",
            "at": "2027-01-13T13:57",
            "target": "TSD-FB-07-20270113-1357",
            "vision": vision,
        }
        state = client.post(
            "/api/uc-001/cases/A/state",
            json={k: v for k, v in body(events=[event]).items() if k in STATE},
            headers=PRESENTER,
        ).json()
    assert state["fallback"]["reason"] == failure


STATE = {"caseId", "mode", "fixtureVersion", "events"}


@pytest.mark.parametrize(
    ("model", "stills", "extra", "status", "code"),
    [
        (False, True, {}, 503, "liveUnavailable"),
        (True, False, {}, 503, "snapshotUnavailable"),
        (True, True, {"liveCalls": 60}, 429, "sessionLimit"),
    ],
)
def test_live_refuses_without_a_model_still_or_budget(
    tmp_path: Path,
    fixtures: Fixtures,
    model: bool,
    stills: bool,
    extra: dict,
    status: int,
    code: str,
) -> None:
    root = runtime(tmp_path, fixtures, stills)
    stub = Stub()
    with client_for(tmp_path, root, stub.model() if model else None) as client:
        response = client.post(
            "/api/uc-001/cases/A/vision", json=body(**extra), headers=PRESENTER
        )
    assert (response.status_code, response.json()) == (status, {"code": code})
    assert stub.requests == []


def test_vision_is_locked_once_people_acted_on_it(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "closeSegment"})
    events = [e.model_dump(mode="json", by_alias=True) for e in harness.events]
    stub = Stub()
    with client_for(tmp_path, RUNTIME, stub.model()) as client:
        response = client.post(
            "/api/uc-001/cases/A/vision",
            json=body("A", "replay", events),
            headers=PRESENTER,
        )
    assert (response.status_code, response.json()) == (409, {"code": "visionLocked"})


def test_raw_video_never_leaves_the_device(
    tmp_path: Path, fixtures: Fixtures, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    boundary = read(BOUNDARY / "device.json")
    root = runtime(tmp_path, fixtures)
    raw = root / "cases" / "A" / boundary["rawVideo"]
    shutil.copy(BOUNDARY / boundary["rawVideo"], raw)
    sentinel = boundary["sentinel"]
    assert sentinel in raw.read_text()
    case = fixtures.cases["A"]
    leaky = case.model_copy(
        update={"device": case.device.model_copy(update={"raw_video": raw.name})}
    )
    request = device_request(root, leaky)
    assert request.still == jpeg(640, 480)
    assert sentinel not in json.dumps(request.record)
    stub = Stub(ok(with_regions(OFFLINE["A"])))
    with client_for(tmp_path, root, stub.model()) as client:
        response = client.post(
            "/api/uc-001/cases/A/vision", json=body(), headers=PRESENTER
        )
    assert response.status_code == 200
    sent = stub.requests[0].content.decode()
    assert sentinel not in sent and raw.name not in sent
    assert sentinel not in json.dumps(response.json())
    assert sentinel not in caplog.text


def test_logs_carry_codes_not_content(
    tmp_path: Path, fixtures: Fixtures, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    root = runtime(tmp_path, fixtures)
    stub = Stub(ok(with_regions(OFFLINE["A"])))
    with client_for(tmp_path, root, stub.model()) as client:
        client.post("/api/uc-001/cases/A/vision", json=body(), headers=PRESENTER)
    assert "UC001_VISION live discrepancies" in caplog.text
    for content in ("overheadLineContact", "notEvaluated", "base64", "Alert record"):
        assert content not in caplog.text
