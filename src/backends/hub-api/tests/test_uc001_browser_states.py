"""Real reducer states that the frontend's browser tests replay.

The browser tests mock the UC-001 API with these responses, so the screens are
tested against what the backend actually returns. Regenerate the file after a
contract change with `UPDATE_BROWSER_STATES=1 uv run --locked pytest
tests/test_uc001_browser_states.py`.
"""

import json
import os
from pathlib import Path
from typing import Any

import pytest

from hub_api.uc001.fixtures import Fixtures, load_fixtures
from hub_api.uc001.sheet import case_sheet
from tests.test_uc001_incident import RUNTIME, Harness, vision

FILE = (
    Path(__file__).resolve().parents[3]
    / "frontends"
    / "hub"
    / "tests"
    / "browser"
    / "uc-001-states.json"
)
VERSION = "uc-001-fixtures-1"


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME)


def _record(harness: Harness) -> dict[str, Any]:
    state = harness.incident.state(VERSION).model_dump(mode="json", by_alias=True)
    # The screens read only the comparison; the full rule-only plan would double the file.
    if state["ruleOnly"]:
        del state["ruleOnly"]["plan"]
    return {
        "events": [
            e.model_dump(mode="json", by_alias=True, exclude_none=True)
            for e in harness.events
        ],
        "state": state,
    }


def _vision_response(case: str) -> dict[str, Any]:
    return {
        "vision": vision(case),
        "trace": [
            {"step": "replay", "code": "recorded", "values": {}},
            {"step": "validation", "code": "passed", "values": {}},
        ],
    }


def _as_frontend(
    h: Harness, sheet: dict[str, Any], kind: str, target: str
) -> dict[str, Any]:
    """The step the frontend logs for an allowed action, timed like log.ts does."""
    state = h.incident.state(VERSION).model_dump(mode="json", by_alias=True)
    role = None
    if kind != "planResult":
        action = next(
            a for a in state["actions"] if a["kind"] == kind and a["target"] == target
        )
        role = action["role"]
    floor = state["clock"] or sheet["start"]
    at = next(
        (
            s["at"]
            for s in sheet["steps"]
            if (s["kind"], s["role"], s["target"]) == (kind, role, target)
            and s["at"] >= floor
        ),
        floor,
    )
    return {"kind": kind, "at": at, "role": role, "target": target}


def browser_states(fx: Fixtures) -> dict[str, Any]:
    """The walks of case A in both views, the scripted approvals, C and D."""
    sheets = {
        case: case_sheet(fx, fx.cases[case], True).model_dump(
            mode="json", by_alias=True
        )
        for case in ("A", "C", "D")
    }
    walk: dict[str, Any] = {}
    a = Harness(fx, "A")
    alert = fx.cases["A"].alert.alert_id
    walk["start"] = _record(a)
    for name, step in [
        ("vision", {"kind": "visionResult", "at": "2027-01-13T13:57", "target": alert}),
        ("contactedFoFb1", {"kind": "markContacted", "at": "2027-01-13T14:02",
                            "role": "onCallCoordinator", "target": "FO-FB-1"}),
        ("contactedFlBr1", {"kind": "markContacted", "at": "2027-01-13T14:02",
                            "role": "onCallCoordinator", "target": "FL-BR-1"}),
        ("closed", {"kind": "closeSegment", "at": "2027-01-13T14:05",
                    "role": "trainController", "target": "CL-0113-01"}),
        ("package1", {"kind": "approvePackage", "at": "2027-01-13T14:10",
                      "role": "trainController", "target": "PKG-0117-1"}),
        ("fieldReport", {"kind": "enterFieldReport", "at": "2027-01-13T14:41",
                         "role": "onCallCoordinator", "target": "FR-0113-01"}),
        ("package2", {"kind": "approvePackage", "at": "2027-01-13T14:50",
                      "role": "trainController", "target": "PKG-0117-2"}),
    ]:  # fmt: skip
        a.run(step)
        walk[name] = _record(a)

    # The Transport view from the closure on, accepting C5 instead of rejecting it.
    transport: dict[str, Any] = {}
    t = Harness(fx, "A")
    for event in walk["closed"]["events"]:
        t.run(
            {k: v for k, v in event.items() if k not in ("seq", "revision", "vision")}
        )
    for name, kind, target in [
        ("plan", "planResult", "initial"),
        ("acceptC2", "accept", "C2"),
        ("signedOffB3412", "signOff", "B-3412"),
        ("confirmedRE3490", "confirm", "RE 3490"),
        ("acceptC1", "accept", "C1"),
        ("acceptC5", "accept", "C5"),
        ("signedOffB3415", "signOff", "B-3415"),
        ("acceptC3", "accept", "C3"),
        ("signedOffBUS", "signOff", "B-BUS"),
    ]:
        t.run(_as_frontend(t, sheets["A"], kind, target))
        transport[name] = _record(t)

    scripted: dict[str, Any] = {}
    b = Harness(fx, "A")
    for name, until in [
        ("signedOff", {"kind": "signOff", "target": "B-3412"}),
        ("confirmed", {"kind": "confirm", "target": "RE 3490"}),
        ("bayReady", {"kind": "enterFieldReport"}),
        ("bayAssigned", {"kind": "assignBay"}),
        ("package2Train", {"kind": "approvePackage", "role": "trainController"}),
        ("end", None),
    ]:
        b.script(until)
        scripted[name] = _record(b)

    others: dict[str, Any] = {}
    for case, at in (("C", "2027-01-18T02:14"), ("D", "2027-01-20T10:23")):
        h = Harness(fx, case)
        others[f"{case}start"] = _record(h)
        h.run({"kind": "visionResult", "at": at, "target": h.case.alert.alert_id})
        others[f"{case}vision"] = _record(h)

    return {
        "note": "Generated by src/backends/hub-api/tests/test_uc001_browser_states.py. "
        "States leave out ruleOnly.plan, which the screens don't read.",
        "sheets": sheets,
        "vision": {case: _vision_response(case) for case in ("A", "C", "D")},
        "walk": walk,
        "transport": transport,
        "scripted": scripted,
        "others": others,
    }


def _dump(data: dict[str, Any]) -> str:
    """One state per line keeps the generated file small and its diffs readable."""

    def compact(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    lines = ["{"]
    for i, (section, value) in enumerate(data.items()):
        end = "," if i < len(data) - 1 else ""
        if not isinstance(value, dict):
            lines.append(f" {compact(section)}: {compact(value)}{end}")
            continue
        lines.append(f" {compact(section)}: {{")
        for j, (key, item) in enumerate(value.items()):
            lines.append(
                f"  {compact(key)}: {compact(item)}"
                + ("," if j < len(value) - 1 else "")
            )
        lines.append(f" }}{end}")
    return "\n".join([*lines, "}"]) + "\n"


def test_browser_states_match_the_reducer(fixtures: Fixtures) -> None:
    text = _dump(browser_states(fixtures))
    if os.getenv("UPDATE_BROWSER_STATES") == "1":
        FILE.write_text(text, encoding="utf-8")
    assert FILE.read_text(encoding="utf-8") == text, (
        "Regenerate with UPDATE_BROWSER_STATES=1."
    )
