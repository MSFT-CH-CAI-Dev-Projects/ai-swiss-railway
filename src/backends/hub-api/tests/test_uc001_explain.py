"""UC-001 card explanations and the /explain route against a stub model."""

import json
import logging
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from hub_api.uc001 import explain
from hub_api.uc001.fixtures import Fixtures, load_fixtures
from tests.model_stub import Stub, ok
from tests.test_model import FILTERED
from tests.test_uc001_api import PRESENTER, VERSION
from tests.test_uc001_incident import RUNTIME, SHARED_ROOT, Harness
from tests.test_uc001_plan import (
    ALTERNATIVE,
    INITIAL,
    PRESET_TEXT,
    events,
    rejected_with,
    root_with,
)
from tests.test_uc001_vision import client_for

REVISION_1 = ["C1", "C5", "C2", "C3", "C4", "C6"]


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def revision(fixtures: Fixtures, number: int) -> Harness:
    """Case A's script through its initial plan and `number - 1` alternatives."""
    harness = Harness(fixtures)
    harness.script(INITIAL)
    for _ in range(number - 1):
        harness.script(ALTERNATIVE)
    return harness


def request(harness: Harness, mode: str = "live", **extra: Any) -> dict[str, Any]:
    return {
        "caseId": "A",
        "mode": mode,
        "fixtureVersion": VERSION,
        "events": events(harness, mode),
        "language": "de",
        "perspective": "transport",
        **extra,
    }


def post(client: TestClient, body: dict[str, Any]) -> httpx.Response:
    return client.post("/api/uc-001/cases/A/explain", json=body, headers=PRESENTER)


def texts(*cards: str, text: str = "Die Trasse bleibt.") -> dict[str, Any]:
    return {"explanations": [{"card": c, "text": text} for c in cards]}


def prompt(stub: Stub) -> tuple[str, list[dict[str, Any]]]:
    (sent,) = stub.bodies()
    system, user = sent["messages"]
    return system["content"], json.loads(user["content"].split("\n", 1)[1])


def test_live_writes_one_text_per_card_in_one_call(
    tmp_path: Path, fixtures: Fixtures, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    written = "Die Ablösung bleibt regelkonform."
    stub = Stub(ok(texts(*REVISION_1, text=written)))
    with client_for(tmp_path, RUNTIME, stub.model()) as client:
        response = post(client, request(revision(fixtures, 1)))
    assert response.status_code == 200, response.json()
    found = response.json()["explanations"]
    assert (found["revision"], found["mode"], found["failure"]) == (1, "live", None)
    assert found["run"].startswith("live-")
    assert [c["card"] for c in found["cards"]] == REVISION_1
    assert found["cards"][1]["key"] == "C5 OPT-3415-R1"
    assert {c["run"] for c in found["cards"]} == {found["run"]}
    (sent,) = stub.bodies()
    assert sent["max_completion_tokens"] == 1500
    assert sent["reasoning_effort"] == "none"
    assert f'"enum": {json.dumps(REVISION_1)}' in json.dumps(sent["response_format"])
    system, data = prompt(stub)
    assert "Write in German" in system and "Transport (" in system
    assert "Never say that anyone is assigned" in system
    # The model sees names, never station, people or company IDs.
    assert "Brunnwil" in json.dumps(data) and "Corina Item" in json.dumps(data)
    assert '"BRW"' not in json.dumps(data) and "corina-item" not in json.dumps(data)
    assert response.json()["trace"][-1]["values"] == {"cards": 6, "kept": 6}
    assert "UC001_EXPLAIN live transport ok 6/6" in caplog.text
    assert written not in caplog.text and "OPT-3415" not in caplog.text


def test_infrastructure_explains_only_cards_that_change_a_train(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    stub = Stub(ok(texts("C1", "C2", "C4", text="Le sillon change.")))
    body = request(revision(fixtures, 1), language="fr", perspective="infrastructure")
    with client_for(tmp_path, RUNTIME, stub.model()) as client:
        found = post(client, body).json()["explanations"]
    assert [c["card"] for c in found["cards"]] == ["C1", "C2", "C4"]
    system, data = prompt(stub)
    assert "Write in French" in system and "Infrastructure (" in system
    assert [d["card"]["id"] for d in data] == ["C1", "C2", "C4"]
    assert {o["kind"] for o in data[0]["options"]} >= {"reroute", "cancel"}


@pytest.mark.parametrize(
    ("card", "text", "rule"),
    [
        ("C1", "RE3415 fährt ab Brunnwil um 14:32 auf BT-P-1432.", None),
        ("C1", "RE 3412 wendet.", "unknownTrain"),
        ("C1", "Statt OPT-3415-P2 gilt diese Trasse.", "unknownId"),
        ("C1", "Abfahrt 14:33.", "unknownTime"),
        ("C1", "Abfahrt 9:05.", "unknownTime"),
        ("C1", "Abfahrt 14.33 Uhr.", "unknownTime"),
        ("C1", "Départ à 14h33.", "unknownTime"),
        ("C1", "Partenza alle 14.32, arrivo 15 h 04.", None),
        ("C1", "Zug 3412 wendet.", "unknownTrain"),
        ("C1", "Zug 3415 am 13.01.2027, +12 min, Trasse BT-P-1432.", None),
        ("C5b", "Die Schicht dauert 8 h 30 min, die Arbeitszeit 8h00.", None),
        ("C5b", "Arbeitszeit 9h45.", "unknownTime"),
        ("C1", "Corina Item fährt.", "otherDriver"),
        ("C1", "Herr Wenger fährt.", "otherDriver"),
        ("C5b", "Lino Bärtschi übernimmt statt Corina Item.", None),
        ("C5b", "Chiara übernimmt.", "otherDriver"),
        ("C1", "  ", "empty"),
        ("C1", "x" * 401, "tooLong"),
    ],
)
def test_checks_reject_values_that_are_not_on_the_card(
    fixtures: Fixtures, card: str, text: str, rule: str | None
) -> None:
    incident = revision(fixtures, 2).incident
    values = explain.allowed(incident, incident.cards[card])
    assert explain.check(text, values, fixtures) == rule


def test_rejected_and_missing_texts_fall_back_to_the_template(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    answer = {
        "explanations": [
            {"card": "C1", "text": "RE 3412 wendet."},
            {"card": "C5", "text": "Die Ablösung ist regelkonform."},
            {"card": "C5", "text": "Ein zweiter Text."},
            {"card": "C3", "text": "Ersatzverkehr im Takt."},
        ]
    }
    with client_for(tmp_path, RUNTIME, Stub(ok(answer)).model()) as client:
        response = post(client, request(revision(fixtures, 1)))
    found, trace = response.json()["explanations"], response.json()["trace"]
    assert [(c["card"], c["text"]) for c in found["cards"]] == [
        ("C5", "Die Ablösung ist regelkonform."),
        ("C3", "Ersatzverkehr im Takt."),
    ]
    assert [(t["step"], t["code"], t["values"].get("card")) for t in trace[1:]] == [
        ("validation", "missing", "C2"),
        ("validation", "missing", "C4"),
        ("validation", "missing", "C6"),
        ("validation", "textRejected", "C1"),
        ("validation", "checked", None),
    ]
    assert trace[4]["values"]["rule"] == "unknownTrain"


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (ok("not json"), "invalidOutput"),
        (ok(texts("C9")), "invalidOutput"),
        (FILTERED, "refused"),
    ],
)
def test_a_failed_call_returns_no_texts_and_changes_nothing(
    tmp_path: Path, fixtures: Fixtures, answer: httpx.Response, code: str
) -> None:
    body = request(revision(fixtures, 1))
    with client_for(tmp_path, RUNTIME, Stub(answer).model()) as client:
        response = post(client, body)
        state = client.post(
            "/api/uc-001/cases/A/state",
            json={k: body[k] for k in ("caseId", "mode", "fixtureVersion", "events")},
            headers=PRESENTER,
        ).json()
    assert response.status_code == 200
    found = response.json()["explanations"]
    assert (found["failure"], found["cards"]) == (code, [])
    assert response.json()["trace"] == [{"step": "model", "code": code, "values": {}}]
    assert {c["status"] for c in state["cards"]} == {"proposed"}


@pytest.mark.parametrize(
    ("with_model", "extra", "status", "code"),
    [
        (False, {}, 503, "liveUnavailable"),
        (True, {"liveCalls": 60}, 429, "sessionLimit"),
    ],
)
def test_live_refuses_without_a_model_or_over_the_session_limit(
    tmp_path: Path,
    fixtures: Fixtures,
    with_model: bool,
    extra: dict[str, Any],
    status: int,
    code: str,
) -> None:
    model = Stub().model() if with_model else None
    with client_for(tmp_path, RUNTIME, model) as client:
        response = post(client, request(revision(fixtures, 1), **extra))
    assert (response.status_code, response.json()) == (status, {"code": code})


def test_no_cards_means_no_call(tmp_path: Path, fixtures: Fixtures) -> None:
    harness = Harness(fixtures)
    with client_for(tmp_path, RUNTIME, Stub().model()) as client:
        response = post(client, request(harness))
    assert response.status_code == 200
    found = response.json()["explanations"]
    assert (found["revision"], found["run"], found["cards"]) == (0, None, [])


def test_the_prompt_carries_reasons_but_never_typed_text(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    body = request(revision(fixtures, 2))
    initial = next(e for e in body["events"] if e["kind"] == "planResult")
    initial["plan"]["choices"][0]["reason"] = "keepsStops"
    stub = Stub(ok(texts(*REVISION_1[:1], "C5b", *REVISION_1[2:])))
    typed = rejected_with(fixtures, "Corina ist heute krank")
    typed.script(ALTERNATIVE)
    stub_typed = Stub(ok(texts("C5b")))
    with client_for(tmp_path, RUNTIME, stub.model()) as client:
        assert post(client, body).status_code == 200
    with client_for(tmp_path, RUNTIME, stub_typed.model()) as client:
        assert post(client, request(typed)).status_code == 200
    _, data = prompt(stub)
    cards = {d["card"]["id"]: d for d in data}
    assert cards["C1"]["agentReason"] == "keepsStops"
    assert "agentReason" not in cards["C5b"]
    assert cards["C5b"]["replaces"] == {
        "driver": "Corina Item",
        "rejectedBecause": PRESET_TEXT,
    }
    _, typed_data = prompt(stub_typed)
    assert "krank" not in json.dumps(typed_data)
    assert all("replaces" not in d for d in typed_data)


def test_replay_plays_recorded_texts_per_card_without_a_call(
    tmp_path: Path, fixtures: Fixtures
) -> None:
    recorded = [
        {
            "case": "A",
            "branch": key,
            "step": "explain",
            "language": "de",
            "perspective": "transport",
            "run": run,
            "text": "Die Trasse bleibt.",
        }
        for key, run in (
            ("C1 OPT-3415-P1", "live-aaaaaaaaaaaa"),
            ("C5 OPT-3415-R1", "live-bbbbbbbbbbbb"),
        )
    ]
    root = root_with(tmp_path, recorded)
    harness = revision(fixtures, 1)
    with client_for(tmp_path, root, Stub().model()) as client:
        german = post(client, request(harness, mode="replay"))
        french = post(client, request(harness, mode="replay", language="fr"))
    found, trace = german.json()["explanations"], german.json()["trace"]
    assert found["run"] is None
    assert [(c["card"], c["run"]) for c in found["cards"]] == [
        ("C1", "live-aaaaaaaaaaaa"),
        ("C5", "live-bbbbbbbbbbbb"),
    ]
    missing = [t["values"]["card"] for t in trace if t["code"] == "notRecorded"]
    assert missing == ["C2", "C3", "C4", "C6"]
    assert (french.status_code, french.json()) == (404, {"code": "notRecorded"})


@pytest.mark.parametrize("mode", ["replay", "offline"])
def test_replay_and_offline_cover_every_card_of_the_script(
    tmp_path: Path, fixtures: Fixtures, mode: str
) -> None:
    """Every card at each revision, in four languages and both perspectives."""
    with client_for(tmp_path, RUNTIME, Stub().model()) as client:
        for number in (1, 2, 3):
            harness = revision(fixtures, number)
            for language in ("de", "fr", "it", "en"):
                for perspective in ("transport", "infrastructure"):
                    body = request(
                        harness, mode, language=language, perspective=perspective
                    )
                    response = post(client, body)
                    assert response.status_code == 200, (number, language)
                    found = response.json()["explanations"]
                    cards = explain.in_scope(harness.incident, perspective)  # type: ignore[arg-type]
                    assert len(found["cards"]) == len(cards) > 0, (
                        number,
                        language,
                        perspective,
                        response.json()["trace"],
                    )
