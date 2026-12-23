"""Rule-based crew suggestions for an alert (spec processing steps 3 and 4)."""

from typing import Literal

from pydantic import Field

from .checks import Result
from .events import VisionReport
from .fixtures import Case, Fixtures, Minute, Skill


class RequiredSkill(Result):
    skill: Skill
    start: list[str] = Field(alias="from")
    """Observation or unknown IDs, or record fields for the fallback."""


class Fallback(Result):
    reason: Literal["cannotTell", "invalidOutput", "refused", "timeout", "unavailable"]
    skills: list[RequiredSkill]


class CrewRow(Result):
    crew: str
    result: Literal["suggested", "excluded", "notNeeded"]
    rank: int | None
    travel_minutes: int | None
    covers: list[Skill]
    unavailable_reason: str | None


class CrewList(Result):
    at: Minute
    access_point: str
    required_skills: list[RequiredSkill]
    rows: list[CrewRow]
    uncovered_skills: list[Skill]


def _add(found: dict[Skill, list[str]], skill: Skill, source: str) -> None:
    sources = found.setdefault(skill, [])
    if source not in sources:
        sources.append(source)


def _from_vision(fx: Fixtures, report: VisionReport) -> dict[Skill, list[str]]:
    table = fx.skills.from_vision
    by_type = {m.type: m.skill for m in table.observation_types}
    by_object = {m.object: m.skill for m in table.observation_objects}
    by_item = {m.item: m.skill for m in table.unknown_items}
    found: dict[Skill, list[str]] = {}
    for observation in report.observations:
        if observation.type in by_type:
            _add(found, by_type[observation.type], observation.id)
        if observation.object in by_object:
            _add(found, by_object[observation.object], observation.id)
    for unknown in report.cannot_see or []:
        if unknown.item in by_item:
            _add(found, by_item[unknown.item], unknown.id)
    return found


def _from_record(fx: Fixtures, case: Case) -> dict[Skill, list[str]]:
    record = case.alert.model_dump(by_alias=True)
    found: dict[Skill, list[str]] = {}
    for rule in fx.skills.from_record:
        if record[rule.field] in rule.values:
            _add(found, rule.skill, rule.field)
    return found


def fallback(fx: Fixtures, case: Case, report: VisionReport) -> Fallback | None:
    """The record fallback when the model can't tell or its output failed."""
    reason = report.failure or (
        "cannotTell" if report.verdict == "cannotTell" else None
    )
    if reason is None:
        return None
    skills = _from_record(fx, case)
    return Fallback(
        reason=reason,
        skills=[RequiredSkill(skill=k, start=v) for k, v in skills.items()],
    )


def crew_list(fx: Fixtures, case: Case, report: VisionReport) -> CrewList:
    """Suggest available crews by skills covered, then travel time."""
    backup = fallback(fx, case, report)
    required = (
        {s.skill: s.start for s in backup.skills}
        if backup
        else _from_vision(fx, report)
    )
    at = case.alert.raised.replace(second=0)
    point = case.alert.location.access_point
    travel = {
        t.start: t.minutes
        for t in fx.network.travel_times
        if t.use == "crew" and t.end == point
    }
    suggested: list[tuple[int, CrewRow]] = []
    excluded: list[CrewRow] = []
    not_needed: list[CrewRow] = []
    for index, crew in enumerate(fx.crews.crews if required else []):
        away = next((w for w in crew.unavailable if w.start <= at < w.until), None)
        if away:
            excluded.append(
                CrewRow(
                    crew=crew.id,
                    result="excluded",
                    rank=None,
                    travel_minutes=None,
                    covers=[],
                    unavailable_reason=away.reason,
                )
            )
            continue
        covers = [s for s in required if s in crew.skills]
        row = CrewRow(
            crew=crew.id,
            result="suggested" if covers else "notNeeded",
            rank=None,
            travel_minutes=travel.get(crew.base),
            covers=covers,
            unavailable_reason=None,
        )
        if covers:
            suggested.append((index, row))
        else:
            not_needed.append(row)
    ranked = sorted(
        suggested,
        key=lambda item: (
            -len(item[1].covers),
            item[1].travel_minutes if item[1].travel_minutes is not None else 10**6,
            item[0],
        ),
    )
    rows = [
        row.model_copy(update={"rank": rank})
        for rank, (_, row) in enumerate(ranked, start=1)
    ]
    covered = {s for row in rows for s in row.covers}
    return CrewList(
        at=at,
        access_point=point,
        required_skills=[RequiredSkill(skill=k, start=v) for k, v in required.items()],
        rows=[*rows, *excluded, *not_needed],
        uncovered_skills=[s for s in required if s not in covered],
    )
