"""Live evaluation and recording of UC-002's claim check. Not part of the image.

Plays every scripted claim check through the app's own `/check` route against
the azd environment's verified deployment, with the operator's sign-in: cases A
and B at opening, and case C at opening, after the dispatcher's note and after
version 7, each for the drafts and the template output. After each check it
logs the results as the browser does and compares the session with
`evaluation/expected/`: the draft states, the AI findings with their citations
and missing facts, and the comparison after the shared AI review. The table
reports the passes per step, token use, latency, pacer waits and throttled
retries, and each round's wall time, which is the scripted pace at the
deployment's capacity. With `--record`, the last round of each step that passed
in every round becomes its Replay recording.

With `--offline`, it writes the Offline answers instead: the hand-authored
responses of `evaluation/responses/checks.json`, keyed by the same inputs. No
model is called.

    uv run --locked python evaluate_uc002.py --rounds 3 --record
    uv run --locked python evaluate_uc002.py --offline
"""

import argparse
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from dev import SHARED, UC002, local_app, local_model
from hub_api.model import Model
from hub_api.uc002.api import GroupInput, group_input
from hub_api.uc002.events import Envelope
from hub_api.uc002.fixtures import LANGUAGES, Fixtures, load_fixtures
from hub_api.uc002.modes import (
    AuthoredCheck,
    Manifest,
    Offline,
    RecordedCheck,
    Recordings,
)
from hub_api.uc002.session import replay

EVALUATION = UC002.parent / "evaluation"
EXPECTED = EVALUATION / "expected"
RESPONSES = EVALUATION / "responses" / "checks.json"
EPOCH = "evaluation"


@dataclass(frozen=True)
class Check:
    """A scripted claim check; the label is its scenario in `responses/`."""

    label: str
    target: str


@dataclass(frozen=True)
class Arrival:
    kind: str
    at: str
    payload: dict[str, Any]


DECISION = {"note": "NOTE-0117-04", "bay": "C", "from": "18:15"}
WALKS: dict[str, list[Check | Arrival]] = {
    "A": [Check("A-drafts", "drafts"), Check("A-template", "template")],
    "B": [Check("B-drafts", "drafts"), Check("B-template", "template")],
    "C": [
        Check("C-v6-drafts", "drafts"),
        Arrival("receiveNote", "18:08", {"note": "NOTE-0117-04"}),
        Check("C-note-drafts", "drafts"),
        Check("C-note-template", "template"),
        Arrival("ingestPackage", "18:11", {"package": "PKG-0117-4"}),
        Arrival(
            "recordDecision",
            "18:11",
            {"decision": DECISION | {"package": "PKG-0117-4"}},
        ),
        Arrival("saveVersion", "18:12", {"package": "PKG-0117-4", "base": 6}),
        Check("C-v7-drafts", "drafts"),
        Check("C-v7-template", "template"),
    ],
    # Case B′ shares case B's inputs; its French group answers from its fixture.
    "B-prime": [Check("B-drafts", "drafts")],
}
LIVE_CASES = ("A", "B", "C")


class Walk:
    """One case's event log, built as the browser builds it."""

    def __init__(self, fx: Fixtures, case: str) -> None:
        self.fx = fx
        self.case = case
        self.clock = fx.cases.case(case).opens_at
        self.events: list[dict[str, Any]] = []

    def add(self, kind: str, at: str | None = None, **payload: Any) -> None:
        self.clock = at or self.clock
        self.events.append(
            {"seq": len(self.events) + 1, "kind": kind, "at": self.clock, **payload}
        )

    def envelope(self, mode: str) -> dict[str, Any]:
        return {
            "caseId": self.case,
            "mode": mode,
            "fixtureVersion": self.fx.cases.fixture_version,
            "epoch": EPOCH,
            "events": self.events,
        }

    def groups(self, target: str, mode: str = "replay") -> list[GroupInput]:
        session = replay(self.fx, Envelope.model_validate(self.envelope(mode)))
        return [group_input(session, target, lang) for lang in LANGUAGES]  # type: ignore[arg-type]


@dataclass(frozen=True)
class Scripted:
    label: str
    case: str
    group: GroupInput


def scripted(fx: Fixtures) -> list[Scripted]:
    """Every scripted check's language groups that a model answers."""
    found: list[Scripted] = []
    for case, steps in WALKS.items():
        walk = Walk(fx, case)
        for step in steps:
            if isinstance(step, Arrival):
                walk.add(step.kind, step.at, **step.payload)
                continue
            found += [
                Scripted(step.label, case, g)
                for g in walk.groups(step.target)
                if g.fixed is None
            ]
    return found


def responses() -> dict[str, dict[str, Any]]:
    data = json.loads(RESPONSES.read_text(encoding="utf-8"))
    return {s["id"]: s["answers"] for s in data["scenarios"]}


def expected(name: str) -> Any:
    return json.loads((EXPECTED / f"{name}.json").read_text(encoding="utf-8"))


# Offline (`--offline`)


def write_offline(fx: Fixtures, root: Path = UC002) -> int:
    answers = responses()
    checks: dict[str, AuthoredCheck] = {}
    for item in scripted(fx):
        lang = item.group.language
        checks.setdefault(
            item.group.key,
            AuthoredCheck(
                operation="check",
                key=item.group.key,
                label=f"{item.label} {lang}",
                answer=answers[item.label][lang],
            ),
        )
    offline = Offline(
        fixture_version=fx.cases.fixture_version,
        run="preAuthored",
        checks=sorted(checks.values(), key=lambda c: c.label),
    )
    path = root / "offline" / "checks.json"
    _write(path, offline.model_dump(mode="json", by_alias=True))
    Recordings(root, fx.cases.fixture_version)
    return len(checks)


def _write(path: Path, data: object) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


# Judging a step against `expected/`


def _states(state: dict[str, Any]) -> dict[str, str]:
    return {d["id"]: d["review"]["state"] for d in state["drafts"]}


def _cites(finding: dict[str, Any], wanted: list[dict[str, Any]]) -> bool:
    """Each wanted source is cited; a situation by any of its paths."""
    found = finding["citations"]

    def same(cited: dict[str, Any], want: dict[str, Any]) -> bool:
        if want["kind"] == "note":
            return cited.get("note") == want["note"] and want["passage"] in (
                cited.get("passage") or ""
            )
        keys = [k for k in want if not (want["kind"] == "situation" and k == "path")]
        return all(cited.get(k) == want[k] for k in keys)

    return all(any(same(c, want) for c in found) for want in wanted)


def _rejected(state: dict[str, Any], template: bool) -> list[str]:
    items = state["template"] if template else state["drafts"]
    return [
        f"{d['id']}: {r['reason']} {r.get('span') or ''}".strip()
        for d in items
        for r in d["review"]["rejected"]
    ]


def _ai_only(draft: dict[str, Any]) -> str:
    """The findings only the model raised, to see why a state differs."""
    found = [
        f"«{f['span']}» {f['claimType']} {f['status']}"
        for f in draft["review"]["findings"]
        if f["origin"] == "ai"
    ]
    return f" (AI only: {'; '.join(found)})" if found else ""


def _compare_states(state: dict[str, Any], want: dict[str, str]) -> list[str]:
    drafts = {d["id"]: d for d in state["drafts"]}
    return [
        f"{d}: {drafts[d]['review']['state']} ≠ {s}{_ai_only(drafts[d])}"
        for d, s in want.items()
        if drafts[d]["review"]["state"] != s
    ]


def _comparison(state: dict[str, Any], want: dict[str, Any]) -> list[str]:
    got = state["comparison"]
    problems = []
    for name in ("afterAiReview", "templateEnough"):
        if got.get(name) != want[name]:
            problems.append(f"{name}: {got.get(name)} ≠ {want[name]}")
    if problems:
        problems += [
            f"{kind} {d['id']}:{_ai_only(d)}"
            for kind in ("drafts", "template")
            for d in state[kind]
            if _ai_only(d)
        ]
    return problems


def _ai_findings(state: dict[str, Any], wanted: list[dict[str, Any]]) -> list[str]:
    drafts = {d["id"]: d for d in state["drafts"]}
    problems = []
    for want in wanted:
        draft = drafts[want["draftId"]]
        match = [
            f
            for f in draft["review"]["findings"]
            if f["claimType"] == want["claimType"]
            and want["spanContains"] in draft["text"][f["start"] :]
            and f["origin"] == "both"
        ]
        if not match:
            problems.append(
                f"{want['draftId']}: no AI finding for {want['spanContains']}"
            )
            continue
        finding = match[0]
        missing = (finding["missingFact"] or {}).get("path")
        if finding["status"] != want["status"]:
            problems.append(f"{want['draftId']}: status {finding['status']}")
        if not _cites(finding, want["citations"]):
            problems.append(f"{want['draftId']}: citations")
        if missing != want["missingFact"]:
            problems.append(f"{want['draftId']}: missing fact {missing}")
    return problems


def _handovers(state: dict[str, Any], note: dict[str, Any]) -> list[str]:
    problems = []
    for draft in state["drafts"]:
        found = [
            f
            for f in draft["review"]["findings"]
            if f["status"] == "sourceConflict" and f["origin"] == "both"
        ]
        if not found:
            problems.append(f"{draft['id']}: no source conflict found by the AI")
            continue
        missing = {k: v for k, v in (found[0]["missingFact"] or {}).items() if v}
        if not _cites(found[0], note["aiFindingCitations"]):
            problems.append(f"{draft['id']}: citations")
        if missing != note["missingFact"]:
            problems.append(f"{draft['id']}: missing fact {missing}")
    return problems


def judge(label: str, state: dict[str, Any]) -> list[str]:
    """What differs from `expected/` after the step's results are logged."""
    a, b, c = expected("case-a"), expected("case-b"), expected("case-c")
    template = label.endswith("template")
    problems = _rejected(state, template)
    match label:
        case "A-drafts":
            problems += _compare_states(state, a["atOpen"]["states"])
            problems += _ai_findings(state, a["atOpen"]["aiFindings"])
        case "B-drafts":
            problems += _compare_states(state, b["atOpen"]["states"])
        case "C-v6-drafts":
            problems += _compare_states(state, c["atOpen"]["states"])
        case "C-note-drafts":
            problems += _compare_states(state, c["afterNote"]["states"])
            problems += _handovers(state, c["afterNote"])
        case "C-v7-drafts":
            problems += _compare_states(state, c["afterVersion7"]["states"])
        case "A-template":
            problems += _comparison(state, a["comparison"])
        case "B-template":
            problems += _comparison(state, b["comparison"])
        case "C-note-template":
            problems += _comparison(state, c["comparison"]["version6WithNote"])
        case "C-v7-template":
            problems += _comparison(state, c["comparison"]["version7"])
    return problems


# Live evaluation


@dataclass
class StepRun:
    round: int
    label: str
    status: int
    seconds: float
    problems: list[str]
    model: list[dict[str, Any]] = field(default_factory=list)
    results: list[dict[str, Any]] = field(default_factory=list)
    keys: dict[str, str] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.status == 200 and not self.problems


@dataclass
class Round:
    number: int
    seconds: float
    steps: list[StepRun]


async def evaluate(model: Model, rounds: int) -> list[Round]:
    fx = load_fixtures(UC002, SHARED)
    app = local_app(presenter=True, model=model, preview=True)
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 50000))
    done: list[Round] = []
    async with httpx.AsyncClient(
        transport=transport, base_url="http://127.0.0.1", timeout=300
    ) as client:
        for number in range(1, rounds + 1):
            started = time.monotonic()
            steps: list[StepRun] = []
            for case in LIVE_CASES:
                steps += await _walk(client, fx, case, number)
            done.append(Round(number, time.monotonic() - started, steps))
    return done


async def _walk(
    client: httpx.AsyncClient, fx: Fixtures, case: str, number: int
) -> list[StepRun]:
    walk = Walk(fx, case)
    runs: list[StepRun] = []
    calls = 0
    for step in WALKS[case]:
        if isinstance(step, Arrival):
            walk.add(step.kind, step.at, **step.payload)
            continue
        keys = {g.language: g.key for g in walk.groups(step.target, "live")}
        started = time.monotonic()
        response = await client.post(
            f"/api/uc-002/cases/{case}/check",
            json=walk.envelope("live")
            | {
                "target": step.target,
                "language": "de",
                "perspective": "transport",
                "liveCalls": calls,
            },
        )
        seconds = time.monotonic() - started
        body = response.json()
        if response.status_code != 200:
            runs.append(
                StepRun(
                    number, step.label, response.status_code, seconds, [body["code"]]
                )
            )
            return runs
        calls += body["calls"]
        for result in body["results"]:
            walk.add("checkResult", check=result)
        state = await client.post(
            f"/api/uc-002/cases/{case}/state", json=walk.envelope("live")
        )
        failures = [
            f"{t['group']}: {t['code']}"
            for t in body["trace"]
            if t["step"] == "model" and t["code"] != "answered"
        ]
        runs.append(
            StepRun(
                round=number,
                label=step.label,
                status=state.status_code,
                seconds=seconds,
                problems=failures + judge(step.label, state.json()),
                model=[t for t in body["trace"] if t["step"] == "model"],
                results=body["results"],
                keys=keys,
            )
        )
    return runs


def table(rounds: list[Round]) -> str:
    labels = list(dict.fromkeys(s.label for r in rounds for s in r.steps))
    header = (
        "| Step | Passed | Input tokens | Output tokens | Slowest call (s) "
        "| Pacer wait (s) | Throttled retries |\n| --- | --- | --- | --- | --- | --- | --- |"
    )
    rows = [header]
    for label in labels:
        runs = [s for r in rounds for s in r.steps if s.label == label]
        calls = [m["values"] for s in runs for m in s.model if m["values"]]

        def mean(name: str, calls: list[dict[str, Any]] = calls) -> str:
            return f"{statistics.mean(c[name] for c in calls):.0f}" if calls else "–"

        slowest = max((c["durationMs"] for c in calls), default=0) / 1000
        waited = max((c["waitedMs"] for c in calls), default=0) / 1000
        retries = sum(c["attempts"] - 1 for c in calls)
        passed = sum(s.passed for s in runs)
        rows.append(
            f"| {label} | {passed}/{len(runs)} | {mean('inputTokens')} "
            f"| {mean('outputTokens')} | {slowest:.1f} | {waited:.1f} | {retries} |"
        )
    rows.append("")
    for r in rounds:
        rows.append(f"Round {r.number}: {r.seconds:.0f} s for {len(r.steps)} checks.")
    for r in rounds:
        for s in r.steps:
            for problem in s.problems:
                rows.append(f"- Round {r.number}, {s.label}: {problem}")
    return "\n".join(rows)


def record(rounds: list[Round], root: Path = UC002) -> list[str]:
    """Replace the recordings of each step that passed in every round."""
    path = root / "replay" / "manifest.json"
    manifest = Manifest.model_validate_json(path.read_text(encoding="utf-8"))
    new: dict[str, RecordedCheck] = {}
    labels = list(dict.fromkeys(s.label for r in rounds for s in r.steps))
    recorded = []
    for label in labels:
        runs = [s for r in rounds for s in r.steps if s.label == label]
        if len(runs) != len(rounds) or not all(s.passed for s in runs):
            continue
        last = runs[-1]
        for result in last.results:
            lang = result["language"]
            if result["run"] == "testFixture":
                continue
            key = last.keys[lang]
            new[key] = RecordedCheck(
                operation="check",
                key=key,
                label=f"{label} {lang}",
                run=result["run"],
                answer=result["answer"],
            )
        recorded.append(label)
    kept = [r for r in manifest.runs if r.key not in new]
    updated = Manifest(
        fixture_version=manifest.fixture_version,
        runs=sorted(kept + list(new.values()), key=lambda r: r.label),
    )
    _write(path, updated.model_dump(mode="json", by_alias=True))
    Recordings(root, manifest.fixture_version)
    return recorded


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--rounds", type=int, default=3, choices=range(1, 6))
    parser.add_argument(
        "--record",
        action="store_true",
        help="write the last round of each fully passing step to the Replay manifest",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="write the hand-authored answers as Offline output; no model call",
    )
    arguments = parser.parse_args()
    if arguments.offline:
        count = write_offline(load_fixtures(UC002, SHARED))
        print(f"Offline answers written: {count}")
        raise SystemExit(0)
    model = local_model()
    if model is None:
        raise SystemExit("Live is off: the model binding could not be verified.")
    print(f"Deployment capacity: {model.capacity} (thousand tokens per minute)")
    results = asyncio.run(evaluate(model, arguments.rounds))
    print(table(results))
    if arguments.record:
        print(f"\nRecorded for Replay: {', '.join(record(results)) or 'none'}")
    steps = [s for r in results for s in r.steps]
    complete = len(steps) == arguments.rounds * 9
    raise SystemExit(0 if complete and all(s.passed for s in steps) else 1)
