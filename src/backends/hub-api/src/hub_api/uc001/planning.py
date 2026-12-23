"""Rule-based planning for UC-001.

Pure code, no model: conflicts, ranked path options with fixed-weight costs,
relief eligibility with R1 to R7, replacement-bus rotations, the rule-only
plan and rule-checked alternatives. The planning agent may only choose
among what this module returns.
"""

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from pydantic import Field

from .checks import (
    Availability,
    Check,
    CheckId,
    Result,
    availability,
    break_position,
    minutes,
    not_applicable,
    position,
    qualification,
    rest,
    shift,
    working_time,
)
from .fixtures import (
    Closure,
    Driver,
    DutyPart,
    Fixtures,
    Minute,
    PartKind,
    RoleId,
    Train,
    Window,
)

MINUTE = timedelta(minutes=1)
CHECK_IDS: tuple[CheckId, ...] = ("R1", "R2", "R3", "R4", "R5", "R6", "R7")
RELIEVED: dict[str, str] = {
    "passenger": "standbyUnchangedTimes",
    "freight": "parksTrainInSidingsUnchangedDuty",
}
OWNERS: dict[str, RoleId] = {
    "passenger": "resourceDispatcher",
    "freight": "freightDispatcher",
}


class Conflict(Result):
    train: str
    enters_closed_segment: Minute
    leg_from: str
    leg_to: str


class Stop(Result):
    station: str
    time: Minute
    delay_minutes: int


class ExtraTrain(Result):
    id: str
    start: str = Field(alias="from")
    departure: Minute
    end: str = Field(alias="to")
    arrival: Minute


class TrainChange(Result):
    kind: Literal["reroute", "shortTurn", "cancel"]
    train: str
    path: str | None
    departure: Stop | None
    arrival: Stop | None
    lost_stops: list[str]
    extra_train: ExtraTrain | None


class PathOption(Result):
    id: str
    conflict: str
    change: TrainChange
    cost: int
    solver_rank: int


class PlannedDriver(Result):
    driver: str
    duty: str
    sign_on: Minute | None
    sign_off: Minute | None
    checks: dict[CheckId, Check]
    failed: list[Check]
    after: str | None
    after_place: str | None = Field(
        description="Where a relieved freight driver parks the train."
    )


class ValidRelief(Result):
    driver: str
    option: str
    solver_rank: int
    agent_rank: int | None = None


class NotProposed(Result):
    driver: str
    sign_on: Minute | None
    sign_off: Minute | None
    checks: dict[CheckId, Check]
    failed: list[Check]


class DutyChange(Result):
    status: Literal["changedDuty", "relief", "openNoValidRelief"]
    driver: str | None
    duty: str | None
    option: str | None
    takeover: Minute
    sign_on: Minute | None
    sign_off: Minute | None
    planned_driver: PlannedDriver | None
    after: list[DutyPart]
    checks: dict[CheckId, Check]
    valid: list[ValidRelief]
    not_proposed: list[NotProposed]


class Trip(Result):
    start: str = Field(alias="from")
    departure: Minute
    end: str = Field(alias="to")
    arrival: Minute


class Rotation(Result):
    bus: str
    leaves_depot: Minute
    reaches_first_stop: Minute
    trips: list[Trip]


class BusChange(Result):
    operator: str
    between: list[str]
    headway_minutes: int
    rotations: list[Rotation]


class Card(Result):
    id: str
    bundle: str
    conflict: str | None
    option: str | None
    replaces: str | None = None
    train: TrainChange | None
    duty: DutyChange | None
    buses: BusChange | None


class Bundle(Result):
    id: str
    owner: RoleId
    cards: list[str]


class Alternative(Result):
    """Replacement cards, and old cards that no longer apply to the conflict."""

    cards: list[Card]
    withdrawn: list[str]


class Note(Result):
    """A pick code dropped, or an alternative the solver couldn't offer."""

    conflict: str | None
    code: Literal[
        "unknownOption", "pathRepeated", "unknownRelief", "noFurtherAlternative"
    ]
    value: str


class Plan(Result):
    at: Minute
    conflicts: list[Conflict]
    options: list[PathOption]
    held_paths: list[str]
    cards: list[Card]
    bundles: list[Bundle]
    notes: list[Note] = Field(default_factory=list)


@dataclass(frozen=True)
class Task:
    """Driving a train from a place, for a driver who reaches it by `start`."""

    train: Train
    place: str
    start: datetime
    continues_at: datetime | None
    departure: datetime
    destination: str
    arrival: datetime
    route: str


@dataclass(frozen=True)
class Evaluation:
    driver: Driver
    checks: dict[CheckId, Check]
    parts: list[DutyPart]
    sign_on: datetime | None = None
    sign_off: datetime | None = None

    @property
    def valid(self) -> bool:
        return all(self.checks[c].result == "pass" for c in CHECK_IDS)

    @property
    def failed(self) -> list[Check]:
        return [c for c in self.checks.values() if c.result in {"fail", "notVerified"}]


def _number(train: str) -> str:
    return train.split()[-1]


def _next_id(card_id: str) -> str:
    if card_id[-1].isalpha():
        return card_id[:-1] + chr(ord(card_id[-1]) + 1)
    return card_id + "b"


def _paint(parts: list[DutyPart], new: DutyPart) -> list[DutyPart]:
    kept = []
    for part in parts:
        if part.end <= new.start or part.start >= new.end:
            kept.append(part)
            continue
        if part.start < new.start:
            kept.append(part.model_copy(update={"end": new.start}))
        if part.end > new.end:
            kept.append(part.model_copy(update={"start": new.end}))
    return sorted([*kept, new], key=lambda p: p.start)


def _merge(parts: list[DutyPart]) -> list[DutyPart]:
    merged: list[DutyPart] = []
    for part in parts:
        last = merged[-1] if merged else None
        if (
            last
            and (last.kind, last.place) == (part.kind, part.place)
            and last.end == part.start
        ):
            merged[-1] = last.model_copy(update={"end": part.end})
        else:
            merged.append(part)
    return merged


def _part(kind: PartKind, start: datetime, end: datetime, place: str | None = None):
    return DutyPart(kind=kind, start=start, end=end, place=place)


class Planner:
    def __init__(self, fixtures: Fixtures, closure: Closure, window: Window) -> None:
        self.fx = fixtures
        net = fixtures.network
        self.closure = closure
        self.window = window
        self.segment = next(s for s in net.segments if s.id == closure.segment)
        self.lines = {line.id: line for line in net.lines}
        self.segments = {s.id: s for s in net.segments}
        self.rules = {r.company: r for r in net.duty_rules}
        self.trains = {t.id: t for t in fixtures.timetable.trains}
        self.drivers = fixtures.duties.drivers
        self.by_duty = {d.duty.id: d for d in self.drivers if d.duty}

    # Network helpers

    def _stations(self, line_id: str) -> list[str]:
        segments = [self.segments[s] for s in self.lines[line_id].segments]
        return [segments[0].start, *(s.end for s in segments)]

    def _legs(self, line_id: str, start: str, end: str) -> list[tuple[str, str, str]]:
        stations = self._stations(line_id)
        i, j = stations.index(start), stations.index(end)
        step = 1 if j > i else -1
        segments = self.lines[line_id].segments
        return [
            (segments[min(k, k + step)], stations[k], stations[k + step])
            for k in range(i, j, step)
        ]

    def _running(self, line: str, start: str, end: str, kind: str) -> int:
        return next(
            r.minutes
            for r in self.fx.network.running_times
            if (r.line, r.start, r.end, r.kind) == (line, start, end, kind)
        )

    def _travel(self, use: str, start: str, end: str) -> int | None:
        if start == end:
            return 0
        return next(
            (
                t.minutes
                for t in self.fx.network.travel_times
                if (t.use, t.start, t.end) == (use, start, end)
            ),
            None,
        )

    def _passenger_back(
        self, start: str, end: str, ready: datetime
    ) -> tuple[datetime, datetime] | None:
        for service in self.fx.timetable.regular_services:
            if (service.start, service.end, service.kind) != (start, end, "passenger"):
                continue
            day = service.first_departure.replace(minute=0)
            while day <= service.last_departure:
                for minute in service.departure_minutes:
                    departure = day.replace(minute=minute)
                    if (
                        service.first_departure <= departure <= service.last_departure
                        and departure >= ready
                    ):
                        return departure, departure + service.run_minutes * MINUTE
                day += timedelta(hours=1)
        return None

    # Conflicts and path options

    def conflicts(self) -> list[Conflict]:
        found = []
        for train in self.fx.timetable.trains:
            for a, b in zip(train.calls, train.calls[1:]):
                legs = self._legs(train.line, a.station, b.station)
                ids = [leg[0] for leg in legs]
                if self.segment.id not in ids:
                    continue
                entry = a.time
                for _, start, end in legs[: ids.index(self.segment.id)]:
                    entry += self._running(train.line, start, end, train.kind) * MINUTE
                if self.window.start <= entry <= self.window.until:
                    found.append(
                        Conflict(
                            train=train.id,
                            enters_closed_segment=entry,
                            leg_from=a.station,
                            leg_to=b.station,
                        )
                    )
                break
        return sorted(found, key=lambda c: c.enters_closed_segment)

    def _extra_number(self, train: Train) -> str:
        numbers = next(
            n.numbers
            for n in self.fx.network.extra_train_numbers
            if n.company == train.company
        )
        short_turns = [
            c.train
            for c in self.conflicts()
            if self.trains[c.train].company == train.company
            and c.leg_from != self.trains[c.train].calls[0].station
        ]
        return numbers[short_turns.index(train.id)]

    def options(self, conflict: Conflict, now: datetime) -> list[PathOption]:
        """The conflict's options that can still start at `now`, ranked by cost.

        IDs and ranks are numbered over every option before the time filter,
        so a card's option keeps its ID when an earlier path is no longer
        reachable.
        """
        train = self.trains[conflict.train]
        origin, destination = train.calls[0], train.calls[-1]
        rule = self.rules[train.company]
        weights = self.fx.network.solver_weights
        found: list[tuple[int, TrainChange]] = []
        too_late: set[int] = set()
        if conflict.leg_from == origin.station:
            for path in self.fx.timetable.free_paths:
                if (path.kind, path.start, path.end) != (
                    train.kind,
                    origin.station,
                    destination.station,
                ) or path.departure < origin.time:
                    continue
                takeover = (
                    path.departure - rule.takeover_before_departure_minutes * MINUTE
                )
                if takeover < now:
                    too_late.add(len(found))
                late = minutes(origin.time, path.departure)
                arrival_delay = minutes(destination.time, path.arrival)
                lost = [c.station for c in train.calls[1:-1]]
                change = TrainChange(
                    kind="reroute",
                    train=train.id,
                    path=path.id,
                    departure=Stop(
                        station=origin.station, time=path.departure, delay_minutes=late
                    ),
                    arrival=Stop(
                        station=destination.station,
                        time=path.arrival,
                        delay_minutes=arrival_delay,
                    ),
                    lost_stops=lost,
                    extra_train=None,
                )
                cost = weights.delay_minute * max(0, late, arrival_delay)
                found.append((cost + weights.lost_stop * len(lost), change))
            lost = [c.station for c in train.calls[1:]]
            found.append(
                (
                    weights.cancellation + weights.lost_stop * len(lost),
                    TrainChange(
                        kind="cancel",
                        train=train.id,
                        path=None,
                        departure=None,
                        arrival=None,
                        lost_stops=lost,
                        extra_train=None,
                    ),
                )
            )
        else:
            turn = next(c for c in train.calls if c.station == conflict.leg_from)
            wait = next(
                t.minutes
                for t in self.fx.network.turnaround_minutes
                if t.station == turn.station
            )
            departure = turn.time + wait * MINUTE
            run = self._running(train.line, turn.station, origin.station, train.kind)
            lost = [c.station for c in train.calls[train.calls.index(turn) + 1 :]]
            change = TrainChange(
                kind="shortTurn",
                train=train.id,
                path=None,
                departure=None,
                arrival=Stop(station=turn.station, time=turn.time, delay_minutes=0),
                lost_stops=lost,
                extra_train=ExtraTrain(
                    id=self._extra_number(train),
                    start=turn.station,
                    departure=departure,
                    end=origin.station,
                    arrival=departure + run * MINUTE,
                ),
            )
            found.append((weights.lost_stop * len(lost) + weights.extra_train, change))
        ranked = sorted(enumerate(found), key=lambda item: (item[1][0], item[0]))
        return [
            PathOption(
                id=f"OPT-{_number(train.id)}-P{rank}",
                conflict=train.id,
                change=change,
                cost=cost,
                solver_rank=rank,
            )
            for rank, (index, (cost, change)) in enumerate(ranked, start=1)
            if index not in too_late
        ]

    def _task(self, option: PathOption) -> Task | None:
        change = option.change
        train = self.trains[change.train]
        lead = self.rules[train.company].takeover_before_departure_minutes * MINUTE
        if change.kind == "reroute":
            path = next(p for p in self.fx.timetable.free_paths if p.id == change.path)
            return Task(
                train=train,
                place=path.start,
                start=path.departure - lead,
                continues_at=None,
                departure=path.departure,
                destination=path.end,
                arrival=path.arrival,
                route=path.line,
            )
        if change.kind == "shortTurn" and change.extra_train and change.arrival:
            extra = change.extra_train
            return Task(
                train=train,
                place=extra.start,
                start=extra.departure - lead,
                continues_at=change.arrival.time,
                departure=extra.departure,
                destination=extra.end,
                arrival=extra.arrival,
                route=train.line,
            )
        return None

    # Drivers

    def _evaluate(
        self, driver: Driver, task: Task, now: datetime, planned: bool
    ) -> Evaluation:
        checks: dict[CheckId, Check] = {
            "R5": qualification(driver, task.train.vehicle_type, task.route)
        }
        duty = driver.duty
        if duty is None:
            # Off-duty call-ins are out of scope: show rest to travel start,
            # availability and position, nothing that needs a new duty.
            travel = self._travel("driver", driver.home or "", task.place)
            checks["R1"] = rest(driver, now, None)
            for check in ("R2", "R3", "R4"):
                checks[check] = not_applicable(check)
            checks["R6"] = availability("offDuty")
            checks["R7"] = position(
                task.place,
                task.start,
                now + travel * MINUTE if travel is not None else None,
            )
            return Evaluation(driver, self._ordered(checks), [])

        rule = self.rules[driver.company]
        start = task.continues_at if planned and task.continues_at else task.start
        on, off = duty.sign_on.time, duty.sign_off.time
        lead = rule.sign_on_before_takeover_minutes * MINUTE
        new_on = on
        state: Availability
        place: str | None
        ready: datetime | None
        if planned:
            # The planned driver is at the train's origin, or arrives with
            # the train at the short-turn station.
            state, place, ready = "onDuty", task.place, task.continues_at or now
        elif start - lead < on:
            travel = self._travel("driver", duty.sign_on.place, task.place)
            needed = start - lead - (travel or 0) * MINUTE
            new_on = min(on, max(needed, now))
            state, place = "earlierSignOn", task.place
            ready = new_on + lead + travel * MINUTE if travel is not None else None
        elif start >= off:
            state, place, ready = "offDuty", duty.sign_off.place, None
        else:
            state, place, ready = self._whereabouts(driver, max(now, on))
        arrival = ready
        if place != task.place and ready is not None:
            travel = self._travel("driver", place or "", task.place)
            arrival = ready + travel * MINUTE if travel is not None else None

        returns = task.destination != duty.sign_off.place
        back = (
            self._passenger_back(
                task.destination,
                duty.sign_off.place,
                task.arrival + self.fx.network.min_connection_minutes * MINUTE,
            )
            if returns
            else None
        )
        end = back[1] if back else task.arrival
        if any(
            t.train != task.train.id and t.departure < end and t.arrival > start
            for t in duty.trains
        ):
            state = "busy"
        checks["R6"] = availability(state)
        checks["R7"] = position(task.place, task.start, arrival)
        if returns and back is None:
            # No return service: the new sign-off is unknown, so R1 to R4
            # can't pass.
            before = minutes(driver.last_sign_off, new_on)
            checks["R1"] = Check(
                check="R1",
                result="notVerified",
                before_minutes=before,
                measured_to=new_on,
            )
            for check in ("R2", "R3", "R4"):
                checks[check] = Check(check=check, result="notVerified")
            return Evaluation(driver, self._ordered(checks), [], new_on, None)

        new_off = (
            off if end <= off else end + rule.sign_off_after_arrival_minutes * MINUTE
        )
        parts = self._changed_parts(driver, task, start, end, back, new_on, new_off)
        checks["R1"] = rest(driver, new_on, new_off)
        checks["R2"] = shift(new_on, new_off)
        checks["R3"] = working_time(new_on, new_off, parts)
        checks["R4"] = break_position(new_on, new_off, parts)
        return Evaluation(driver, self._ordered(checks), parts or [], new_on, new_off)

    def _whereabouts(
        self, driver: Driver, moment: datetime
    ) -> tuple[Availability, str | None, datetime | None]:
        """State, place and time from which a driver can travel at `moment`.

        A driver on one of their trains travels from its destination when it
        arrives. An unknown place gives no time, so R7 is «not verified».
        """
        duty = driver.duty
        assert duty is not None
        if moment == duty.sign_on.time:
            current = next((p for p in duty.parts or [] if p.start == moment), None)
            state = "standby" if current and current.kind == "standby" else "onDuty"
            return state, duty.sign_on.place, moment
        current = next((p for p in duty.parts or [] if p.start <= moment < p.end), None)
        if current is None:
            return "onDuty", None, None
        if current.kind == "standby":
            return "standby", current.place, moment
        if current.place:
            return "onDuty", current.place, moment
        driving = next(
            (t for t in duty.trains if t.departure <= moment < t.arrival), None
        )
        if driving:
            return "onDuty", driving.end, driving.arrival
        return "onDuty", None, None

    @staticmethod
    def _ordered(checks: dict[CheckId, Check]) -> dict[CheckId, Check]:
        return {c: checks[c] for c in CHECK_IDS}

    def _changed_parts(
        self,
        driver: Driver,
        task: Task,
        start: datetime,
        end: datetime,
        back: tuple[datetime, datetime] | None,
        new_on: datetime,
        new_off: datetime,
    ) -> list[DutyPart] | None:
        duty = driver.duty
        if duty is None or duty.parts is None:
            return None
        on, off = duty.sign_on.time, duty.sign_off.time
        displaced = [
            p
            for p in duty.parts
            if p.kind == "break" and p.start < end and p.end > start
        ]
        parts: list[DutyPart] = []
        for part in duty.parts:
            if part in displaced:
                previous = parts[-1] if parts else None
                part = part.model_copy(
                    update={
                        "kind": previous.kind if previous else "work",
                        "place": previous.place if previous else None,
                    }
                )
            parts.append(part)
        if new_on < on:
            parts = _paint(parts, _part("work", new_on, start))
            if end < on:
                parts = _paint(parts, _part("standby", end, on, duty.sign_on.place))
        if off < start:
            parts = _paint(parts, _part("standby", off, start, duty.sign_off.place))
        parts = _paint(parts, _part("work", start, task.arrival))
        if back:
            parts = _paint(
                parts, _part("standby", task.arrival, back[0], task.destination)
            )
            parts = _paint(parts, _part("passenger", back[0], back[1]))
        if new_off > max(off, end):
            parts = _paint(parts, _part("work", end, new_off))
        for moved in displaced:
            length = moved.end - moved.start
            clash = any(
                t.train != task.train.id
                and t.departure < end + length
                and t.arrival > end
                for t in duty.trains
            )
            if end + length <= new_off and not clash:
                parts = _paint(
                    parts, _part("break", end, end + length, duty.sign_off.place)
                )
        return _merge(parts)

    def _conflict_drivers(self) -> set[str]:
        return {self.by_duty[self.trains[c.train].duty].id for c in self.conflicts()}

    def _candidates(
        self, option: PathOption, now: datetime
    ) -> tuple[Evaluation, list[Evaluation]] | None:
        task = self._task(option)
        if task is None:
            return None
        planned = self.by_duty[task.train.duty]
        busy = self._conflict_drivers()
        pool = [
            d
            for d in self.drivers
            if d.company == task.train.company and d.id not in busy
        ]
        return (
            self._evaluate(planned, task, now, planned=True),
            [self._evaluate(d, task, now, planned=False) for d in pool],
        )

    def _relief_ids(self, conflict: str, now: datetime) -> dict[tuple[str, str], str]:
        """Relief option IDs per (path option, driver), before any constraint."""
        ids: dict[tuple[str, str], str] = {}
        preference = self.fx.network.relief_preference
        conflict_ = next(c for c in self.conflicts() if c.train == conflict)
        for option in self.options(conflict_, now):
            found = self._candidates(option, now)
            if not found or found[0].valid:
                continue
            for evaluation in self._rank([e for e in found[1] if e.valid], preference):
                ids[(option.id, evaluation.driver.id)] = (
                    f"OPT-{_number(conflict)}-R{len(ids) + 1}"
                )
        return ids

    @staticmethod
    def _rank(valid: list[Evaluation], preference: list[str]) -> list[Evaluation]:
        return sorted(
            valid,
            key=lambda e: (
                preference.index(e.driver.duty.kind) if e.driver.duty else 99,
                e.driver.name,
            ),
        )

    def duty_change(
        self,
        option: PathOption,
        now: datetime,
        excluded: frozenset[str] = frozenset(),
        order: Sequence[str] = (),
    ) -> DutyChange | None:
        """The duty change an option needs, with the valid reliefs ranked.

        `order` is the agent's ranking of relief option IDs. Unknown IDs are
        ignored, and valid reliefs it leaves out follow in solver order.
        """
        task = self._task(option)
        found = self._candidates(option, now)
        if task is None or found is None:
            return None
        kind = task.train.kind
        planned, candidates = found
        if planned.valid:
            return DutyChange(
                status="changedDuty",
                driver=planned.driver.id,
                duty=planned.driver.duty.id if planned.driver.duty else None,
                option=None,
                takeover=task.start,
                sign_on=planned.sign_on,
                sign_off=planned.sign_off,
                planned_driver=None,
                after=planned.parts,
                checks=planned.checks,
                valid=[],
                not_proposed=[],
            )
        ids = self._relief_ids(option.conflict, now)
        shown = [e for e in candidates if e.driver.id not in excluded]
        valid = self._rank(
            [e for e in shown if e.valid], self.fx.network.relief_preference
        )
        relief_id = {e.driver.id: ids[(option.id, e.driver.id)] for e in valid}
        ranked = [e for i in order for e in valid if relief_id[e.driver.id] == i]
        ranked += [e for e in valid if e not in ranked]
        agent_rank = {e.driver.id: r for r, e in enumerate(ranked, start=1)}
        chosen = ranked[0] if ranked else None
        planned_driver = planned.driver
        return DutyChange(
            status="relief" if chosen else "openNoValidRelief",
            driver=chosen.driver.id if chosen else None,
            duty=chosen.driver.duty.id if chosen and chosen.driver.duty else None,
            option=ids[(option.id, chosen.driver.id)] if chosen else None,
            takeover=task.start,
            sign_on=chosen.sign_on if chosen else None,
            sign_off=chosen.sign_off if chosen else None,
            planned_driver=PlannedDriver(
                driver=planned_driver.id,
                duty=planned_driver.duty.id if planned_driver.duty else "",
                sign_on=planned.sign_on,
                sign_off=planned.sign_off,
                checks=planned.checks,
                failed=planned.failed,
                after=RELIEVED[kind] if chosen else None,
                after_place=task.place if chosen and kind == "freight" else None,
            ),
            after=chosen.parts if chosen else [],
            checks=chosen.checks if chosen else {},
            valid=[
                ValidRelief(
                    driver=e.driver.id,
                    option=relief_id[e.driver.id],
                    solver_rank=i,
                    agent_rank=agent_rank[e.driver.id] if order else None,
                )
                for i, e in enumerate(valid, start=1)
            ],
            not_proposed=[
                NotProposed(
                    driver=e.driver.id,
                    sign_on=e.sign_on,
                    sign_off=e.sign_off,
                    checks=e.checks,
                    failed=e.failed,
                )
                for e in shown
                if not e.valid
            ],
        )

    # Replacement buses

    def buses(self) -> BusChange:
        fleet = self.fx.buses
        first_stop = fleet.depot.near
        other = (
            self.segment.end if self.segment.start == first_stop else self.segment.start
        )
        to_stop = self._travel("bus", fleet.depot.id, first_stop)
        run = self._travel("bus", first_stop, other)
        run_back = self._travel("bus", other, first_stop)
        if to_stop is None or run is None or run_back is None:
            raise ValueError("Bus travel times are missing.")
        headway = fleet.headway_minutes * MINUTE
        turn = fleet.min_turn_minutes * MINUTE
        ready = min(b.available_from for b in fleet.buses)
        first = ready + (to_stop + fleet.boarding_minutes) * MINUTE
        rotations = []
        for index, bus in enumerate(fleet.buses):
            departure = first + index * headway
            leaves = departure - (to_stop + fleet.boarding_minutes) * MINUTE
            if leaves < bus.available_from:
                raise ValueError(f"{bus.id} isn't available for its first trip.")
            trips: list[Trip] = []
            while departure < fleet.service_until:
                arrival = departure + run * MINUTE
                trips.append(
                    Trip(
                        start=first_stop,
                        departure=departure,
                        end=other,
                        arrival=arrival,
                    )
                )
                back = arrival + turn
                if back >= fleet.service_until:
                    break
                home = back + run_back * MINUTE
                trips.append(
                    Trip(start=other, departure=back, end=first_stop, arrival=home)
                )
                departure += len(fleet.buses) * headway
                if departure < home + turn:
                    raise ValueError("The bus rotation can't keep its headway.")
            rotations.append(
                Rotation(
                    bus=bus.id,
                    leaves_depot=leaves,
                    reaches_first_stop=leaves + to_stop * MINUTE,
                    trips=trips,
                )
            )
        return BusChange(
            operator=fleet.operator,
            between=[first_stop, other],
            headway_minutes=fleet.headway_minutes,
            rotations=rotations,
        )

    # Plans

    def _cards_for(
        self,
        option: PathOption,
        now: datetime,
        path_id: str,
        driver_id: str | None,
        duty: DutyChange | None,
    ) -> tuple[Card, Card | None]:
        bundle = f"B-{_number(option.conflict)}"
        attached = duty if duty and duty.status == "changedDuty" else None
        path_card = Card(
            id=path_id,
            bundle=bundle,
            conflict=option.conflict,
            option=option.id,
            train=option.change,
            duty=attached,
            buses=None,
        )
        driver_card = None
        if duty and not attached and driver_id:
            driver_card = Card(
                id=driver_id,
                bundle=bundle,
                conflict=option.conflict,
                option=option.id,
                train=None,
                duty=duty,
                buses=None,
            )
        return path_card, driver_card

    def rule_only_plan(self, now: datetime) -> Plan:
        return self.plan(now)

    def plan(
        self,
        now: datetime,
        picks: Mapping[str, str] | None = None,
        relief_orders: Mapping[str, Sequence[str]] | None = None,
    ) -> Plan:
        """Cards and bundles for one option per conflict.

        Without `picks` this is the rule-only plan: the top-ranked option whose
        path no earlier conflict uses. With `picks` (conflict train → option
        ID, the agent's choice), a pick the solver didn't offer or a path used
        twice is dropped with a note, and that conflict gets no card.
        `relief_orders` maps a conflict to the agent's ranking of relief IDs.
        """
        conflicts = self.conflicts()
        all_options: list[PathOption] = []
        chosen: list[PathOption] = []
        notes: list[Note] = []
        used: set[str] = set()
        for conflict in conflicts:
            options = self.options(conflict, now)
            all_options += options
            if picks is None:
                option = next(o for o in options if o.change.path not in used)
            else:
                pick = picks.get(conflict.train)
                option = next((o for o in options if o.id == pick), None)
                if option is None:
                    notes.append(
                        Note(
                            conflict=conflict.train,
                            code="unknownOption",
                            value=pick or "",
                        )
                    )
                    continue
                if option.change.path in used:
                    notes.append(
                        Note(
                            conflict=conflict.train,
                            code="pathRepeated",
                            value=option.id,
                        )
                    )
                    continue
            if option.change.path:
                used.add(option.change.path)
            chosen.append(option)

        def kind(option: PathOption) -> str:
            return self.trains[option.conflict].kind

        needs_buses = any(
            kind(o) == "passenger"
            and set(o.change.lost_stops) & {self.segment.start, self.segment.end}
            for o in chosen
        )
        duties: dict[str, DutyChange | None] = {}
        assigned: set[str] = set()
        for option in chosen:
            order = (relief_orders or {}).get(option.conflict, ())
            duty = self.duty_change(option, now, frozenset(assigned), order)
            duties[option.id] = duty
            if duty and duty.driver:
                assigned.add(duty.driver)
            offered = {v.option for v in duty.valid} if duty else set()
            notes += [
                Note(conflict=option.conflict, code="unknownRelief", value=i)
                for i in order
                if i not in offered
            ]
        order: list[PathOption | None] = [o for o in chosen if kind(o) == "passenger"]
        order += [None] if needs_buses else []
        order += [o for o in chosen if kind(o) == "freight"]
        number = 0
        path_cards: list[Card] = []
        for option in order:
            number += 1
            if option is None:
                path_cards.append(
                    Card(
                        id=f"C{number}",
                        bundle="B-BUS",
                        conflict=None,
                        option="OPT-BUS-P1",
                        train=None,
                        duty=None,
                        buses=self.buses(),
                    )
                )
                continue
            card, _ = self._cards_for(
                option, now, f"C{number}", None, duties[option.id]
            )
            path_cards.append(card)
        driver_cards: list[Card] = []
        for option in chosen:
            duty = duties[option.id]
            if duty is None or duty.status == "changedDuty":
                continue
            number += 1
            path_id = next(c.id for c in path_cards if c.option == option.id)
            _, driver = self._cards_for(option, now, path_id, f"C{number}", duty)
            if driver:
                driver_cards.append(driver)
        cards = path_cards + driver_cards
        members: dict[str, list[str]] = {}
        owners: dict[str, RoleId] = {}
        for card in cards:
            members.setdefault(card.bundle, []).append(card.id)
            owners[card.bundle] = (
                "replacementBusDispatcher"
                if card.conflict is None
                else OWNERS[self.trains[card.conflict].kind]
            )
        return Plan(
            at=now,
            conflicts=conflicts,
            options=all_options,
            held_paths=[o.change.path for o in chosen if o.change.path],
            cards=cards,
            bundles=[
                Bundle(id=b, owner=owners[b], cards=ids) for b, ids in members.items()
            ],
            notes=notes,
        )

    def alternative(
        self,
        cards: list[Card],
        target: str,
        now: datetime,
        exclude_drivers: frozenset[str] = frozenset(),
        exclude_paths: frozenset[str] = frozenset(),
        issued: Collection[str] = (),
    ) -> Alternative:
        """Rule-checked replacement cards for a rejected card or an alternative request.

        A driver card gets the next valid relief for the same path option. A
        path card gets the next path option of its conflict that uses no path
        held by another conflict, with a new driver card if it needs one. No
        cards means the solver has no further alternative.
        """
        card = next((c for c in cards if c.id == target), None)
        if card is None:
            raise KeyError(f"Unknown card {target}.")
        if card.conflict is None or card.option is None:
            return Alternative(cards=[], withdrawn=[])
        conflict = next(c for c in self.conflicts() if c.train == card.conflict)
        options = self.options(conflict, now)
        every = self.options(conflict, datetime.min)
        current = next(o for o in every if o.id == card.option)
        elsewhere = {
            c.duty.driver
            for c in cards
            if c.duty and c.duty.driver and c.conflict != card.conflict
        }
        if card.train is None and card.duty:
            if current not in options:
                return Alternative(cards=[], withdrawn=[])
            excluded = set(exclude_drivers) | elsewhere
            if card.duty.driver:
                excluded.add(card.duty.driver)
            duty = self.duty_change(current, now, frozenset(excluded))
            if duty is None:
                return Alternative(cards=[], withdrawn=[])
            replacement = card.model_copy(
                update={"id": _next_id(card.id), "replaces": card.id, "duty": duty}
            )
            return Alternative(cards=[replacement], withdrawn=[])
        held = {
            c.train.path
            for c in cards
            if c.train and c.train.path and c.conflict != card.conflict
        }
        following = [
            o
            for o in options
            if o.solver_rank > current.solver_rank
            and o.change.path not in held
            and o.change.path not in exclude_paths
        ]
        if not following:
            return Alternative(cards=[], withdrawn=[])
        option = following[0]
        old_driver = next(
            (c for c in cards if c.conflict == card.conflict and c.train is None), None
        )
        free = 1 + max(
            int(re.sub(r"\D", "", i)) for i in {*issued, *(c.id for c in cards)}
        )
        path_card, driver_card = self._cards_for(
            option,
            now,
            _next_id(card.id),
            _next_id(old_driver.id) if old_driver else f"C{free}",
            self.duty_change(option, now, frozenset(exclude_drivers | elsewhere)),
        )
        replaced = [path_card.model_copy(update={"replaces": card.id})]
        withdrawn: list[str] = []
        if driver_card:
            replaces = old_driver.id if old_driver else None
            replaced.append(driver_card.model_copy(update={"replaces": replaces}))
        elif old_driver:
            withdrawn.append(old_driver.id)
        return Alternative(cards=replaced, withdrawn=withdrawn)
