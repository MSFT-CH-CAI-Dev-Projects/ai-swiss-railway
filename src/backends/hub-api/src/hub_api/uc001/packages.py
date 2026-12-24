"""Event packages for UC-002 (spec processing step 17).

Code builds the facts from the closure, the vision result, the field report
and the bus bundle of the approved plan, in the English wording of the
contract. The people who own the changed fields approve a draft; an approved
package is never edited, and a later package supersedes its facts.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import Field

from ..shared import PackageField
from .checks import Result
from .events import VisionReport
from .fixtures import Case, Closure, FieldReport, Fixtures, RoleId


class Replacement(Result):
    stop: str
    bay: str
    start: str = Field(alias="from")
    until: str | None


class ServiceSegment(Result):
    no_trains_between: list[str]
    through: str | None


class Facts(Result):
    cause: str | None
    cause_status: Literal["suspected", "confirmed"]
    cause_basis: list[str]
    closed_track_section: str
    service_segment: ServiceSegment
    reopening_forecast: None
    replacement: list[Replacement]
    sources: list[str]


class EventPackage(Result):
    package_id: str
    approved_at: str
    approved_by: list[str]
    cause: str | None
    cause_status: Literal["suspected", "confirmed"]
    cause_basis: list[str]
    closed_track_section: str
    service_segment: ServiceSegment
    reopening_forecast: None
    replacement: list[Replacement]
    sources: list[str]


class Draft(Result):
    package_id: str
    revision: int
    facts: Facts
    changed_fields: list[PackageField]
    required: list[RoleId]
    approvals: dict[RoleId, str]


@dataclass(frozen=True)
class BayEntry:
    id: str
    at: datetime
    station: str
    bay: str
    start: str
    until: str | None


@dataclass(frozen=True)
class BusFacts:
    """Bus facts of the approved plan, kept while the plan is open again."""

    replacement: tuple[Replacement, ...] = ()
    sources: tuple[str, ...] = ()


def assign_bay(bays: list[BayEntry], new: BayEntry) -> list[BayEntry]:
    """Add a bay from its start; an open bay at the same station ends there."""
    ended = [
        b if b.station != new.station or b.until is not None else _until(b, new.start)
        for b in bays
    ]
    return [*ended, new]


def _until(bay: BayEntry, until: str) -> BayEntry:
    return BayEntry(bay.id, bay.at, bay.station, bay.bay, bay.start, until)


def bus_facts(fx: Fixtures, bays: list[BayEntry], bundle: str) -> BusFacts:
    stops = {s.station: s.stop for s in fx.buses.stops}
    if not bays:
        return BusFacts()
    return BusFacts(
        replacement=tuple(
            Replacement(stop=stops[b.station], bay=b.bay, start=b.start, until=b.until)
            for b in bays
        ),
        sources=(
            f"bundle {bundle}",
            *(f"bay assignment {b.at:%H:%M}" for b in bays),
        ),
    )


def facts(
    fx: Fixtures,
    case: Case,
    closure: Closure,
    vision: VisionReport | None,
    report: FieldReport | None,
    buses: BusFacts,
) -> Facts:
    names = {s.id: s.name for s in fx.network.stations}
    wording = {w.line: w.name for w in fx.packages.lines}
    segment = next(s for s in fx.network.segments if s.id == closure.segment)
    line = next(line for line in fx.network.lines if line.id == segment.line)
    ends = _ends(fx, line.id)
    detour = next(
        (
            other
            for other in fx.network.lines
            if other.id != line.id
            and _ends(fx, other.id) == ends
            and any(r.line == other.id for r in fx.timetable.regular_services)
        ),
        None,
    )
    sources = [f"closure {closure.id}"]

    causes = {(c.type, c.object): c for c in fx.packages.causes}
    observation = next(
        (
            o
            for o in (vision.observations if vision else [])
            if (o.type, o.object) in causes
        ),
        None,
    )
    confirmed = (
        report is not None
        and observation is not None
        and any(
            c.target == observation.id and c.status == "confirmed"
            for c in report.confirmations
        )
    )
    if observation and report and confirmed:
        wording_ = causes[(observation.type, observation.object)]
        cause, basis = wording_.confirmed, [f"field report {report.id}"]
        sources.append(f"field report {report.id}")
    elif observation:
        cause = causes[(observation.type, observation.object)].suspected
        basis = [
            f"alert {case.alert.alert_id}",
            f"observation {observation.id}, snapshot {case.device.approved_still}",
            f"closure {closure.id}",
        ]
    else:
        cause, basis = None, [f"alert {case.alert.alert_id}", f"closure {closure.id}"]
    if detour:
        sources.append(f"timetable {wording[detour.id]}")
    sources += buses.sources
    a, b = names[segment.start], names[segment.end]
    return Facts(
        cause=cause,
        cause_status="confirmed" if confirmed else "suspected",
        cause_basis=basis,
        closed_track_section=f"{wording[line.id]}, open line between {a} and {b} "
        "stations",
        service_segment=ServiceSegment(
            no_trains_between=[a, b],
            through=f"{names[ends[0]]} – {names[ends[1]]} via the {detour.via}"
            if detour and detour.via
            else None,
        ),
        reopening_forecast=None,
        replacement=list(buses.replacement),
        sources=sources,
    )


def _ends(fx: Fixtures, line_id: str) -> tuple[str, str]:
    line = next(line for line in fx.network.lines if line.id == line_id)
    segments = {s.id: s for s in fx.network.segments}
    return segments[line.segments[0]].start, segments[line.segments[-1]].end


@dataclass
class PackageBook:
    """Approved packages and the one open draft, replayed with the log."""

    fx: Fixtures
    prefix: str
    approved: list[EventPackage] = field(default_factory=list)
    draft: Draft | None = None
    revisions: int = 0

    def update(self, current: Facts | None) -> None:
        if current is None:
            self.draft = None
            return
        changed = self._changed(current)
        if not changed:
            self.draft = None
            return
        if self.draft and self.draft.facts == current:
            return
        self.revisions += 1
        self.draft = Draft(
            package_id=f"{self.prefix}-{len(self.approved) + 1}",
            revision=self.revisions,
            facts=current,
            changed_fields=changed,
            required=[
                rule.role
                for rule in self.fx.package_approval
                if set(rule.fields) & set(changed)
            ],
            approvals={},
        )

    def _changed(self, current: Facts) -> list[PackageField]:
        now = current.model_dump(by_alias=True)
        if self.approved:
            before = self.approved[-1].model_dump(by_alias=True)
            return [f for f in PackageField.__args__ if now[f] != before[f]]
        return [f for f in PackageField.__args__ if now[f] not in (None, [])]

    def approve(self, role: RoleId, at: datetime) -> None:
        assert self.draft is not None
        approvals = {**self.draft.approvals, role: at.strftime("%d.%m.%Y %H:%M")}
        if set(approvals) < set(self.draft.required):
            self.draft = self.draft.model_copy(update={"approvals": approvals})
            return
        labels = {r.role: r.label for r in self.fx.package_approval}
        self.approved.append(
            EventPackage(
                package_id=self.draft.package_id,
                approved_at=at.strftime("%d.%m.%Y %H:%M"),
                approved_by=[labels[r] for r in self.draft.required],
                **self.draft.facts.model_dump(),
            )
        )
        self.draft = None
