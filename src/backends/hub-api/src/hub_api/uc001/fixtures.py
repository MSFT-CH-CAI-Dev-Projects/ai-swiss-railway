"""Typed, cross-checked runtime fixtures of UC-001.

The fixture root holds only synthetic files from data/synthetic/uc-001/runtime.
Files are read by fixed names, never from a path a request supplies.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    model_validator,
)
from pydantic.alias_generators import to_camel

CASE_IDS = ("A", "C", "D")

LineId = Literal["mountain", "baseTunnel", "valley"]
TrainKind = Literal["passenger", "freight"]
VehicleType = Literal["lumo", "nscLocomotive"]
DutyKind = Literal["train", "reserve", "mixed"]
PartKind = Literal["work", "standby", "break", "passenger"]
Skill = Literal["overheadLine", "treeRemoval", "trackClearance", "trackAndSignalling"]
RoleId = Literal[
    "trainController",
    "onCallCoordinator",
    "resourceDispatcher",
    "replacementBusDispatcher",
    "freightDispatcher",
]
Perspective = Literal["infrastructure", "transport"]
Language = Literal["de", "fr", "it", "en"]
PackageField = Literal[
    "cause",
    "causeStatus",
    "causeBasis",
    "closedTrackSection",
    "serviceSegment",
    "reopeningForecast",
    "replacement",
]
ObservationType = Literal[
    "objectOnOverheadLine", "objectInClearance", "objectBesideTrack", "damageVisible"
]
ObservedObject = Literal["tree", "branch", "rock", "unknownObject"]
UnknownItem = Literal[
    "clearanceNotVisible",
    "wireBehindObject",
    "overheadLineEnergised",
    "overheadLineNotVisible",
    "trackNotVisible",
    "trackBeyond60m",
]
Beat = Literal["normal", "conflict", "proposal", "approval", "after"]
StepKind = Literal[
    "start",
    "visionResult",
    "markContacted",
    "closeSegment",
    "planResult",
    "accept",
    "reject",
    "askAlternative",
    "signOff",
    "confirm",
    "approvePlan",
    "enterFieldReport",
    "assignBay",
    "approvePackage",
]


def _record_time(value: str) -> str:
    datetime.strptime(value, "%d.%m.%Y %H:%M:%S")
    return value


def _clock(value: str) -> str:
    datetime.strptime(value, "%H:%M")
    return value


def _minute(value: datetime) -> datetime:
    # Scenario times are local wall-clock minutes; a zone would break comparisons.
    if value.tzinfo is not None or value.second or value.microsecond:
        raise ValueError("Use a local date-time with minute precision.")
    return value


RecordTime = Annotated[str, AfterValidator(_record_time)]
Minute = Annotated[
    datetime,
    AfterValidator(_minute),
    PlainSerializer(lambda d: d.strftime("%Y-%m-%dT%H:%M"), return_type=str),
]
Clock = Annotated[str, AfterValidator(_clock)]


class Fixture(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, extra="forbid", frozen=True, validate_by_name=True
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _unique(ids: list[str], what: str) -> set[str]:
    _require(len(ids) == len(set(ids)), f"Duplicate {what} ID.")
    return set(ids)


# Network


class Station(Fixture):
    id: str
    name: str
    stop: str


class Line(Fixture):
    id: LineId
    name: str
    via: str | None
    segments: list[str] = Field(min_length=1)


class Segment(Fixture):
    id: str
    line: LineId
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    km_from: float = Field(ge=0)
    km_to: float
    track: Literal["single", "double"]

    @model_validator(mode="after")
    def _forward(self) -> "Segment":
        _require(self.km_to > self.km_from, f"Segment {self.id} has no length.")
        return self


class AccessPoint(Fixture):
    id: str = Field(pattern=r"^Z-\d{2}$")
    segment: str
    km: float


class Detector(Fixture):
    id: str = Field(pattern=r"^TSD-FB-\d{2}$")
    segment: str
    km: float
    access_point: str


class Company(Fixture):
    id: str
    name: str
    kind: Literal[
        "infrastructureManager", "railwayUndertaking", "busOperator", "freightPartner"
    ]


class DutyRule(Fixture):
    company: str
    takeover_before_departure_minutes: int = Field(gt=0)
    sign_on_before_takeover_minutes: int = Field(gt=0)
    sign_off_after_arrival_minutes: int = Field(gt=0)


class RunningTime(Fixture):
    line: LineId
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    kind: TrainKind
    minutes: int = Field(gt=0)


class Turnaround(Fixture):
    station: str
    minutes: int = Field(gt=0)


class TrainNumbers(Fixture):
    company: str
    numbers: list[str] = Field(min_length=1)


class TravelTime(Fixture):
    use: Literal["crew", "driver", "bus"]
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    minutes: int = Field(gt=0)


class SolverWeights(Fixture):
    delay_minute: int = Field(ge=0)
    lost_stop: int = Field(ge=0)
    extra_train: int = Field(ge=0)
    cancellation: int = Field(ge=0)


class Network(Fixture):
    fixture_version: str = Field(min_length=1)
    stations: list[Station]
    lines: list[Line]
    segments: list[Segment]
    access_points: list[AccessPoint]
    detectors: list[Detector]
    companies: list[Company]
    duty_rules: list[DutyRule]
    relief_preference: list[DutyKind]
    solver_weights: SolverWeights
    running_times: list[RunningTime]
    turnaround_minutes: list[Turnaround]
    min_connection_minutes: int = Field(ge=0)
    extra_train_numbers: list[TrainNumbers]
    travel_times: list[TravelTime]


# Timetable and duties


class Call(Fixture):
    station: str
    time: Minute


class Train(Fixture):
    id: str
    company: str
    kind: TrainKind
    line: LineId
    unit: str
    vehicle_type: VehicleType
    duty: str
    calls: list[Call] = Field(min_length=2)


class RegularService(Fixture):
    id: str
    company: str
    kind: TrainKind
    line: LineId
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    departure_minutes: list[int] = Field(min_length=1)
    run_minutes: int = Field(gt=0)
    first_departure: Minute
    last_departure: Minute


class FreePath(Fixture):
    id: str = Field(pattern=r"^BT-[PG]-\d{4}$")
    line: LineId
    kind: TrainKind
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    departure: Minute
    arrival: Minute

    @model_validator(mode="after")
    def _named_after_departure(self) -> "FreePath":
        _require(
            self.id.endswith(self.departure.strftime("%H%M"))
            and self.arrival > self.departure,
            f"Path {self.id} doesn't match its times.",
        )
        return self


class Timetable(Fixture):
    date: str
    trains: list[Train]
    regular_services: list[RegularService]
    free_paths: list[FreePath]


class Qualifications(Fixture):
    licence: Literal["B"]
    vehicle_types: list[VehicleType]
    routes: list[LineId]


class TimeAndPlace(Fixture):
    time: Minute
    place: str


class DutyPart(Fixture):
    kind: PartKind
    start: Minute = Field(alias="from")
    end: Minute = Field(alias="to")
    place: str | None


class DutyTrain(Fixture):
    train: str
    start: str = Field(alias="from")
    end: str = Field(alias="to")
    departure: Minute
    arrival: Minute


class Duty(Fixture):
    id: str = Field(pattern=r"^[PRDNT]-\d{2}$")
    kind: DutyKind
    sign_on: TimeAndPlace
    sign_off: TimeAndPlace
    parts: list[DutyPart] | None = Field(
        description="None means the duty's break data is missing."
    )
    trains: list[DutyTrain]

    @model_validator(mode="after")
    def _timed_parts(self) -> "Duty":
        _require(self.sign_on.time < self.sign_off.time, f"Duty {self.id} is empty.")
        if self.parts is not None:
            _require(bool(self.parts), f"Duty {self.id} has no parts.")
            _require(
                self.parts[0].start == self.sign_on.time
                and self.parts[-1].end == self.sign_off.time,
                f"Duty {self.id} parts don't span sign-on to sign-off.",
            )
            for part, following in zip(self.parts, self.parts[1:]):
                _require(
                    part.start < part.end and part.end == following.start,
                    f"Duty {self.id} parts aren't contiguous.",
                )
        for train in self.trains:
            _require(
                self.sign_on.time <= train.departure < train.arrival
                and train.arrival <= self.sign_off.time,
                f"Duty {self.id} drives {train.train} outside its shift.",
            )
        return self


class Driver(Fixture):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)+$")
    name: str
    company: str
    home: str | None
    qualifications: Qualifications
    last_sign_off: Minute
    next_sign_on: Minute
    duty: Duty | None

    @model_validator(mode="after")
    def _ordered(self) -> "Driver":
        if self.duty:
            _require(
                self.last_sign_off < self.duty.sign_on.time
                and self.duty.sign_off.time < self.next_sign_on,
                f"Driver {self.id} has overlapping duties.",
            )
        else:
            _require(
                self.last_sign_off < self.next_sign_on and self.home is not None,
                f"Off-duty driver {self.id} needs a home and a rest period.",
            )
        return self


class Duties(Fixture):
    date: str
    drivers: list[Driver]


# Crews, buses, skills and roles


class Unavailability(Fixture):
    start: Minute = Field(alias="from")
    until: Minute
    reason: Literal["restAfterNightJob", "atOtherSite"]
    place: str | None


class Crew(Fixture):
    id: str = Field(pattern=r"^F[OLS]-(FB|BR|VD)-\d$")
    base: str
    skills: list[Skill] = Field(min_length=1)
    unavailable: list[Unavailability]


class Crews(Fixture):
    crews: list[Crew]


class Bus(Fixture):
    id: str
    available_from: Minute


class Depot(Fixture):
    id: str
    name: str
    near: str


class BusStop(Fixture):
    station: str
    stop: str
    bays: list[str]


class Buses(Fixture):
    operator: str
    depot: Depot
    buses: list[Bus] = Field(min_length=1)
    boarding_minutes: int = Field(ge=0)
    min_turn_minutes: int = Field(ge=0)
    headway_minutes: int = Field(gt=0)
    service_until: Minute
    stops: list[BusStop] = Field(min_length=2)


class TypeSkill(Fixture):
    type: ObservationType
    skill: Skill


class ObjectSkill(Fixture):
    object: ObservedObject
    skill: Skill


class UnknownSkill(Fixture):
    item: UnknownItem
    skill: Skill


class VisionSkills(Fixture):
    observation_types: list[TypeSkill]
    observation_objects: list[ObjectSkill]
    unknown_items: list[UnknownSkill]


class RecordSkill(Fixture):
    field: Literal["overheadLineContact", "objectClass", "gaugeIntrusion"]
    values: list[str] = Field(min_length=1)
    skill: Skill


class Skills(Fixture):
    skills: list[Skill]
    from_vision: VisionSkills
    from_record: list[RecordSkill]


class LineWording(Fixture):
    line: LineId
    name: str = Field(min_length=1)


class CauseWording(Fixture):
    type: ObservationType
    object: ObservedObject
    suspected: str = Field(min_length=1)
    confirmed: str = Field(min_length=1)


class PackageWording(Fixture):
    """English wording of the event-package contract shared with UC-002."""

    language: Literal["en"]
    lines: list[LineWording]
    causes: list[CauseWording]

    @model_validator(mode="after")
    def _complete(self) -> "PackageWording":
        _require(
            sorted(w.line for w in self.lines) == sorted(LineId.__args__),
            "Package wording must name every line once.",
        )
        _unique([f"{c.type}:{c.object}" for c in self.causes], "cause wording")
        return self


class Role(Fixture):
    id: RoleId
    person: str
    company: str
    perspective: Perspective


class PackageApproval(Fixture):
    role: RoleId
    label: str
    fields: list[PackageField] = Field(min_length=1)


class Roles(Fixture):
    roles: list[Role]
    package_approval: list[PackageApproval]

    @model_validator(mode="after")
    def _each_field_has_one_approver(self) -> "Roles":
        fields = [f for rule in self.package_approval for f in rule.fields]
        _require(
            sorted(fields) == sorted(PackageField.__args__),
            "Every package field needs exactly one approving role.",
        )
        return self


# Cases


class AlertLocation(Fixture):
    line: str
    km: float
    track: Literal["single", "double"]
    access_point: str


class Conditions(Fixture):
    light: Literal["day", "dusk", "night"]
    precipitation: str
    wind: str


class Snapshot(Fixture):
    file: str = Field(pattern=r"^tsd-fb-\d{2}-\d{4}\.jpg$")
    taken_at: RecordTime


class Alert(Fixture):
    alert_id: str = Field(pattern=r"^TSD-FB-\d{2}-\d{8}-\d{4}$")
    detector: str
    location: AlertLocation
    raised_at: RecordTime
    event_class: Literal["obstruction", "objectNearTrack"]
    object_class: Literal["vegetation", "rock", "unknown"]
    device_confidence: float = Field(ge=0, le=1)
    gauge_intrusion: Literal["yes", "no", "unknown"]
    overhead_line_contact: Literal["yes", "no", "notEvaluated"]
    conditions: Conditions
    snapshot: Snapshot
    video_retained_on_device: Literal[True]

    @property
    def raised(self) -> datetime:
        return datetime.strptime(self.raised_at, "%d.%m.%Y %H:%M:%S")


class Device(Fixture):
    detector: str
    approved_still: str = Field(pattern=r"^[a-z0-9-]+\.jpg$")
    video_retained_on_device: Literal[True]
    raw_video: str | None


class Closure(Fixture):
    id: str = Field(pattern=r"^CL-\d{4}-\d{2}$")
    segment: str
    start: Minute = Field(alias="from")
    until: None
    decided_by: Literal["trainController"]


class Confirmation(Fixture):
    target: str = Field(pattern=r"^O\d+$")
    status: Literal["confirmed", "resolved"]


class FieldReport(Fixture):
    id: str = Field(pattern=r"^FR-\d{4}-\d{2}$")
    at: Minute
    crew: str
    language: Language
    text: str = Field(min_length=1)
    confirmations: list[Confirmation]


class ReasonPreset(Fixture):
    id: str
    target: str
    language: Language
    text: str = Field(min_length=1)


class BayAssignment(Fixture):
    id: str
    at: Minute
    station: str
    bay: str
    start: Clock = Field(alias="from")
    until: Clock | None


class Presets(Fixture):
    package_prefix: str = Field(pattern=r"^PKG-\d{4}$")
    closure: Closure
    field_report: FieldReport
    rejection_reasons: list[ReasonPreset]
    bay_assignments: list[BayAssignment]


class Window(Fixture):
    start: Minute = Field(alias="from")
    until: Minute


class ScriptStep(Fixture):
    at: Minute
    beat: Beat
    kind: StepKind
    role: RoleId | None
    target: str | None
    reason: str | None = None


class Script(Fixture):
    conflict_window: Window
    recovery_until: Minute
    steps: list[ScriptStep] = Field(min_length=1)

    @model_validator(mode="after")
    def _in_order(self) -> "Script":
        _require(
            all(a.at <= b.at for a, b in zip(self.steps, self.steps[1:])),
            "Script steps are out of order.",
        )
        return self


class Case(Fixture):
    id: Literal["A", "C", "D"]
    alert: Alert
    device: Device
    presets: Presets | None
    script: Script | None


class Fixtures(Fixture):
    network: Network
    timetable: Timetable
    duties: Duties
    crews: Crews
    buses: Buses
    skills: Skills
    roles: Roles
    packages: PackageWording
    cases: dict[str, Case]

    @model_validator(mode="after")
    def _cross_references(self) -> "Fixtures":
        self._check_network()
        self._check_timetable_and_duties()
        self._check_crews_buses_roles()
        for case in self.cases.values():
            self._check_case(case)
        return self

    def _check_network(self) -> None:
        net = self.network
        stations = _unique([s.id for s in net.stations], "station")
        segments = {s.id: s for s in net.segments}
        _unique([s.id for s in net.segments], "segment")
        _unique([line.id for line in net.lines], "line")
        companies = {c.id: c for c in net.companies}
        _unique([c.id for c in net.companies], "company")
        for line in net.lines:
            for segment_id in line.segments:
                _require(
                    segment_id in segments and segments[segment_id].line == line.id,
                    f"Line {line.id} lists an unknown segment.",
                )
        for segment in net.segments:
            _require(
                {segment.start, segment.end} <= stations,
                f"Segment {segment.id} names an unknown station.",
            )
        access = {a.id: a for a in net.access_points}
        _unique([a.id for a in net.access_points], "access point")
        for point in [*net.access_points, *net.detectors]:
            segment = segments.get(point.segment)
            _require(
                segment is not None and segment.km_from <= point.km <= segment.km_to,
                f"{point.id} lies outside its segment.",
            )
        for detector in net.detectors:
            point = access.get(detector.access_point)
            _require(
                point is not None and point.km == detector.km,
                f"Detector {detector.id} has no access point at its km.",
            )
        undertakings = {
            c.id for c in companies.values() if c.kind == "railwayUndertaking"
        }
        _require(
            {r.company for r in net.duty_rules} == undertakings
            and {n.company for n in net.extra_train_numbers} <= undertakings,
            "Duty rules and train numbers must belong to railway undertakings.",
        )
        _require(
            sorted(net.relief_preference) == sorted(DutyKind.__args__),
            "The relief preference must rank every duty kind once.",
        )
        places = stations | set(access) | {self.buses.depot.id}
        for item in [*net.running_times, *net.travel_times]:
            _require(
                {item.start, item.end} <= places,
                "A running or travel time names an unknown place.",
            )
        _require(
            {t.station for t in net.turnaround_minutes} <= stations,
            "A turnaround names an unknown station.",
        )

    def _check_timetable_and_duties(self) -> None:
        net = self.network
        stations = {s.id for s in net.stations}
        companies = {c.id for c in net.companies}
        drivers = self.duties.drivers
        _unique([d.id for d in drivers], "driver")
        duties = {d.duty.id: d for d in drivers if d.duty}
        _unique([d.duty.id for d in drivers if d.duty], "duty")
        for driver in drivers:
            _require(
                driver.company in companies
                and (driver.home is None or driver.home in stations),
                f"Driver {driver.id} names an unknown company or home.",
            )
            if driver.duty:
                places = [driver.duty.sign_on.place, driver.duty.sign_off.place]
                places += [p.place for p in driver.duty.parts or [] if p.place]
                _require(
                    set(places) <= stations,
                    f"Duty {driver.duty.id} names an unknown place.",
                )
        trains = _unique([t.id for t in self.timetable.trains], "train")
        for train in self.timetable.trains:
            _require(
                train.company in companies
                and {c.station for c in train.calls} <= stations,
                f"Train {train.id} names an unknown company or station.",
            )
            _require(
                all(a.time < b.time for a, b in zip(train.calls, train.calls[1:])),
                f"Train {train.id} calls are out of order.",
            )
            driver = duties.get(train.duty)
            _require(
                driver is not None and driver.company == train.company,
                f"Train {train.id} names an unknown duty.",
            )
            first, last = train.calls[0], train.calls[-1]
            _require(
                any(
                    t.train == train.id
                    and (t.start, t.end) == (first.station, last.station)
                    and (t.departure, t.arrival) == (first.time, last.time)
                    for t in driver.duty.trains
                ),
                f"Duty {train.duty} doesn't drive {train.id} as timetabled.",
            )
            quals = driver.qualifications
            _require(
                train.vehicle_type in quals.vehicle_types
                and train.line in quals.routes,
                f"The planned driver of {train.id} isn't qualified for it.",
            )
        for driver in drivers:
            for duty_train in driver.duty.trains if driver.duty else []:
                _require(
                    duty_train.train in trains,
                    f"Duty {driver.duty.id} drives an unknown train.",
                )
        for item in [*self.timetable.regular_services, *self.timetable.free_paths]:
            _require(
                {item.start, item.end} <= stations,
                f"{item.id} names an unknown station.",
            )
        _unique([p.id for p in self.timetable.free_paths], "path")

    def _check_crews_buses_roles(self) -> None:
        stations = {s.id for s in self.network.stations}
        companies = {c.id: c for c in self.network.companies}
        skills = set(self.skills.skills)
        _unique([c.id for c in self.crews.crews], "crew")
        for crew in self.crews.crews:
            _require(
                crew.base in stations and set(crew.skills) <= skills,
                f"Crew {crew.id} names an unknown base or skill.",
            )
            for window in crew.unavailable:
                _require(
                    window.start < window.until
                    and (window.place is None or window.place in stations),
                    f"Crew {crew.id} has an invalid unavailability.",
                )
        buses = self.buses
        operator = companies.get(buses.operator)
        _require(
            operator is not None and operator.kind == "busOperator",
            "The bus operator is unknown.",
        )
        _require(
            buses.depot.near in stations
            and {s.station for s in buses.stops} <= stations,
            "A bus stop or the depot names an unknown station.",
        )
        _unique([b.id for b in buses.buses], "bus")
        roles = _unique([r.id for r in self.roles.roles], "role")
        _require(
            roles == set(RoleId.__args__)
            and all(r.company in companies for r in self.roles.roles),
            "Roles must cover every demo role and name known companies.",
        )
        mapped = {
            m.skill
            for m in [
                *self.skills.from_vision.observation_types,
                *self.skills.from_vision.observation_objects,
                *self.skills.from_vision.unknown_items,
                *self.skills.from_record,
            ]
        }
        _require(mapped <= skills, "The skill table maps to an unknown skill.")

    def _check_case(self, case: Case) -> None:
        net = self.network
        detector = next((d for d in net.detectors if d.id == case.alert.detector), None)
        location = case.alert.location
        _require(
            detector is not None
            and (detector.km, detector.access_point)
            == (location.km, location.access_point),
            f"Case {case.id} alert doesn't match its detector.",
        )
        _require(
            case.device.detector == case.alert.detector
            and case.device.approved_still == case.alert.snapshot.file
            and case.device.raw_video is None,
            f"Case {case.id} device fixture must release only the approved still.",
        )
        _require(
            case.alert.alert_id.startswith(case.alert.detector)
            and case.alert.raised.strftime("%Y%m%d-%H%M") in case.alert.alert_id,
            f"Case {case.id} alert ID doesn't match the record.",
        )
        _require(
            (case.presets is None) == (case.script is None),
            f"Case {case.id} needs both presets and a script, or neither.",
        )
        if case.presets and case.script:
            self._check_script(case.presets, case.script)

    def _check_script(self, presets: Presets, script: Script) -> None:
        segments = {s.id for s in self.network.segments}
        crews = {c.id for c in self.crews.crews}
        stops = {s.station: s.bays for s in self.buses.stops}
        _require(
            presets.closure.segment in segments and presets.field_report.crew in crews,
            "Presets name an unknown segment or crew.",
        )
        for bay in presets.bay_assignments:
            _require(
                bay.bay in stops.get(bay.station, []),
                f"Bay assignment {bay.id} names an unknown bay.",
            )
        _require(
            script.conflict_window.start
            < script.conflict_window.until
            < script.recovery_until,
            "The conflict window must end before the recovery limit.",
        )
        reasons = {r.id for r in presets.rejection_reasons}
        confirmable = {p.id for p in self.timetable.free_paths} | {
            n for numbers in self.network.extra_train_numbers for n in numbers.numbers
        }
        targets: dict[str, set[str]] = {
            "markContacted": crews,
            "closeSegment": {presets.closure.id},
            "enterFieldReport": {presets.field_report.id},
            "assignBay": {b.id for b in presets.bay_assignments},
            "confirm": confirmable,
        }
        patterns = {
            "accept": r"^C\d+b?$",
            "reject": r"^C\d+b?$",
            "askAlternative": r"^C\d+b?$",
            "signOff": r"^B-",
            "approvePackage": r"^PKG-\d{4}-\d$",
        }
        for step in script.steps:
            if step.kind in targets:
                _require(
                    step.target in targets[step.kind],
                    f"Script step {step.kind} names an unknown target.",
                )
            if step.kind in patterns:
                _require(
                    step.target is not None
                    and re.match(patterns[step.kind], step.target) is not None,
                    f"Script step {step.kind} has an invalid target.",
                )
            _require(
                step.reason is None or step.reason in reasons,
                "A script step names an unknown reason preset.",
            )
            _require(
                (step.role is None)
                == (step.kind in {"start", "visionResult", "planResult"}),
                f"Script step {step.kind} needs a person's role exactly when a "
                "person acts.",
            )


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def load_fixtures(root: Path) -> Fixtures:
    """Read and validate every runtime fixture, or raise."""
    cases = {}
    for case_id in CASE_IDS:
        folder = root / "cases" / case_id
        presets = folder / "presets.json"
        script = folder / "script.json"
        cases[case_id] = {
            "id": case_id,
            "alert": _read(folder / "alert.json"),
            "device": _read(folder / "device.json"),
            "presets": _read(presets) if presets.is_file() else None,
            "script": _read(script) if script.is_file() else None,
        }
    return Fixtures.model_validate(
        {
            "network": _read(root / "network.json"),
            "timetable": _read(root / "timetable.json"),
            "duties": _read(root / "duties.json"),
            "crews": _read(root / "crews.json"),
            "buses": _read(root / "buses.json"),
            "skills": _read(root / "skills.json"),
            "roles": _read(root / "roles.json"),
            "packages": _read(root / "packages.json"),
            "cases": cases,
        }
    )
