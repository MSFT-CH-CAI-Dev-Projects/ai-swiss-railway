"""The facts a UC-001 screen shows about one case, read from the fixtures.

The sheet holds runtime fixtures only, never expected results or device data
beyond the alert record, and says whether the approved still exists. The
frontend takes scenario times for people's actions from the script, so the
incident follows the worked example's clock.
"""

from typing import Any

from pydantic import Field

from .checks import Result
from .fixtures import (
    Case,
    Fixtures,
    Minute,
    Perspective,
    Presets,
    RoleId,
    Skill,
    StepKind,
)


class SheetRole(Result):
    id: RoleId
    person: str
    company: str
    perspective: Perspective


class SheetCrew(Result):
    id: str
    base: str
    skills: list[Skill]
    away_until: Minute | None
    away_place: str | None


class SheetStation(Result):
    id: str
    name: str


class SheetSegment(Result):
    id: str
    start: str = Field(alias="from")
    end: str = Field(alias="to")


class SheetStep(Result):
    at: Minute
    kind: StepKind
    role: RoleId | None
    target: str | None


class CaseSheet(Result):
    id: str
    fixture_version: str
    start: Minute
    alert: dict[str, Any]
    snapshot_available: bool
    roles: list[SheetRole]
    crews: list[SheetCrew]
    stations: list[SheetStation]
    segments: list[SheetSegment]
    presets: Presets | None
    steps: list[SheetStep]


def case_sheet(fx: Fixtures, case: Case, snapshot_available: bool) -> CaseSheet:
    names = {s.id: s.name for s in fx.network.stations}
    companies = {c.id: c.name for c in fx.network.companies}
    at = case.alert.raised.replace(second=0)
    crews = []
    for crew in fx.crews.crews:
        away = next((w for w in crew.unavailable if w.start <= at < w.until), None)
        crews.append(
            SheetCrew(
                id=crew.id,
                base=names.get(crew.base, crew.base),
                skills=crew.skills,
                away_until=away.until if away else None,
                away_place=names.get(away.place, away.place)
                if away and away.place
                else None,
            )
        )
    return CaseSheet(
        id=case.id,
        fixture_version=fx.network.fixture_version,
        start=at,
        alert=case.alert.model_dump(mode="json", by_alias=True),
        snapshot_available=snapshot_available,
        roles=[
            SheetRole(
                id=r.id,
                person=r.person,
                company=companies.get(r.company, r.company),
                perspective=r.perspective,
            )
            for r in fx.roles.roles
        ],
        crews=crews,
        stations=[SheetStation(id=s.id, name=s.name) for s in fx.network.stations],
        segments=[
            SheetSegment(id=s.id, start=names[s.start], end=names[s.end])
            for s in fx.network.segments
            if s.start in names and s.end in names
        ],
        presets=case.presets,
        steps=[
            SheetStep(at=s.at, kind=s.kind, role=s.role, target=s.target)
            for s in (case.script.steps if case.script else [])
            if s.kind != "start"
        ],
    )
