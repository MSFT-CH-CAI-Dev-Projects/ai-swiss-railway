import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from hub_api.uc001.checks import duty_checks
from hub_api.uc001.fixtures import Driver, Fixtures, load_fixtures
from hub_api.uc001.planning import Card, Plan, Planner

ROOT = Path(__file__).resolve().parents[4]
RUNTIME = ROOT / "data" / "synthetic" / "uc-001" / "runtime"
SHARED_ROOT = ROOT / "data" / "synthetic" / "shared"
EXPECTED = ROOT / "data" / "synthetic" / "uc-001" / "evaluation" / "expected"


def read(name: str) -> dict:
    return json.loads((EXPECTED / name).read_text(encoding="utf-8"))


def at(clock: str) -> datetime:
    return datetime.fromisoformat(f"2027-01-13T{clock}")


def dump(model: Any) -> Any:
    return model.model_dump(mode="json", by_alias=True)


def assert_subset(expected: Any, actual: Any, path: str = "$") -> None:
    """Every expected value appears in actual; None also matches a missing key."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: {actual!r}"
        for key, value in expected.items():
            if key == "failed":
                assert_failed(value, actual.get(key), f"{path}.failed")
            elif key == "firstTrips":
                assert_subset(value, actual["trips"][: len(value)], f"{path}.trips")
            elif value is None:
                assert actual.get(key) is None, f"{path}.{key}: {actual.get(key)!r}"
            else:
                assert key in actual, f"{path}.{key} is missing"
                assert_subset(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: {actual!r}"
        assert len(actual) == len(expected), f"{path}: {actual!r}"
        for index, (want, got) in enumerate(zip(expected, actual, strict=True)):
            assert_subset(want, got, f"{path}[{index}]")
    else:
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"


def assert_failed(expected: list[dict], actual: list[dict], path: str) -> None:
    by_check = {c["check"]: c for c in actual}
    assert set(by_check) == {c["check"] for c in expected}, f"{path}: {actual!r}"
    for check in expected:
        assert by_check[check["check"]]["result"] == "fail", path
        assert_subset(check, by_check[check["check"]], f"{path}.{check['check']}")


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def _planner(fixtures: Fixtures) -> Planner:
    case = fixtures.cases["A"]
    assert case.presets and case.script
    return Planner(fixtures, case.presets.closure, case.script.conflict_window)


@pytest.fixture(scope="module")
def planner(fixtures: Fixtures) -> Planner:
    return _planner(fixtures)


@pytest.fixture(scope="module")
def plan(planner: Planner) -> Plan:
    return planner.rule_only_plan(at("14:07"))


def card(cards: list[Card], card_id: str) -> Card:
    return next(c for c in cards if c.id == card_id)


def test_conflicts_are_the_trains_entering_the_closed_segment(
    plan: Plan,
) -> None:
    expected = read("case-a.json")["conflicts"]
    assert_subset(expected, dump(plan)["conflicts"])


def test_rule_only_plan_matches_case_a(plan: Plan) -> None:
    expected = read("case-a.json")["initialPlan"]
    actual = dump(plan)
    assert actual["at"] == expected["at"]
    assert actual["heldPaths"] == expected["heldPaths"]
    assert {b["id"]: b for b in actual["bundles"]} == {
        b["id"]: b for b in expected["bundles"]
    }
    assert_subset(expected["cards"], actual["cards"])


def test_options_are_ranked_by_cost(plan: Plan) -> None:
    ranked = [(o.id, o.change.kind, o.change.path, o.cost) for o in plan.options]
    assert ranked == [
        ("OPT-3415-P1", "reroute", "BT-P-1432", 42),
        ("OPT-3415-P2", "cancel", None, 360),
        ("OPT-3412-P1", "shortTurn", None, 50),
        ("OPT-47612-P1", "reroute", "BT-G-1638", 118),
        ("OPT-47612-P2", "reroute", "BT-G-1752", 192),
        ("OPT-47612-P3", "cancel", None, 330),
    ]


def test_rejected_relief_gets_the_next_valid_driver(
    planner: Planner, plan: Plan
) -> None:
    expected = read("case-a.json")["alternativeAfterRejection"]
    driver = expected["constraint"]["driver"]
    alternative = planner.alternative(
        plan.cards, "C5", at("14:12"), frozenset({driver})
    )
    assert alternative.withdrawn == []
    [replacement] = alternative.cards
    assert_subset(expected["card"], dump(replacement))


def test_first_freight_path_leaves_the_duty_open(plan: Plan) -> None:
    expected = read("case-b.json")["onFirstPath"]
    held = card(plan.cards, "C4").train
    assert held and held.path == expected["path"]
    c6 = card(plan.cards, expected["card"]["id"])
    assert_subset(expected["card"], dump(c6))
    assert c6.duty and c6.duty.planned_driver
    planned = c6.duty.planned_driver.checks
    for passes in expected["alsoPasses"]:
        assert passes["driver"] == c6.duty.planned_driver.driver
        check = dump(planned[passes["check"]])
        assert check["result"] == "pass"
        assert check["minutes"] == passes["minutes"]


def test_alternative_path_replaces_path_and_driver_cards(
    planner: Planner, plan: Plan, fixtures: Fixtures
) -> None:
    expected = read("case-b.json")["alternative"]
    target = expected["answers"]["target"]
    alternative = planner.alternative(plan.cards, target, at("14:15"))
    assert alternative.withdrawn == []
    path_card, driver_card = alternative.cards
    assert_subset(expected["pathCard"], dump(path_card))
    assert_subset(expected["driverCard"], dump(driver_card))

    keeps = expected["keepsTrain"]
    driver = next(d for d in fixtures.duties.drivers if d.id == keeps["driver"])
    assert driver.duty
    train = next(t for t in driver.duty.trains if t.train == keeps["train"])
    assert driver_card.duty and driver_card.duty.driver == keeps["driver"]
    assert any(
        p.kind == "work" and p.start <= train.departure and p.end >= train.arrival
        for p in driver_card.duty.after
    )


def _with_driver(fixtures: Fixtures, driver: Driver) -> Fixtures:
    drivers = [driver if d.id == driver.id else d for d in fixtures.duties.drivers]
    duties = fixtures.duties.model_copy(update={"drivers": drivers})
    return fixtures.model_copy(update={"duties": duties})


def test_travel_starts_at_sign_on_from_the_sign_on_place(fixtures: Fixtures) -> None:
    livia = next(d for d in fixtures.duties.drivers if d.id == "livia-rossi")
    assert livia.duty and livia.duty.parts
    first, *rest = livia.duty.parts
    duty = livia.duty.model_copy(
        update={
            "sign_on": livia.duty.sign_on.model_copy(update={"place": "SW"}),
            "parts": [first.model_copy(update={"place": "SW"}), *rest],
        }
    )
    planner = _planner(_with_driver(fixtures, livia.model_copy(update={"duty": duty})))
    conflict = next(c for c in planner.conflicts() if c.train == "NSC 47612")
    option = next(
        o for o in planner.options(conflict, at("14:15")) if o.id == "OPT-47612-P2"
    )
    change = planner.duty_change(option, at("14:15"))
    assert change and change.status == "openNoValidRelief"
    livia_result = next(n for n in change.not_proposed if n.driver == "livia-rossi")
    r7 = dump(livia_result.checks["R7"])
    assert (r7["result"], r7["arrival"], r7["takeover"]) == (
        "fail",
        "2027-01-13T18:05",
        "2027-01-13T17:42",
    )


def test_a_relief_without_a_return_service_is_not_verified(
    fixtures: Fixtures,
) -> None:
    services = [
        s.model_copy(update={"last_departure": at("15:00")})
        for s in fixtures.timetable.regular_services
    ]
    timetable = fixtures.timetable.model_copy(update={"regular_services": services})
    planner = _planner(fixtures.model_copy(update={"timetable": timetable}))
    conflict = next(c for c in planner.conflicts() if c.train == "RE 3415")
    [option] = [
        o for o in planner.options(conflict, at("14:07")) if o.id == "OPT-3415-P1"
    ]
    change = planner.duty_change(option, at("14:07"))
    assert change and change.status == "openNoValidRelief"
    corina = next(n for n in change.not_proposed if n.driver == "corina-item")
    assert corina.sign_off is None
    assert {
        c: corina.checks[c].result for c in ("R1", "R2", "R3", "R4")
    } == dict.fromkeys(("R1", "R2", "R3", "R4"), "notVerified")


def test_cancellation_withdraws_the_relief_card(planner: Planner, plan: Plan) -> None:
    alternative = planner.alternative(plan.cards, "C1", at("14:10"))
    [cancel] = alternative.cards
    assert (cancel.id, cancel.replaces, cancel.option) == ("C1b", "C1", "OPT-3415-P2")
    assert cancel.train and cancel.train.kind == "cancel"
    assert alternative.withdrawn == ["C5"]


def test_no_further_alternative_returns_no_cards(planner: Planner, plan: Plan) -> None:
    for target in ("C2", "C3"):
        assert planner.alternative(plan.cards, target, at("14:10")).cards == []


def test_alternative_needs_a_known_card(planner: Planner, plan: Plan) -> None:
    with pytest.raises(KeyError):
        planner.alternative(plan.cards, "C9", at("14:15"))


@pytest.mark.parametrize(
    "test", read("check-tests.json")["tests"], ids=lambda test: test["id"]
)
def test_duty_checks_match_the_boundary_cases(test: dict) -> None:
    driver = Driver.model_validate(test["driver"])
    actual = {k: dump(v) for k, v in duty_checks(driver).items()}
    assert_subset(test["expected"], actual)
