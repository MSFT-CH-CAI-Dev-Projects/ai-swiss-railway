"""Live evaluation of UC-001 on a developer machine. Not part of the image.

Runs the vision step of cases A, C and D through the app's own `/vision` route
against the azd environment's verified deployment, with the operator's
sign-in. Each result is compared with `evaluation/expected/`: verdict, IDs,
types, objects and cited fields, not confidence or regions. The table reports
whether regions are where the expected result has them, and the token use and
latency of every call. With `--record`, the last run of each case whose every
round passed becomes its Replay recording.

    uv run --locked python evaluate.py --rounds 3 --record
"""

import argparse
import asyncio
import json
import re
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from dev import UC001, local_app, local_model
from hub_api.model import Model
from hub_api.uc001.fixtures import load_fixtures
from hub_api.uc001.modes import Manifest, RecordedVision, Recordings
from hub_api.uc001.vision import SeenObservation, Unseen, VisionOutput

EXPECTED = UC001.parent / "evaluation" / "expected"
CASES = ("A", "C", "D")
LANGUAGES = ("de", "fr", "it", "en")


def summary(vision: dict[str, Any]) -> dict[str, Any]:
    """The compared fields: no confidence, no regions."""
    keys = ("id", "type", "object", "recordField", "recordValue")
    return {
        "verdict": vision["verdict"],
        "observations": [{k: o[k] for k in keys} for o in vision["observations"]],
        "cannotSee": [
            {k: u[k] for k in ("id", "item", "recordField", "recordValue")}
            for u in vision["cannotSee"] or []
        ],
    }


def expected(case: str) -> dict[str, Any]:
    path = EXPECTED / f"case-{case.lower()}.json"
    return json.loads(path.read_text(encoding="utf-8"))["vision"]


def regions_as_expected(vision: dict[str, Any], wanted: dict[str, Any]) -> bool:
    """A region wherever `hasRegion` is true, none where it is false."""
    found = vision["observations"] + (vision["cannotSee"] or [])
    items = wanted["observations"] + (wanted["cannotSee"] or [])
    if len(found) != len(items):
        return False
    return all(
        e["hasRegion"] is None or (f["region"] is not None) == e["hasRegion"]
        for f, e in zip(found, items, strict=True)
    )


def model_output(vision: dict[str, Any]) -> VisionOutput:
    """The model's answer, rebuilt from its validated result for Replay."""
    return VisionOutput(
        verdict=vision["verdict"],
        observations=[
            SeenObservation(
                type=o["type"],
                object=o["object"],
                record_field=o["recordField"],
                region=o["region"],
                confidence=o["confidence"],
            )
            for o in vision["observations"]
        ],
        cannot_see=[
            Unseen(item=u["item"], record_field=u["recordField"], region=u["region"])
            for u in vision["cannotSee"] or []
        ],
    )


@dataclass(frozen=True)
class Run:
    round: int
    case: str
    language: str
    status: int
    vision: dict[str, Any] | None
    model: dict[str, Any]
    seconds: float

    @property
    def passed(self) -> bool:
        return self.vision is not None and summary(self.vision) == summary(
            expected(self.case)
        )

    @property
    def regions(self) -> bool:
        return self.passed and regions_as_expected(self.vision, expected(self.case))  # type: ignore[arg-type]


async def evaluate(model: Model, rounds: int) -> list[Run]:
    """Round by round, A, C and D each from a clean incident."""
    version = load_fixtures(UC001).network.fixture_version
    app = local_app(presenter=True, model=model, preview=True)
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 50000))
    runs: list[Run] = []
    async with httpx.AsyncClient(
        transport=transport, base_url="http://127.0.0.1", timeout=120
    ) as client:
        for number in range(1, rounds + 1):
            language = LANGUAGES[(number - 1) % len(LANGUAGES)]
            for case in CASES:
                started = time.monotonic()
                response = await client.post(
                    f"/api/uc-001/cases/{case}/vision",
                    json={
                        "caseId": case,
                        "mode": "live",
                        "fixtureVersion": version,
                        "events": [],
                        "language": language,
                        "perspective": "infrastructure",
                        "liveCalls": len(runs),
                    },
                )
                body = response.json() if response.status_code == 200 else {}
                vision = body.get("vision")
                step = next(
                    (t for t in body.get("trace", []) if t["step"] == "model"), {}
                )
                runs.append(
                    Run(
                        round=number,
                        case=case,
                        language=language,
                        status=response.status_code,
                        vision=vision if vision and not vision["failure"] else None,
                        model={"code": step.get("code"), **step.get("values", {})},
                        seconds=time.monotonic() - started,
                    )
                )
    return runs


def table(runs: list[Run]) -> str:
    header = (
        "| Round | Case | Language | Result | Verdict | IDs | Regions as expected "
        "| Input tokens | Output tokens | Model call |"
    )
    rows = [header, "|" + " --- |" * 10]
    for r in runs:
        v = r.vision or {}
        ids = [x["id"] for x in v.get("observations", []) + (v.get("cannotSee") or [])]
        result = "pass" if r.passed else f"differs ({r.status} {r.model.get('code')})"
        cells = [
            r.round,
            r.case,
            r.language,
            result,
            v.get("verdict", "–"),
            ", ".join(ids) or "–",
            "yes" if r.regions else "no",
            r.model.get("inputTokens", "–"),
            r.model.get("outputTokens", "–"),
            f"{r.model.get('durationMs', 0) / 1000:.1f} s",
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    done = [r for r in runs if "durationMs" in r.model]
    if done:
        seconds = [r.model["durationMs"] / 1000 for r in done]
        tokens_in = statistics.mean(r.model["inputTokens"] for r in done)
        tokens_out = statistics.mean(r.model["outputTokens"] for r in done)
        rows.append("")
        rows.append(
            f"Passed {sum(r.passed for r in runs)} of {len(runs)}. Model call: "
            f"first {seconds[0]:.1f} s, median {statistics.median(seconds):.1f} s, "
            f"max {max(seconds):.1f} s. Mean tokens per call: {tokens_in:.0f} in, "
            f"{tokens_out:.0f} out."
        )
    for r in runs:
        if not r.passed and r.vision:
            found = json.dumps(summary(r.vision))
            wanted = json.dumps(summary(expected(r.case)))
            rows.append("")
            rows.append(f"Round {r.round}, case {r.case}: {found} instead of {wanted}")
    return "\n".join(rows)


def record(runs: list[Run], root: Path) -> list[str]:
    """Replace the Replay recording of each case whose every round passed."""
    path = root / "replay" / "manifest.json"
    manifest = Manifest.model_validate_json(path.read_text(encoding="utf-8"))
    recorded: dict[str, RecordedVision] = {}
    for case in CASES:
        mine = [r for r in runs if r.case == case]
        if mine and all(r.passed for r in mine):
            last = next((r for r in reversed(mine) if r.regions), mine[-1]).vision
            recorded[case] = RecordedVision(
                case=case,  # type: ignore[arg-type]
                branch="scenario",
                step="vision",
                run=last["run"],  # type: ignore[index]
                output=model_output(last),  # type: ignore[arg-type]
            )
    kept = [
        r
        for r in manifest.runs
        if not (r.case in recorded and (r.branch, r.step) == ("scenario", "vision"))
    ]
    runs_out = sorted(
        kept + list(recorded.values()), key=lambda r: (r.case, r.branch, r.step)
    )
    updated = Manifest(fixture_version=manifest.fixture_version, runs=runs_out)
    text = json.dumps(updated.model_dump(mode="json", by_alias=True), indent=2)
    # Keep regions on one line, as in the Offline file.
    text = re.sub(
        r"\[\s*(-?\d+(?:,\s*-?\d+)*)\s*\]",
        lambda m: "[" + ", ".join(n.strip() for n in m.group(1).split(",")) + "]",
        text,
    )
    path.write_text(text + "\n", encoding="utf-8")
    Recordings(root, manifest.fixture_version)
    return sorted(recorded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--rounds", type=int, default=3, choices=range(1, 6))
    parser.add_argument(
        "--record",
        action="store_true",
        help="write the last run of each fully passing case to the Replay manifest",
    )
    arguments = parser.parse_args()
    model = local_model()
    if model is None:
        raise SystemExit("Live is off: the model binding could not be verified.")
    results = asyncio.run(evaluate(model, arguments.rounds))
    print(table(results))
    if arguments.record:
        print(f"\nRecorded for Replay: {', '.join(record(results, UC001)) or 'none'}")
    raise SystemExit(0 if all(r.passed for r in results) else 1)
