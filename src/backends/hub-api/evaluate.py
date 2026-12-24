"""Live evaluation of UC-001 on a developer machine. Not part of the image.

Runs the vision step of cases A, C and D through the app's own `/vision` route
against the azd environment's verified deployment, with the operator's
sign-in. Each result is compared with `evaluation/expected/`: verdict, IDs,
types, objects and cited fields, not confidence or regions. The table reports
whether regions are where the expected result has them, and the token use and
latency of every call. With `--record`, the last run of each case whose every
round passed becomes its Replay recording.

With `--plan`, it plays case A's script through the `/plan` route instead: the
initial plan, the alternative after C5's rejection with the scripted reason,
and the alternative the freight dispatcher asks for on C4. It compares the
cards and the constraint, not sentences, and `--record` records the initial
plan and the reason's constraint for Replay.

With `--explain`, it plays the same script with the rule-only plan and asks
the `/explain` route at each of the three revisions, in four languages and
both perspectives. A call passes when every card in scope gets a text that
passes the checks. `--record` records each card's last text that passed, per
language and perspective, for Replay. Calls are paced to stay within the
deployment's tokens per minute.

With `--image-set`, it sends each of the image set's 20 stills once, with its
own alert record, through the vision step's service layer: the same prompt,
model client and validation as the `/vision` route, which serves only cases.
It counts false alarms, missed obstructions and "cannot tell" answers against
each still's ground truth, next to the same counts for the device. Regions and
hidden items are listed, not compared, and there is no pass mark: a generated
image proves nothing about real detection. `--rounds` and `--record` don't
apply.

    uv run --locked python evaluate.py --rounds 3 --record
    uv run --locked python evaluate.py --plan --rounds 3 --record
    uv run --locked python evaluate.py --explain --rounds 3 --record
    uv run --locked python evaluate.py --image-set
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
from uuid import uuid4

import httpx

from dev import SHARED, UC001, local_app, local_model
from hub_api.model import Model
from hub_api.uc001 import explain
from hub_api.uc001.agent import (
    AgentChoice,
    AgentPlan,
    ReasonConstraint,
    initial_report,
)
from hub_api.uc001.events import Event, PlanReport
from hub_api.uc001.fixtures import Fixtures, load_fixtures
from hub_api.uc001.image_set import OBSTRUCTING, Still, load_image_set
from hub_api.uc001.incident import Incident
from hub_api.uc001.modes import (
    Manifest,
    RecordedConstraint,
    RecordedExplanation,
    RecordedPlan,
    RecordedRun,
    RecordedVision,
    Recordings,
    key,
)
from hub_api.uc001.planning import Planner
from hub_api.uc001.vision import (
    DeviceRequest,
    SeenObservation,
    TraceStep,
    Unseen,
    VisionOutput,
    device_request,
    jpeg_size,
    live,
    report,
)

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
    version = load_fixtures(UC001, SHARED).network.fixture_version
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
    write(root, manifest, list(recorded.values()))
    return sorted(recorded)


def write(root: Path, manifest: Manifest, new: list[RecordedRun]) -> None:
    """Replace the manifest's runs with the same key by `new`, then reload it."""
    keys = {key(r) for r in new}
    kept = [r for r in manifest.runs if key(r) not in keys]
    runs_out = sorted(kept + new, key=lambda r: (r.case, r.step, key(r)))
    updated = Manifest(fixture_version=manifest.fixture_version, runs=runs_out)
    text = json.dumps(updated.model_dump(mode="json", by_alias=True), indent=2)
    # Keep regions and ID lists on one line, as in the Offline files.
    text = re.sub(
        r"\[\s*(-?\d+(?:,\s*-?\d+)*)\s*\]",
        lambda m: "[" + ", ".join(n.strip() for n in m.group(1).split(",")) + "]",
        text,
    )
    text = re.sub(
        r"\[\s*(\"[^\"\n]*\"(?:,\s*\"[^\"\n]*\")*)\s*\]",
        lambda m: "[" + ", ".join(n.strip() for n in m.group(1).split(",")) + "]",
        text,
    )
    path = root / "replay" / "manifest.json"
    path.write_text(text + "\n", encoding="utf-8")
    Recordings(root, manifest.fixture_version)


# Planning agent (`--plan`)

PLAN_STEPS = ("initial", "rejectC5", "askC4")
REVIEWED = {
    "accept",
    "reject",
    "askAlternative",
    "signOff",
    "confirm",
    "approvePlan",
    "approvePackage",
    "planResult",
}


def card_summary(card: dict[str, Any]) -> dict[str, Any]:
    train, duty = card.get("train") or {}, card.get("duty") or {}
    return {
        "id": card["id"],
        "bundle": card.get("bundle"),
        "train": [train.get("kind"), train.get("path")] if train else None,
        "duty": [duty.get("status"), duty.get("driver")] if duty else None,
        "buses": card.get("buses") is not None,
    }


def expected_plan() -> dict[str, Any]:
    """What each step must give: cards and constraint, by ID."""
    a = json.loads((EXPECTED / "case-a.json").read_text(encoding="utf-8"))
    b = json.loads((EXPECTED / "case-b.json").read_text(encoding="utf-8"))
    rejection, alternative = a["alternativeAfterRejection"], b["alternative"]
    path, driver = alternative["pathCard"], alternative["driverCard"]
    return {
        "initial": [card_summary(c) for c in a["initialPlan"]["cards"]],
        "rejectC5": {
            "constraint": rejection["constraint"],
            "card": [rejection["card"]["id"], rejection["card"]["duty"]["driver"]],
        },
        "askC4": {
            "constraint": None,
            "cards": [
                [path["id"], path["train"]["path"]],
                [driver["id"], driver["duty"]["driver"]],
            ],
        },
    }


@dataclass(frozen=True)
class PlanRun:
    round: int
    step: str
    language: str
    perspective: str
    status: int
    plan: dict[str, Any] | None
    found: Any
    model: dict[str, Any]
    seconds: float

    @property
    def passed(self) -> bool:
        return self.status == 200 and self.found == expected_plan()[self.step]


def step_result(step: str, plan: dict[str, Any], incident: Incident) -> Any:
    cards = {
        c.id: c.model_dump(mode="json", by_alias=True) for c in incident.cards.values()
    }
    if step == "initial":
        return [card_summary(c) for c in cards.values()]
    if step == "rejectC5":
        card = cards.get("C5b") or {}
        return {
            "constraint": plan["constraint"],
            "card": [card.get("id"), (card.get("duty") or {}).get("driver")],
        }
    path, driver = cards.get("C4b") or {}, cards.get("C6b") or {}
    return {
        "constraint": plan["constraint"],
        "cards": [
            [path.get("id"), (path.get("train") or {}).get("path")],
            [driver.get("id"), (driver.get("duty") or {}).get("driver")],
        ],
    }


def scripted(fx: Fixtures, incident: Incident, step: Any, seq: int) -> dict[str, Any]:
    """A script step as the frontend would send it, at the current revision."""
    data: dict[str, Any] = {
        "seq": seq,
        "kind": step.kind,
        "at": step.at.strftime("%Y-%m-%dT%H:%M"),
        "role": step.role,
        "target": step.target,
    }
    if step.kind in REVIEWED:
        draft = incident.book.draft if incident.book else None
        is_package = step.kind == "approvePackage"
        data["revision"] = (
            (draft.revision if draft else 0) if is_package else incident.revision
        )
    if step.kind == "reject":
        data["reason"] = step.reason
    if step.kind == "visionResult":
        # The vision step isn't under test here: its pre-authored output stands in.
        case = fx.cases["A"]
        device = device_request(UC001, case)
        output = Recordings(UC001, fx.network.fixture_version).offline_vision("A")
        record = case.alert.model_dump(mode="json", by_alias=True)
        size = (device.width, device.height)
        result = report(
            output, record, size, "live", "evaluation", "de", "transport", []
        )
        data["vision"] = result.model_dump(mode="json", by_alias=True)
    return data


def model_values(trace: list[dict[str, Any]]) -> dict[str, Any]:
    turns = [t for t in trace if t["step"] == "model" and t["code"] == "answered"]
    finished = next((t for t in trace if t["code"] == "finished"), None)
    failed = next(
        (
            t["code"]
            for t in trace
            if t["step"] == "model" and t["code"] not in ("answered", "finished")
        ),
        None,
    )
    return {
        "turns": len(turns),
        "tools": sum(t["step"] == "tool" for t in trace),
        "inputTokens": sum(t["values"].get("inputTokens", 0) for t in turns),
        "outputTokens": sum(t["values"].get("outputTokens", 0) for t in turns),
        "durationMs": finished["values"]["durationMs"]
        if finished
        else sum(t["values"].get("durationMs", 0) for t in turns),
        "code": failed or (trace[-1]["code"] if trace else None),
    }


async def evaluate_plan(model: Model, rounds: int) -> list[PlanRun]:
    """Case A's script through the three plan requests, round by round."""
    fx = load_fixtures(UC001, SHARED)
    version = fx.network.fixture_version
    case = fx.cases["A"]
    assert case.script
    app = local_app(presenter=True, model=model, preview=True)
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 50000))
    runs: list[PlanRun] = []
    perspectives = ("transport", "infrastructure")
    async with httpx.AsyncClient(
        transport=transport, base_url="http://127.0.0.1", timeout=240
    ) as client:
        for number in range(1, rounds + 1):
            language = LANGUAGES[(number - 1) % len(LANGUAGES)]
            perspective = perspectives[(number - 1) % 2]
            incident = Incident(fx, case, "live")
            events: list[Event] = []
            plans = iter(PLAN_STEPS)
            for step in case.script.steps:
                if step.kind == "start":
                    continue
                seq = len(events) + 1
                if step.kind != "planResult":
                    event = Event.model_validate(scripted(fx, incident, step, seq))
                    incident.apply(event, "live")
                    events.append(event)
                    continue
                name = next(plans)
                pending = incident.pending
                started = time.monotonic()
                response = await client.post(
                    "/api/uc-001/cases/A/plan",
                    json={
                        "caseId": "A",
                        "mode": "live",
                        "fixtureVersion": version,
                        "events": [
                            e.model_dump(mode="json", by_alias=True) for e in events
                        ],
                        "language": language,
                        "perspective": perspective,
                        "liveCalls": 0,
                        "request": step.target,
                        "answers": pending.seq if pending else None,
                    },
                )
                answer = response.json()
                plan = answer.get("plan")
                found = None
                if response.status_code == 200 and plan:
                    event = Event.model_validate(
                        {
                            **scripted(fx, incident, step, seq),
                            "target": step.target,
                            "plan": plan,
                        }
                    )
                    incident.apply(event, "live")
                    events.append(event)
                    found = step_result(name, plan, incident)
                runs.append(
                    PlanRun(
                        round=number,
                        step=name,
                        language=language,
                        perspective=perspective,
                        status=response.status_code,
                        plan=plan,
                        found=found,
                        model=model_values(answer.get("trace", [])),
                        seconds=time.monotonic() - started,
                    )
                )
                if found is None or name == PLAN_STEPS[-1]:
                    break
    return runs


def plan_table(runs: list[PlanRun]) -> str:
    header = (
        "| Round | Step | Language | Perspective | Result | Run | Turns | Tool calls "
        "| Input tokens | Output tokens | Duration |"
    )
    rows = [header, "|" + " --- |" * 11]
    for r in runs:
        result = "pass" if r.passed else f"differs ({r.status} {r.model.get('code')})"
        cells = [
            r.round,
            r.step,
            r.language,
            r.perspective,
            result,
            (r.plan or {}).get("run", "–"),
            r.model["turns"],
            r.model["tools"],
            r.model["inputTokens"],
            r.model["outputTokens"],
            f"{r.model['durationMs'] / 1000:.1f} s",
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    agent_runs = [r for r in runs if r.step == "initial" and r.model["turns"]]
    if agent_runs:
        seconds = [r.model["durationMs"] / 1000 for r in agent_runs]
        rows.append("")
        rows.append(
            f"Passed {sum(r.passed for r in runs)} of {len(runs)}. Agent run: "
            f"median {statistics.median(seconds):.1f} s, max {max(seconds):.1f} s, "
            f"median {statistics.median(r.model['turns'] for r in agent_runs)} turns."
        )
    wanted = expected_plan()
    for r in runs:
        if not r.passed and r.found is not None:
            rows.append("")
            rows.append(
                f"Round {r.round}, {r.step}: {json.dumps(r.found)} instead of "
                f"{json.dumps(wanted[r.step])}"
            )
    return "\n".join(rows)


def record_plan(runs: list[PlanRun], root: Path) -> list[str]:
    """Record the initial plan and the reason's constraint if every round passed."""
    manifest = Manifest.model_validate_json(
        (root / "replay" / "manifest.json").read_text(encoding="utf-8")
    )
    new: list[RecordedRun] = []
    initial = [r for r in runs if r.step == "initial"]
    if initial and all(r.passed for r in initial):
        plan = initial[-1].plan
        assert plan
        output = AgentPlan(
            choices=[
                AgentChoice(
                    conflict=c["conflict"],
                    option=c["option"],
                    relief_order=c["reliefOrder"],
                    reason=c.get("reason"),
                )
                for c in plan["choices"]
            ]
        )
        new.append(
            RecordedPlan(
                case="A", branch="scenario", step="plan", run=plan["run"], output=output
            )
        )
    reasons = [r for r in runs if r.step == "rejectC5"]
    if reasons and all(r.passed for r in reasons):
        plan = reasons[-1].plan
        assert plan
        constraint = plan["constraint"] or {"kind": "none"}
        output_c = ReasonConstraint(
            kind=constraint["kind"],
            driver=constraint.get("driver"),
            path=constraint.get("path"),
        )
        new.append(
            RecordedConstraint(
                case="A",
                branch="RSN-C5-01",
                step="constraint",
                run=plan["run"],
                output=output_c,
            )
        )
    if new:
        write(root, manifest, new)
    return [f"{r.case} {r.branch} {r.step}" for r in new]


# Explanations (`--explain`)

PERSPECTIVES = ("transport", "infrastructure")
# Calls back to back exceed the deployment's tokens per minute; presenters don't.
PAUSE_SECONDS = 8


@dataclass(frozen=True)
class ExplainRun:
    round: int
    revision: int
    language: str
    perspective: str
    status: int
    keys: dict[str, str]
    explanations: dict[str, Any] | None
    trace: list[dict[str, Any]]
    seconds: float

    @property
    def kept(self) -> list[dict[str, Any]]:
        return (self.explanations or {}).get("cards", [])

    @property
    def rejected(self) -> list[str]:
        failure = (self.explanations or {}).get("failure")
        return (
            [failure]
            if failure
            else [
                f"{t['values']['card']} {t['values'].get('rule', t['code'])}"
                for t in self.trace
                if t["code"] in ("textRejected", "missing")
            ]
        )

    @property
    def passed(self) -> bool:
        found = self.explanations or {}
        return (
            self.status == 200
            and not found.get("failure")
            and sorted(c["card"] for c in self.kept) == sorted(self.keys)
        )

    @property
    def model(self) -> dict[str, Any]:
        return next(
            (t["values"] for t in self.trace if t["code"] == "answered"),
            {"durationMs": 0, "inputTokens": 0, "outputTokens": 0},
        )


def rule_only(
    fx: Fixtures, incident: Incident, name: str, at: Any, answers: int | None
) -> PlanReport:
    """The plan event without the agent: the pre-authored rule-only choices."""
    if name == "initial":
        case = fx.cases["A"]
        assert incident.closure and case.script
        planner = Planner(fx, incident.closure, case.script.conflict_window)
        output = Recordings(UC001, fx.network.fixture_version).offline_plan("A")
        assert output
        return initial_report(output, planner, at, "live", "evaluation", [])
    rejection = (
        expected_plan()["rejectC5"]["constraint"] if name == "rejectC5" else None
    )
    return PlanReport.model_validate(
        {
            "request": "alternative",
            "answers": answers,
            "constraint": rejection,
            "mode": "live",
            "run": "evaluation",
        }
    )


async def evaluate_explain(model: Model, rounds: int) -> list[ExplainRun]:
    """Case A's script; at each revision, every language and perspective."""
    fx = load_fixtures(UC001, SHARED)
    version = fx.network.fixture_version
    case = fx.cases["A"]
    assert case.script
    app = local_app(presenter=True, model=model, preview=True)
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 50000))
    runs: list[ExplainRun] = []
    async with httpx.AsyncClient(
        transport=transport, base_url="http://127.0.0.1", timeout=240
    ) as client:
        for number in range(1, rounds + 1):
            incident = Incident(fx, case, "live")
            events: list[Event] = []
            plans = iter(PLAN_STEPS)
            for step in case.script.steps:
                if step.kind == "start":
                    continue
                seq = len(events) + 1
                data = scripted(fx, incident, step, seq)
                if step.kind == "planResult":
                    pending = incident.pending
                    report_ = rule_only(
                        fx,
                        incident,
                        next(plans),
                        step.at,
                        pending.seq if pending else None,
                    )
                    data["plan"] = report_.model_dump(mode="json", by_alias=True)
                event = Event.model_validate(data)
                incident.apply(event, "live")
                events.append(event)
                if step.kind != "planResult":
                    continue
                body = [e.model_dump(mode="json", by_alias=True) for e in events]
                for language in LANGUAGES:
                    for perspective in PERSPECTIVES:
                        cards = explain.in_scope(incident, perspective)  # type: ignore[arg-type]
                        if runs:
                            await asyncio.sleep(PAUSE_SECONDS)
                        started = time.monotonic()
                        response = await client.post(
                            "/api/uc-001/cases/A/explain",
                            json={
                                "caseId": "A",
                                "mode": "live",
                                "fixtureVersion": version,
                                "events": body,
                                "language": language,
                                "perspective": perspective,
                                "liveCalls": 0,
                            },
                        )
                        answer = response.json()
                        runs.append(
                            ExplainRun(
                                round=number,
                                revision=incident.revision,
                                language=language,
                                perspective=perspective,
                                status=response.status_code,
                                keys={c.id: explain.content_key(c) for c in cards},
                                explanations=answer.get("explanations"),
                                trace=answer.get("trace", []),
                                seconds=time.monotonic() - started,
                            )
                        )
                if step.target == "alternative" and incident.revision == 3:
                    break
    return runs


def explain_table(runs: list[ExplainRun]) -> str:
    header = (
        "| Round | Revision | Language | Perspective | Result | Cards "
        "| Input tokens | Output tokens | Duration |"
    )
    rows = [header, "|" + " --- |" * 9]
    for r in runs:
        result = "pass" if r.passed else f"differs ({r.status} {r.rejected})"
        cells = [
            r.round,
            r.revision,
            r.language,
            r.perspective,
            result,
            f"{len(r.kept)}/{len(r.keys)}",
            r.model["inputTokens"],
            r.model["outputTokens"],
            f"{r.model['durationMs'] / 1000:.1f} s",
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    seconds = [r.model["durationMs"] / 1000 for r in runs if r.model["durationMs"]]
    if seconds:
        rows.append("")
        rows.append(
            f"Passed {sum(r.passed for r in runs)} of {len(runs)}. Call: median "
            f"{statistics.median(seconds):.1f} s, max {max(seconds):.1f} s."
        )
    return "\n".join(rows)


def record_explain(runs: list[ExplainRun], root: Path) -> list[str]:
    """Record each card's last text that passed the checks, per language and view.

    Texts are independent per card, so a failed call only leaves its cards to
    other rounds; a card without any text keeps its earlier recording.
    """
    manifest = Manifest.model_validate_json(
        (root / "replay" / "manifest.json").read_text(encoding="utf-8")
    )
    found: dict[tuple[str, str, str], RecordedExplanation] = {}
    for r in runs:
        for card in r.kept:
            found[(card["key"], r.language, r.perspective)] = RecordedExplanation(
                case="A",
                branch=card["key"],
                step="explain",
                language=r.language,  # type: ignore[arg-type]
                perspective=r.perspective,  # type: ignore[arg-type]
                run=card["run"],
                text=card["text"],
            )
    if found:
        write(root, manifest, list(found.values()))
    return [f"{len(found)} texts"] if found else []


# Image set (`--image-set`)

IMAGE_SET = UC001.parent / "evaluation" / "image-set"
SEEN = {True: "obstruction", False: "clear"}


@dataclass(frozen=True)
class StillRun:
    still: Still
    vision: dict[str, Any]
    model: dict[str, Any]

    @property
    def truth(self) -> str:
        return SEEN.get(self.still.ground_truth.obstruction, "cannot be judged")  # type: ignore[call-overload]

    @property
    def device(self) -> str:
        return SEEN[self.still.device_obstruction]

    @property
    def answer(self) -> str:
        """What the model reported: an obstruction, none, cannot tell or a failure."""
        if self.vision["failure"]:
            return f"failed ({self.vision['failure']})"
        if self.vision["verdict"] == "cannotTell":
            return "cannot tell"
        types = {o["type"] for o in self.vision["observations"]}
        return SEEN[bool(types & OBSTRUCTING)]


async def evaluate_image_set(model: Model, folder: Path = IMAGE_SET) -> list[StillRun]:
    """Each still once, with only its record and the still, as the device sends them."""
    runs: list[StillRun] = []
    for still in load_image_set(folder).stills:
        data = (folder / still.file).read_bytes()
        width, height = jpeg_size(data)
        request = DeviceRequest(
            record=still.record.model_dump(mode="json", by_alias=True),
            still=data,
            width=width,
            height=height,
        )
        trace: list[TraceStep] = []
        run = f"live-{uuid4().hex[:12]}"
        result = await live(model, request, run, "de", "infrastructure", trace)
        step = next((t for t in trace if t.step == "model"), None)
        runs.append(
            StillRun(
                still=still,
                vision=result.model_dump(mode="json", by_alias=True),
                model={"code": step.code, **step.values} if step else {},
            )
        )
    return runs


def image_set_counts(runs: list[StillRun]) -> dict[str, dict[str, int]]:
    """False alarms, missed obstructions and cannot-tell answers of model and device."""

    def count(answers: list[tuple[str, str]]) -> dict[str, int]:
        return {
            "falseAlarms": sum(t == "clear" and a == "obstruction" for t, a in answers),
            "missed": sum(t == "obstruction" and a == "clear" for t, a in answers),
            "cannotTell": sum(a == "cannot tell" for _, a in answers),
            "failed": sum(a.startswith("failed") for _, a in answers),
        }

    return {
        "model": count([(r.truth, r.answer) for r in runs]),
        "device": count([(r.truth, r.device) for r in runs]),
    }


def _items(items: list[dict[str, Any]], kind: str) -> str:
    return ", ".join(
        " ".join(str(v) for v in (i[kind], i.get("object"), i.get("region")) if v)
        for i in items
    )


def image_set_table(runs: list[StillRun]) -> str:
    header = (
        "| Still | Light | Weather | Ground truth | Device | Model | Model verdict "
        "| Expected verdict | Input tokens | Output tokens | Model call |"
    )
    rows = [header, "|" + " --- |" * 11]
    for r in runs:
        conditions = r.still.record.conditions
        cells = [
            r.still.id,
            conditions.light,
            conditions.precipitation,
            r.truth,
            r.device,
            r.answer,
            r.vision["verdict"] or "–",
            r.still.ground_truth.expected_verdict,
            r.model.get("inputTokens", "–"),
            r.model.get("outputTokens", "–"),
            f"{r.model.get('durationMs', 0) / 1000:.1f} s",
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    counts = image_set_counts(runs)
    model, device = counts["model"], counts["device"]
    truths = [r.truth for r in runs]
    expected_verdicts = sum(
        r.vision["verdict"] == r.still.ground_truth.expected_verdict for r in runs
    )
    model_row = (
        f"| Model | {model['falseAlarms']} | {model['missed']} "
        f"| {model['cannotTell']} | {model['failed']} |"
    )
    device_row = f"| Device | {device['falseAlarms']} | {device['missed']} | – | – |"
    stills = (
        f"{len(runs)} stills: {truths.count('obstruction')} with an obstruction, "
        f"{truths.count('clear')} without, {truths.count('cannot be judged')} that "
        f"can't be judged. Verdict as expected on {expected_verdicts} of {len(runs)}. "
        "No pass mark: a generated image proves nothing about real detection."
    )
    rows += [
        "",
        "| | False alarms | Missed obstructions | Cannot tell | Failed calls |",
        "| --- | --- | --- | --- | --- |",
        model_row,
        device_row,
        "",
        stills,
    ]
    seconds = [r.model["durationMs"] / 1000 for r in runs if "durationMs" in r.model]
    if seconds:
        rows.append(
            f"Model call: median {statistics.median(seconds):.1f} s, "
            f"max {max(seconds):.1f} s."
        )
    rows += ["", "Regions and hidden items, listed and not compared:", ""]
    for r in runs:
        truth = r.still.ground_truth.model_dump(mode="json", by_alias=True)
        rows.append(
            f"- {r.still.id}: truth {_items(truth['objects'], 'type') or 'nothing'}; "
            f"hidden {_items(truth['hidden'], 'item') or 'nothing'}. Model "
            f"{_items(r.vision['observations'], 'type') or 'nothing'}; cannot see "
            f"{_items(r.vision['cannotSee'] or [], 'item') or 'nothing'}."
        )
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--rounds", type=int, default=3, choices=range(1, 6))
    parser.add_argument(
        "--plan",
        action="store_true",
        help="evaluate the planning agent on case A instead of the vision step",
    )
    parser.add_argument(
        "--explain",
        action="store_true",
        help="evaluate the card explanations on case A instead of the vision step",
    )
    parser.add_argument(
        "--image-set",
        action="store_true",
        help="send each image-set still once and count false alarms and misses",
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="write the last run of each fully passing case to the Replay manifest",
    )
    arguments = parser.parse_args()
    if arguments.image_set and arguments.record:
        parser.error("--record doesn't apply to --image-set")
    model = local_model()
    if model is None:
        raise SystemExit("Live is off: the model binding could not be verified.")
    if arguments.image_set:
        still_runs = asyncio.run(evaluate_image_set(model))
        print(image_set_table(still_runs))
        raise SystemExit(0 if all(not r.vision["failure"] for r in still_runs) else 1)
    if arguments.explain:
        explain_runs = asyncio.run(evaluate_explain(model, arguments.rounds))
        print(explain_table(explain_runs))
        if arguments.record:
            recorded = record_explain(explain_runs, UC001)
            print(f"\nRecorded for Replay: {', '.join(recorded) or 'none'}")
        complete = len(explain_runs) == arguments.rounds * 3 * 8
        raise SystemExit(0 if complete and all(r.passed for r in explain_runs) else 1)
    if arguments.plan:
        plan_runs = asyncio.run(evaluate_plan(model, arguments.rounds))
        print(plan_table(plan_runs))
        if arguments.record:
            recorded = record_plan(plan_runs, UC001)
            print(f"\nRecorded for Replay: {', '.join(recorded) or 'none'}")
        complete = len(plan_runs) == arguments.rounds * len(PLAN_STEPS)
        raise SystemExit(0 if complete and all(r.passed for r in plan_runs) else 1)
    results = asyncio.run(evaluate(model, arguments.rounds))
    print(table(results))
    if arguments.record:
        print(f"\nRecorded for Replay: {', '.join(record(results, UC001)) or 'none'}")
    raise SystemExit(0 if all(r.passed for r in results) else 1)
