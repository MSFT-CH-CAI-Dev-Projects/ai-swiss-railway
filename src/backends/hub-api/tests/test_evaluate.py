import asyncio
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

import evaluate
from hub_api.uc001.modes import Recordings
from hub_api.uc001.vision import VisionOutput, cited_fields
from tests.model_stub import Stub, ok
from tests.test_uc001_incident import RUNTIME
from tests.test_uc001_vision import OFFLINE, VERSION

A_WITH_REGIONS = OFFLINE["A"]


def without_regions(output: dict[str, Any]) -> dict[str, Any]:
    found = json.loads(json.dumps(output))
    for item in found["observations"] + found["cannot_see"]:
        item["region"] = None
    return found


def runtime(tmp_path: Path, runs: list[dict[str, Any]]) -> Path:
    root = tmp_path / "runtime"
    shutil.copytree(RUNTIME, root)
    manifest = {"fixtureVersion": VERSION, "runs": runs}
    (root / "replay" / "manifest.json").write_text(json.dumps(manifest))
    return root


def run(*answers: dict[str, Any], rounds: int) -> list[evaluate.Run]:
    stub = Stub(*(ok(a) for a in answers))
    return asyncio.run(evaluate.evaluate(stub.model(), rounds))


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)


def test_passing_rounds_are_recorded_preferring_expected_regions(
    tmp_path: Path,
) -> None:
    c, d = OFFLINE["C"], OFFLINE["D"]
    runs = run(A_WITH_REGIONS, c, d, without_regions(A_WITH_REGIONS), c, d, rounds=2)
    assert [(r.case, r.language, r.passed) for r in runs] == [
        ("A", "de", True),
        ("C", "de", True),
        ("D", "de", True),
        ("A", "fr", True),
        ("C", "fr", True),
        ("D", "fr", True),
    ]
    assert [r.regions for r in runs if r.case == "A"] == [True, False]
    root = runtime(tmp_path, [])
    assert evaluate.record(runs, root) == ["A", "C", "D"]
    replay = Recordings(root, VERSION).recorded_vision("A")
    assert replay is not None and replay.run == runs[0].vision["run"]  # type: ignore[index]
    assert replay.output == VisionOutput.model_validate(A_WITH_REGIONS)
    assert "Passed 6 of 6." in evaluate.table(runs)


def test_a_case_with_a_differing_round_keeps_its_recording(tmp_path: Path) -> None:
    old = {
        "case": "A",
        "branch": "scenario",
        "step": "vision",
        "run": "live-old",
        "output": A_WITH_REGIONS,
    }
    c, d = OFFLINE["C"], OFFLINE["D"]
    runs = run(A_WITH_REGIONS, c, d, d, c, d, rounds=2)
    assert [r.passed for r in runs if r.case == "A"] == [True, False]
    root = runtime(tmp_path, [old])
    assert evaluate.record(runs, root) == ["C", "D"]
    recordings = Recordings(root, VERSION)
    assert recordings.recorded_vision("A").run == "live-old"  # type: ignore[union-attr]
    assert recordings.recorded_vision("C") is not None
    report = evaluate.table(runs)
    assert "| 2 | A | fr | differs (200 answered) | noDiscrepancyVisible |" in report
    assert "Round 2, case A:" in report


def test_plan_rounds_play_the_script_and_record_both_model_steps(
    tmp_path: Path,
) -> None:
    from tests.test_uc001_plan import RULE_ONLY

    corina = {"kind": "excludeDriver", "driver": "corina-item", "path": None}
    nobody = {"kind": "none", "driver": None, "path": None}
    stub = Stub(
        *(
            ok(a)
            for a in ({"choices": RULE_ONLY}, corina, {"choices": RULE_ONLY}, nobody)
        )
    )
    runs = asyncio.run(evaluate.evaluate_plan(stub.model(), 2))
    assert [(r.round, r.step, r.passed) for r in runs] == [
        (1, "initial", True),
        (1, "rejectC5", True),
        (1, "askC4", True),
        (2, "initial", True),
        (2, "rejectC5", False),
        (2, "askC4", True),
    ]
    assert len(stub.requests) == 4
    assert runs[2].plan["run"] == "solver"  # type: ignore[index]
    root = runtime(tmp_path, [])
    assert evaluate.record_plan(runs, root) == ["A scenario plan"]
    recorded = Recordings(root, VERSION).recorded_plan("A")
    assert recorded is not None and recorded.run == runs[3].plan["run"]  # type: ignore[index]
    assert [c.option for c in recorded.output.choices] == [
        c["option"] for c in RULE_ONLY
    ]
    report = evaluate.plan_table(runs)
    assert "Passed 5 of 6." in report and "Round 2, rejectC5:" in report


def test_explain_rounds_ask_every_revision_and_record_each_card(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def answer(request: Any) -> Any:
        schema = json.loads(request.content)["response_format"]["json_schema"]
        cards = schema["schema"]["$defs"]["CardText"]["properties"]["card"]["enum"]
        return ok({"explanations": [{"card": c, "text": "Text."} for c in cards]})

    monkeypatch.setattr(evaluate, "PAUSE_SECONDS", 0)
    stub = Stub(*[answer] * 24)
    runs = asyncio.run(evaluate.evaluate_explain(stub.model(), 1))
    assert len(stub.requests) == 24 and all(r.passed for r in runs)
    assert [(r.revision, r.language, r.perspective) for r in runs[:2]] == [
        (1, "de", "transport"),
        (1, "de", "infrastructure"),
    ]
    assert sorted(runs[-2].keys) == ["C1", "C2", "C3", "C4b", "C5b", "C6b"]
    assert sorted(runs[-1].keys) == ["C1", "C2", "C4b"]
    root = runtime(tmp_path, [])
    assert evaluate.record_explain(runs, root) == ["52 texts"]
    recordings = Recordings(root, VERSION)
    found = recordings.recorded_explanation("A", "C4b OPT-47612-P2", "it", "transport")
    assert found is not None and found.text == "Text."
    assert "Passed 24 of 24." in evaluate.explain_table(runs)
    failed = {"explanations": {"failure": "unavailable", "cards": []}, "trace": []}
    only = evaluate.ExplainRun(**{**runs[0].__dict__, **failed})
    assert not only.passed and only.rejected == ["unavailable"]
    assert evaluate.record_explain([only], runtime(tmp_path / "b", [])) == []


def test_image_set_counts_the_model_next_to_the_device() -> None:
    from hub_api.uc001.image_set import load_image_set

    def truthful(still: Any) -> dict[str, Any]:
        truth = still.ground_truth
        seen = truth.expected_verdict == "discrepancies"
        return {
            "verdict": truth.expected_verdict,
            "observations": [
                {"type": o.type, "object": o.object, "record_field": None}
                | {"region": o.region, "confidence": "high"}
                for o in truth.objects
                if seen
            ],
            "cannot_see": [
                {"item": h.item, "record_field": None, "region": h.region}
                for h in truth.hidden
            ],
        }

    rock = {"type": "objectInClearance", "object": "rock", "record_field": None}
    deviations = {
        "IS-02": ok(
            {
                "verdict": "discrepancies",
                "observations": [rock | {"region": None, "confidence": "low"}],
                "cannot_see": [],
            }
        ),
        "IS-03": ok({"verdict": "cannotTell", "observations": [], "cannot_see": []}),
        "IS-07": ok(
            {"verdict": "noDiscrepancyVisible", "observations": [], "cannot_see": []}
        ),
        "IS-10": ok(None, refusal="No."),
    }
    stills = load_image_set(evaluate.IMAGE_SET).stills
    stub = Stub(*(deviations.get(s.id) or ok(truthful(s)) for s in stills))
    runs = asyncio.run(evaluate.evaluate_image_set(stub.model()))

    assert len(stub.requests) == 20
    for body, still in zip(stub.bodies(), stills, strict=True):
        record, image = body["messages"][1]["content"]
        sent = json.loads(record["text"].split("\n", 1)[1])
        assert sent == cited_fields(still.record.model_dump(mode="json", by_alias=True))
        assert image["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert [r.answer for r in runs[:3]] == ["obstruction", "obstruction", "cannot tell"]
    assert runs[9].answer == "failed (refused)" and runs[9].truth == "cannot be judged"
    assert all(r.vision["run"].startswith("live-") for r in runs)
    assert evaluate.image_set_counts(runs) == {
        "model": {"falseAlarms": 1, "missed": 1, "cannotTell": 3, "failed": 1},
        "device": {"falseAlarms": 4, "missed": 2, "cannotTell": 0, "failed": 0},
    }
    report = evaluate.image_set_table(runs)
    assert "| IS-07 | day | wet snow | obstruction | clear | clear |" in report
    assert (
        "| Model | 1 | 1 | 3 | 1 |" in report and "| Device | 4 | 2 | – | – |" in report
    )
    assert "9 with an obstruction, 8 without, 3 that can't be judged" in report
    assert "Verdict as expected on 17 of 20." in report
    assert (
        "- IS-01: truth objectInClearance rock [462, 425, 80, 60]; hidden nothing. "
        "Model objectInClearance rock [462, 425, 80, 60]; cannot see nothing."
    ) in report
