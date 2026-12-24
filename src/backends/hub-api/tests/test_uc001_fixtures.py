import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from hub_api.uc001.fixtures import Driver, Fixtures, load_fixtures

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data" / "synthetic"
RUNTIME = DATA / "uc-001" / "runtime"
SHARED_ROOT = DATA / "shared"
EXPECTED = DATA / "uc-001" / "evaluation" / "expected"
SENTINEL = "SYNTHETIC-RAW-VIDEO-SENTINEL"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def test_runtime_fixtures_hold_the_worked_example(fixtures: Fixtures) -> None:
    duties = {d.duty.id for d in fixtures.duties.drivers if d.duty}
    assert len(fixtures.duties.drivers) == 9
    assert {"P-07", "P-14", "R-03", "D-29", "N-08", "N-10", "N-12"} <= duties
    assert [p.id for p in fixtures.timetable.free_paths] == [
        "BT-P-1432",
        "BT-G-1638",
        "BT-G-1752",
    ]
    assert fixtures.cases["A"].alert.alert_id == "TSD-FB-07-20270113-1357"
    assert fixtures.cases["C"].presets is None
    assert fixtures.cases["D"].script is None


def _set(path: str, key: str, value: object) -> Callable[[Path], None]:
    """Change one value in a copy of the fixtures; `shared/` names the shared root."""

    def change(root: Path) -> None:
        file = root / path if path.startswith("shared/") else root / "runtime" / path
        data = read(file)
        target = data
        *parents, last = key.split(".")
        for part in parents:
            target = target[int(part)] if part.isdigit() else target[part]
        target[int(last) if last.isdigit() else last] = value
        file.write_text(json.dumps(data), encoding="utf-8")

    return change


@pytest.mark.parametrize(
    "change",
    [
        _set("network.json", "unexpected", True),
        _set("timetable.json", "trains.0.duty", "P-99"),
        _set("timetable.json", "trains.0.calls.0.time", "2027-01-13T13:55"),
        _set("duties.json", "drivers.0.duty.parts.1.from", "2027-01-13T10:31"),
        _set("duties.json", "drivers.1.qualifications.routes", ["baseTunnel"]),
        _set("crews.json", "crews.0.skills", ["catering"]),
        _set("cases/A/device.json", "rawVideo", "tsd-fb-07-1357-video.raw"),
        _set("cases/A/alert.json", "location.km", 11.5),
        _set("cases/A/alert.json", "raisedAt", "2027-01-13T13:57:12"),
        _set("cases/A/script.json", "steps.2.target", "FO-XX-9"),
        _set("cases/A/script.json", "steps.11.reason", "typed by a presenter"),
        _set("shared/events-0117.json", "packageApproval.1.fields", ["cause"]),
        _set("shared/events-0117.json", "packages.2.approvedBy", ["dispatcher"]),
    ],
    ids=[
        "unknown field",
        "train names unknown duty",
        "train and duty disagree",
        "duty parts have a gap",
        "planned driver lacks route",
        "crew has unknown skill",
        "device releases raw video",
        "alert km differs from detector",
        "alert time not in record format",
        "script names unknown crew",
        "script reason not a preset",
        "package field with two approvers",
        "package names unknown approver",
    ],
)
def test_loader_rejects_inconsistent_fixtures(
    tmp_path: Path, change: Callable[[Path], None]
) -> None:
    shutil.copytree(RUNTIME, tmp_path / "runtime")
    shutil.copytree(SHARED_ROOT, tmp_path / "shared")
    change(tmp_path)

    with pytest.raises(ValidationError):
        load_fixtures(tmp_path / "runtime", tmp_path / "shared")


def _spec_packages() -> dict[str, dict]:
    found = {}
    for spec in (
        "uc-001-line-blockage-response",
        "uc-002-disruption-passenger-information",
    ):
        text = (ROOT / "use-cases" / f"{spec}.md").read_text(encoding="utf-8")
        for block in re.findall(r"```json\n(.*?)```", text, re.DOTALL):
            data = json.loads(block)
            if str(data.get("packageId", "")).startswith("PKG-0117-"):
                found[data["packageId"]] = data
    return found


def test_golden_packages_equal_the_frozen_spec_payloads() -> None:
    golden = {
        p["packageId"]: p
        for p in read(DATA / "shared" / "events-0117.json")["packages"]
    }

    assert list(golden) == ["PKG-0117-1", "PKG-0117-2", "PKG-0117-3"]
    assert golden == _spec_packages()


def test_golden_packages_list_the_approvers_their_changed_fields_need(
    fixtures: Fixtures,
) -> None:
    rules = fixtures.package_approval
    previous: dict = {"replacement": []}
    for package in read(DATA / "shared" / "events-0117.json")["packages"]:
        changed = {
            field
            for rule in rules
            for field in rule.fields
            if package[field] != previous.get(field)
        }
        needed = [r.label for r in rules if changed & set(r.fields)]

        assert package["approvedBy"] == needed, package["packageId"]
        previous = package


def test_evaluation_fixtures_name_only_runtime_ids(fixtures: Fixtures) -> None:
    drivers = {d.id for d in fixtures.duties.drivers}
    paths = {p.id for p in fixtures.timetable.free_paths}
    crews = {c.id for c in fixtures.crews.crews}
    expected = {name: read(EXPECTED / f"case-{name}.json") for name in "abcd"}
    text = json.dumps(expected)

    assert set(re.findall(r'"driver": "([a-z-]+)"', text)) <= drivers
    assert set(re.findall(r'"path": "(BT-[PG]-\d{4})"', text)) <= paths
    assert set(re.findall(r'"crew": "([A-Z]{2}-[A-Z]{2}-\d)"', text)) == crews
    for case in "acd":
        result = expected[case]
        rows = [r["crew"] for r in result["crews"]["rows"]]
        assert len(rows) == len(set(rows))
    for card in expected["a"]["initialPlan"]["cards"]:
        assert card["bundle"] in {
            b["id"] for b in expected["a"]["initialPlan"]["bundles"]
        }


def test_check_tests_use_the_duty_schema() -> None:
    tests = read(EXPECTED / "check-tests.json")["tests"]
    ids = [t["id"] for t in tests]

    assert len(ids) == len(set(ids))
    for test in tests:
        Driver.model_validate(test["driver"])
        assert set(test["expected"]) == {"R1", "R2", "R3", "R4"}
    missing = next(t for t in tests if t["id"] == "missing-break-data")
    assert missing["driver"]["duty"]["parts"] is None
    assert missing["expected"]["R4"] == {"result": "notVerified"}


def test_approval_tests_point_at_exactly_one_step() -> None:
    script = read(RUNTIME / "cases" / "A" / "script.json")["steps"]
    keys = ("at", "kind", "role", "target")
    for test in read(EXPECTED / "approval-tests.json")["tests"]:
        steps = script + [{k: s[k] for k in keys} for s in test["steps"]]
        matchers = [c["after"] for c in test["checkpoints"]]
        matchers += [r["afterScriptStep"] for r in test["rejectedEvents"]]
        matchers += [test["throughScriptStep"]] if test["throughScriptStep"] else []
        for matcher in matchers:
            hits = [s for s in steps if all(s[k] == matcher[k] for k in keys)]
            assert len(hits) == 1, (test["id"], matcher)


def test_raw_video_exists_only_in_the_boundary_fixture() -> None:
    boundary = read(EXPECTED / "boundary" / "device.json")
    video = (EXPECTED / "boundary" / boundary["rawVideo"]).read_text(encoding="utf-8")

    assert boundary["sentinel"] in video
    for file in RUNTIME.rglob("*"):
        if file.is_file():
            assert file.suffix in {".json", ".jpg"}
            if file.suffix == ".json":
                assert SENTINEL not in file.read_text(encoding="utf-8")
