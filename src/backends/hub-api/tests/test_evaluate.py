import asyncio
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

import evaluate
from hub_api.uc001.modes import Recordings
from hub_api.uc001.vision import VisionOutput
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
