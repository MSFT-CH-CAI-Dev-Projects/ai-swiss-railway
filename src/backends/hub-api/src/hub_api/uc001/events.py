"""The incident event log the browser sends with every UC-001 request.

People's actions carry the demo role, the target and the revision they
reviewed. Result events carry the typed, language-neutral output of a vision
or planning run. `reason` is a preset ID or text the presenter typed, which
may reach the planning model only as quoted data (decision 0012).
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from .fixtures import (
    Clock,
    Language,
    Minute,
    ObservationType,
    ObservedObject,
    Perspective,
    RoleId,
)
from .fixtures import UnknownItem as UnknownKind

Mode = Literal["live", "replay", "offline"]
PersonKind = Literal[
    "markContacted",
    "closeSegment",
    "enterFieldReport",
    "accept",
    "reject",
    "askAlternative",
    "signOff",
    "confirm",
    "approvePlan",
    "assignBay",
    "approvePackage",
]
ResultKind = Literal["visionResult", "planResult"]
EventKind = PersonKind | ResultKind
Id = Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9 _-]+$")]
Region = Annotated[list[int], Field(min_length=4, max_length=4)]

MAX_EVENTS = 400
REVIEWED = {
    "accept",
    "reject",
    "askAlternative",
    "signOff",
    "confirm",
    "approvePlan",
    "approvePackage",
}


class Payload(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, extra="forbid", frozen=True, validate_by_name=True
    )


class Observation(Payload):
    id: str = Field(pattern=r"^O\d{1,2}$")
    type: ObservationType
    object: ObservedObject | None
    record_field: str | None = Field(max_length=40)
    record_value: str | None = Field(max_length=40)
    region: Region | None
    confidence: Literal["high", "medium", "low"]


class Unknown(Payload):
    id: str = Field(pattern=r"^O\d{1,2}$")
    item: UnknownKind
    record_field: str | None = Field(default=None, max_length=40)
    record_value: str | None = Field(default=None, max_length=40)
    region: Region | None = None


class VisionReport(Payload):
    """A validated vision result, or why the record fallback applies."""

    verdict: Literal["discrepancies", "noDiscrepancyVisible", "cannotTell"] | None
    observations: list[Observation] = Field(max_length=10)
    cannot_see: list[Unknown] | None = Field(max_length=10)
    failure: Literal["invalidOutput", "refused", "timeout", "unavailable"] | None
    mode: Mode
    run: Id
    language: Language
    perspective: Perspective

    @model_validator(mode="after")
    def _consistent(self) -> "VisionReport":
        ids = [o.id for o in self.observations] + [u.id for u in self.cannot_see or []]
        if len(ids) != len(set(ids)):
            raise ValueError("Observation and unknown IDs must be unique.")
        if (self.verdict is None) == (self.failure is None):
            raise ValueError("A vision result has a verdict or a failure.")
        if self.failure and (self.observations or self.cannot_see):
            raise ValueError("A failed vision run has no observations.")
        return self


class Choice(Payload):
    conflict: Id
    option: Id
    relief_order: list[Id] = Field(default_factory=list, max_length=10)
    reason: str | None = Field(default=None, pattern=r"^[a-z][A-Za-z]{0,39}$")


class ExcludeDriver(Payload):
    kind: Literal["excludeDriver"]
    driver: Id


class ExcludePath(Payload):
    kind: Literal["excludePath"]
    path: Id


Constraint = Annotated[ExcludeDriver | ExcludePath, Field(discriminator="kind")]


class PlanReport(Payload):
    """The agent's language-neutral choices; code builds the cards."""

    request: Literal["initial", "alternative"]
    answers: int | None = Field(default=None, ge=1)
    choices: list[Choice] = Field(default_factory=list, max_length=10)
    constraint: Constraint | None = None
    mode: Mode
    run: Id

    @model_validator(mode="after")
    def _consistent(self) -> "PlanReport":
        if (self.request == "alternative") != (self.answers is not None):
            raise ValueError("An alternative names the request it answers.")
        if self.request == "initial" and self.constraint:
            raise ValueError("An initial plan has no constraint.")
        if self.request == "alternative" and self.choices:
            raise ValueError("An alternative comes from the solver, not choices.")
        conflicts = [c.conflict for c in self.choices]
        if len(conflicts) != len(set(conflicts)):
            raise ValueError("One choice per conflict.")
        return self


class BayRequest(Payload):
    station: Id
    bay: str = Field(pattern=r"^[A-Z]$")
    start: Clock = Field(alias="from")
    until: Clock | None = None


class Event(Payload):
    seq: int = Field(ge=1)
    kind: EventKind
    at: Minute
    role: RoleId | None = None
    target: Id | None = None
    revision: int | None = Field(default=None, ge=0)
    reason: str | None = Field(default=None, min_length=1, max_length=300)
    vision: VisionReport | None = None
    plan: PlanReport | None = None
    bay: BayRequest | None = None

    @model_validator(mode="after")
    def _shape(self) -> "Event":
        result = self.kind in ("visionResult", "planResult")
        if result == (self.role is not None):
            raise ValueError("Exactly the person's actions name a role.")
        if (self.kind == "visionResult") != (self.vision is not None):
            raise ValueError("Only a vision result carries vision output.")
        if (self.kind == "planResult") != (self.plan is not None):
            raise ValueError("Only a plan result carries planning output.")
        if self.bay is not None and self.kind != "assignBay":
            raise ValueError("Only a bay assignment carries a bay.")
        if self.reason is not None and self.kind != "reject":
            raise ValueError("Only a rejection has a reason.")
        if (self.kind in REVIEWED or self.kind == "planResult") != (
            self.revision is not None
        ):
            raise ValueError(f"{self.kind} needs the revision it was made for.")
        if self.plan and self.target != self.plan.request:
            raise ValueError("A plan result names its request as target.")
        if self.kind == "approvePlan" and self.target is not None:
            raise ValueError("Plan approval has no target.")
        return self


class Envelope(Payload):
    case_id: Literal["A", "C", "D"]
    mode: Mode
    fixture_version: str = Field(max_length=40)
    events: list[Event] = Field(max_length=MAX_EVENTS)
