import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from hub_api.uc001.events import Envelope, Event
from hub_api.uc001.fixtures import Fixtures, ScriptStep, load_fixtures
from hub_api.uc001.incident import Incident, Rejected, plan_check, replay
from hub_api.uc001.planning import Note, Planner

ROOT = Path(__file__).resolve().parents[4]
RUNTIME = ROOT / "data" / "synthetic" / "uc-001" / "runtime"
EXPECTED = ROOT / "data" / "synthetic" / "uc-001" / "evaluation" / "expected"
SHARED_ROOT = ROOT / "data" / "synthetic" / "shared"
SHARED = SHARED_ROOT / "events-0117.json"
MODE = "replay"


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


APPROVALS = read(EXPECTED / "approval-tests.json")["tests"]


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def vision(case: str) -> dict:
    """The expected vision result as a validated vision event payload."""
    expected = read(EXPECTED / f"case-{case.lower()}.json")["vision"]

    def region(item: dict) -> list[int] | None:
        return [100, 100, 400, 300] if item["hasRegion"] else None

    return {
        "verdict": expected["verdict"],
        "observations": [
            {
                **{k: o[k] for k in ("id", "type", "object", "confidence")},
                "recordField": o["recordField"],
                "recordValue": o["recordValue"],
                "region": region(o),
            }
            for o in expected["observations"]
        ],
        "cannotSee": None
        if expected["cannotSee"] is None
        else [
            {
                "id": u["id"],
                "item": u["item"],
                "recordField": u["recordField"],
                "recordValue": u["recordValue"],
                "region": region(u),
            }
            for u in expected["cannotSee"]
        ],
        "failure": None,
        "mode": MODE,
        "run": "test-run",
        "language": "de",
        "perspective": "infrastructure",
    }


class Harness:
    """Turns script steps into events with the current revisions."""

    def __init__(self, fixtures: Fixtures, case: str = "A") -> None:
        self.fx = fixtures
        self.case = fixtures.cases[case]
        self.incident = Incident(fixtures, self.case, MODE)
        self.events: list[Event] = []
        self.requests: list[Event] = []
        self.position = 0

    def event(self, step: dict, stale: bool = False) -> Event:
        incident = self.incident
        kind = step["kind"]
        data: dict[str, Any] = {
            "seq": incident.applied + 1,
            "kind": kind,
            "at": step["at"],
            "role": step.get("role"),
            "target": step.get("target"),
        }
        revision = incident.revision
        if kind == "approvePackage":
            draft = incident.book.draft if incident.book else None
            revision = draft.revision if draft else 0
        if kind in {
            "accept",
            "reject",
            "askAlternative",
            "signOff",
            "confirm",
            "approvePlan",
            "approvePackage",
            "planResult",
        }:
            data["revision"] = revision - 1 if stale else revision
        if kind == "reject":
            data["reason"] = step.get("reason")
        if kind == "assignBay" and step.get("bay"):
            data["bay"] = step["bay"]
        if kind == "visionResult":
            data["vision"] = vision(self.case.id)
        if kind == "planResult":
            data["plan"] = self.plan(step)
        return Event.model_validate(data)

    def plan(self, step: dict) -> dict:
        at = datetime.fromisoformat(step["at"])
        if step["target"] == "initial":
            assert self.case.presets and self.case.script
            planner = Planner(
                self.fx, self.case.presets.closure, self.case.script.conflict_window
            )
            plan = planner.rule_only_plan(at)
            choices = []
            for conflict in plan.conflicts:
                mine = [c for c in plan.cards if c.conflict == conflict.train]
                option = next(c.option for c in mine if c.train)
                reliefs = [c.duty.option for c in mine if c.duty and c.duty.option]
                choices.append(
                    {
                        "conflict": conflict.train,
                        "option": option,
                        "reliefOrder": reliefs,
                    }
                )
            return {"request": "initial", "choices": choices, "mode": MODE, "run": "r1"}
        request = self.requests[-1]
        expected = read(EXPECTED / "case-a.json")["alternativeAfterRejection"]
        constraint = expected["constraint"] if request.kind == "reject" else None
        return {
            "request": "alternative",
            "answers": request.seq,
            "constraint": constraint,
            "mode": MODE,
            "run": "r1",
        }

    def run(self, step: dict, stale: bool = False) -> None:
        event = self.event(step, stale)
        self.incident.apply(event, MODE)
        self.events.append(event)
        if event.kind in ("reject", "askAlternative"):
            self.requests.append(event)

    def script(self, until: dict | None = None) -> None:
        """Run the next script steps, through the first that matches `until`."""
        assert self.case.script
        steps = self.case.script.steps
        while self.position < len(steps):
            step = steps[self.position]
            self.position += 1
            if step.kind != "start":
                self.run(_step(step))
            if until and matches(until, step):
                return
        assert until is None, f"No script step matches {until}"


def _step(step: ScriptStep) -> dict:
    return step.model_dump(mode="json", by_alias=True)


def matches(matcher: dict, step: ScriptStep | dict) -> bool:
    data = _step(step) if isinstance(step, ScriptStep) else step
    return all(data.get(k) == v for k, v in matcher.items())


def snapshot(incident: Incident) -> dict:
    state = incident.state("test").model_dump(mode="json", by_alias=True)
    return {
        "bundles": {b["id"]: b["status"] for b in state["bundles"]},
        "cards": {c["id"]: c["status"] for c in state["cards"]},
        "plan": state["plan"]["status"] if state["plan"] else None,
        "confirmations": state["confirmations"],
        "approvedPackages": [p["packageId"] for p in state["packages"]["approved"]],
    }


def assert_checkpoint(checkpoint: dict, incident: Incident) -> None:
    actual = snapshot(incident)
    label = checkpoint["after"]
    assert actual["bundles"] == checkpoint["bundles"], label
    for card, status in checkpoint["cards"].items():
        assert actual["cards"][card] == status, (label, card)
    assert actual["plan"] == checkpoint["plan"], label
    assert actual["confirmations"] == checkpoint["confirmations"], label
    assert actual["approvedPackages"] == checkpoint["approvedPackages"], label


@pytest.mark.parametrize(
    "test", [t for t in APPROVALS if t["checkpoints"]], ids=lambda t: t["id"]
)
def test_approval_checkpoints(fixtures: Fixtures, test: dict) -> None:
    harness = Harness(fixtures)
    checkpoints = list(test["checkpoints"])
    assert harness.case.script
    steps = [_step(s) for s in harness.case.script.steps if s.kind != "start"]
    through = test["throughScriptStep"]
    if through:
        steps = steps[: next(i for i, s in enumerate(steps) if matches(through, s)) + 1]
    for step in [*steps, *test["steps"]]:
        harness.run(step)
        while checkpoints and matches(checkpoints[0]["after"], step):
            assert_checkpoint(checkpoints.pop(0), harness.incident)
    assert not checkpoints, f"Unmatched checkpoints: {checkpoints}"


@pytest.mark.parametrize(
    "rejected",
    [r for t in APPROVALS for r in t["rejectedEvents"]],
    ids=lambda r: f"{r['event']['kind']}-{r['rejection']}",
)
def test_gates_reject_events_and_change_nothing(
    fixtures: Fixtures, rejected: dict
) -> None:
    harness = Harness(fixtures)
    harness.script(until=rejected["afterScriptStep"])
    before = harness.incident.state("test")
    event = harness.event(rejected["event"], stale=rejected["staleRevision"])
    with pytest.raises(Rejected) as caught:
        harness.incident.apply(event, MODE)
    assert caught.value.code == rejected["rejection"]
    assert harness.incident.state("test") == before


def test_script_beats_follow_the_incident(fixtures: Fixtures) -> None:
    """After each step the incident is in that step's beat, or the next one when
    the step completes its beat (plan approval ends the approval beat)."""
    harness = Harness(fixtures)
    assert harness.case.script
    steps = harness.case.script.steps
    for step, following in zip(steps, [*steps[1:], steps[-1]], strict=True):
        if step.kind != "start":
            harness.run(_step(step))
        assert harness.incident.beat() in {step.beat, following.beat}, _step(step)
    assert harness.incident.beat() == "after"


def test_case_a_ends_as_in_the_worked_example(fixtures: Fixtures) -> None:
    harness = Harness(fixtures)
    harness.script()
    final = read(EXPECTED / "case-a.json")["finalState"]
    state = harness.incident.state("test")
    assert {b.id: b.status for b in state.bundles} == final["bundles"]
    assert state.plan and state.plan.status == final["plan"]
    open_duties = [
        c.id
        for c in state.cards
        if c.status == "proposed" and c.duty and c.duty.status == "openNoValidRelief"
    ]
    assert open_duties == final["openDuties"]
    assert state.held_paths == final["heldPaths"]
    paths = {p.id for p in fixtures.timetable.free_paths}
    assert [c for c in state.confirmations if c in paths] == final["confirmedPaths"]
    assert [c for c in state.confirmations if c not in paths] == final[
        "confirmedExtraTrains"
    ]
    assert [p.package_id for p in state.packages.approved] == final["approvedPackages"]
    assert state.packages.draft is None
    assert state.rule_only and state.rule_only.reorders == 0


def test_approved_packages_equal_the_shared_golden_payloads(
    fixtures: Fixtures,
) -> None:
    test = next(t for t in APPROVALS if t["id"] == "package-0117-3")
    harness = Harness(fixtures)
    harness.script()
    for step in test["steps"]:
        harness.run(step)
    golden = read(SHARED)["packages"]
    state = harness.incident.state("test").model_dump(mode="json", by_alias=True)
    assert state["packages"]["approved"] == golden


def test_package_approval_needs_the_current_draft(fixtures: Fixtures) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "assignBay"})
    draft = harness.incident.book.draft if harness.incident.book else None
    assert draft and draft.package_id == "PKG-0117-2"
    assert draft.required == ["trainController", "replacementBusDispatcher"]
    assert draft.changed_fields == ["cause", "causeStatus", "causeBasis", "replacement"]
    step = {
        "at": "2027-01-13T14:50",
        "kind": "approvePackage",
        "role": "trainController",
        "target": "PKG-0117-2",
    }
    with pytest.raises(Rejected) as caught:
        harness.incident.apply(harness.event(step, stale=True), MODE)
    assert caught.value.code == "outdatedRevision"


def test_alternative_after_ask_releases_the_old_hold_on_confirmation(
    fixtures: Fixtures,
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "planResult", "at": "2027-01-13T14:15"})
    state = harness.incident.state("test")
    cards = {c.id: c for c in state.cards}
    assert (cards["C4"].status, cards["C6"].status) == ("replaced", "replaced")
    assert cards["C4b"].train and cards["C4b"].train.path == "BT-G-1752"
    assert cards["C6b"].duty and cards["C6b"].duty.driver == "livia-rossi"
    assert state.held_paths == ["BT-G-1638", "BT-G-1752"]
    harness.script(until={"kind": "confirm", "target": "BT-G-1752"})
    expected = read(EXPECTED / "case-b.json")["afterConfirmation"]
    state = harness.incident.state("test")
    assert state.released_holds == expected["releasedHolds"]
    assert expected["confirm"] in state.confirmations


def test_case_c_has_no_crew_for_track_clearance_and_no_cards(
    fixtures: Fixtures,
) -> None:
    harness = Harness(fixtures, "C")
    alert = harness.case.alert.alert_id
    harness.run({"at": "2027-01-18T02:14", "kind": "visionResult", "target": alert})
    expected = read(EXPECTED / "case-c.json")
    state = harness.incident.state("test").model_dump(mode="json", by_alias=True)
    assert state["fallback"] == expected["fallback"]
    assert state["crews"] == expected["crews"]
    assert state["cards"] == expected["cards"]
    assert [a["kind"] for a in state["actions"]] == []


def test_plan_check_rejects_a_driver_used_twice(
    fixtures: Fixtures, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "accept", "target": "C1", "at": "2027-01-13T14:09"})
    incident = harness.incident
    assert incident.bundle_status("B-3412") == "runnable"
    original = Planner.alternative

    def chiara_too(self: Planner, *args: Any, **kwargs: Any) -> Any:
        alternative = original(self, *args, **kwargs)
        card = alternative.cards[0]
        assert card.duty
        duty = card.duty.model_copy(update={"driver": "chiara-moretti"})
        return alternative.model_copy(
            update={"cards": [card.model_copy(update={"duty": duty})]}
        )

    monkeypatch.setattr(Planner, "alternative", chiara_too)
    harness.script(until={"kind": "accept", "target": "C1", "at": "2027-01-13T14:13"})
    failures = incident.failures["B-3415"]
    assert [(f.code, f.value) for f in failures] == [
        ("driverUsedTwice", "chiara-moretti")
    ]
    assert incident.bundle_status("B-3415") == "accepted"
    assert incident.bundle_status("B-3412") == "accepted"
    assert "RE 3490" not in incident.confirmed
    with pytest.raises(Rejected) as caught:
        harness.run(
            {
                "at": "2027-01-13T14:13",
                "kind": "signOff",
                "role": "resourceDispatcher",
                "target": "B-3415",
            }
        )
    assert caught.value.code == "planCheckFailed"
    harness.run(
        {
            "at": "2027-01-13T14:14",
            "kind": "reject",
            "role": "resourceDispatcher",
            "target": "C5b",
            "reason": None,
        }
    )
    assert incident.failures["B-3412"] == []
    assert incident.bundle_status("B-3412") == "checked"
    harness.run(
        {
            "at": "2027-01-13T14:14",
            "kind": "signOff",
            "role": incident.owners["B-3412"],
            "target": "B-3412",
        }
    )
    assert incident.bundle_status("B-3412") == "signedOff"


AFTER_APPROVAL = {"kind": "approvePlan", "role": "freightDispatcher"}


def test_a_late_replacement_after_plan_approval_recovers(fixtures: Fixtures) -> None:
    """Once C1's takeover has passed, only the cancellation is left, and
    accepting it late keeps the other bundles runnable."""
    harness = Harness(fixtures)
    harness.script(until=AFTER_APPROVAL)
    incident = harness.incident
    dispatcher = "resourceDispatcher"
    harness.run(
        {
            "at": "2027-01-13T14:25",
            "kind": "reject",
            "role": dispatcher,
            "target": "C5b",
            "reason": None,
        }
    )
    harness.run(
        {"at": "2027-01-13T14:26", "kind": "planResult", "target": "alternative"}
    )
    assert incident.notes[-1] == Note(
        conflict="RE 3415", code="noFurtherAlternative", value="C5b"
    )
    harness.run(
        {
            "at": "2027-01-13T14:27",
            "kind": "askAlternative",
            "role": dispatcher,
            "target": "C1",
        }
    )
    harness.run(
        {"at": "2027-01-13T14:27", "kind": "planResult", "target": "alternative"}
    )
    c1b = incident.cards["C1b"]
    assert c1b.train
    assert (c1b.option, c1b.train.kind) == ("OPT-3415-P2", "cancel")
    assert incident.members["B-3415"] == ["C1b"]
    harness.run(
        {
            "at": "2027-01-13T14:50",
            "kind": "accept",
            "role": dispatcher,
            "target": "C1b",
        }
    )
    assert {b: incident.bundle_status(b) for b in incident.members} == {
        "B-3415": "checked",
        "B-3412": "runnable",
        "B-BUS": "runnable",
        "B-47612": "runnable",
    }
    assert incident.confirmed == ["RE 3490", "BT-G-1752"]
    harness.run(
        {
            "at": "2027-01-13T14:51",
            "kind": "signOff",
            "role": dispatcher,
            "target": "B-3415",
        }
    )
    assert "BT-P-1432" in incident.released
    for role in sorted(set(incident.owners.values())):
        harness.run({"at": "2027-01-13T14:52", "kind": "approvePlan", "role": role})
    assert incident.beat() == "after"


def test_rejected_drivers_stay_excluded_for_the_conflict(fixtures: Fixtures) -> None:
    harness = Harness(fixtures)
    harness.script(until=AFTER_APPROVAL)
    harness.run(
        {
            "at": "2027-01-13T14:20",
            "kind": "askAlternative",
            "role": "resourceDispatcher",
            "target": "C5b",
        }
    )
    harness.run(
        {"at": "2027-01-13T14:20", "kind": "planResult", "target": "alternative"}
    )
    duty = harness.incident.cards["C5c"].duty
    assert duty and duty.status == "openNoValidRelief"
    shown = [d.driver for d in duty.not_proposed]
    assert "corina-item" not in shown
    assert "lino-baertschi" not in shown


def test_plan_check_flags_paths_used_twice_and_late_cards(
    fixtures: Fixtures,
) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "planResult", "target": "initial"})
    cards = harness.incident.current()
    c1 = next(c for c in cards if c.id == "C1")
    assert c1.train
    twin = c1.model_copy(update={"id": "C9", "conflict": "RE 3412"})
    late = datetime(2027, 1, 13, 14, 40)
    failures = plan_check([c1, twin], {"C1": late, "C9": late})
    assert {(f.code, tuple(f.cards)) for f in failures} == {
        ("pathUsedTwice", ("C1", "C9")),
        ("tooLate", ("C1",)),
        ("tooLate", ("C9",)),
    }
    in_time = {"C1": datetime(2027, 1, 13, 14, 10), "C9": late}
    failures = plan_check([c1, twin], in_time)
    assert {(f.code, tuple(f.cards)) for f in failures} == {
        ("pathUsedTwice", ("C1", "C9")),
        ("tooLate", ("C9",)),
    }


def test_replay_rejects_the_first_disallowed_event(fixtures: Fixtures) -> None:
    harness = Harness(fixtures)
    harness.script(until={"kind": "closeSegment"})
    log = [e.model_dump(mode="json", by_alias=True) for e in harness.events]
    envelope = {"caseId": "A", "mode": MODE, "fixtureVersion": "x", "events": log}
    assert replay(fixtures, Envelope.model_validate(envelope)).closure
    log.append({**log[-1], "seq": len(log) + 1})
    with pytest.raises(Rejected) as caught:
        replay(fixtures, Envelope.model_validate({**envelope, "events": log}))
    assert (caught.value.seq, caught.value.code) == (len(log), "alreadyDone")
