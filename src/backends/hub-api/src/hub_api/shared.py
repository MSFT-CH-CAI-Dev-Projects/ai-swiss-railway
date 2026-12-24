"""The event-package contract that UC-001 hands to UC-002.

The shared fixture root holds data/synthetic/shared/events-0117.json: the
golden packages both demos are tested against, and which role approves which
protected package field. Files are read by fixed names only.
"""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

EVENTS = "events-0117.json"

PackageField = Literal[
    "cause",
    "causeStatus",
    "causeBasis",
    "closedTrackSection",
    "serviceSegment",
    "reopeningForecast",
    "replacement",
]
ApproverRole = Literal["trainController", "replacementBusDispatcher"]

_TIME = r"^([01]\d|2[0-3]):[0-5]\d$"
_STAMP = r"^\d{2}\.\d{2}\.\d{4} ([01]\d|2[0-3]):[0-5]\d$"


class Contract(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
        frozen=True,
    )


class Replacement(Contract):
    stop: str = Field(min_length=1)
    bay: str = Field(pattern=r"^[A-Z]$")
    start: str = Field(alias="from", pattern=_TIME)
    until: str | None = Field(pattern=_TIME)

    @model_validator(mode="after")
    def _ordered(self) -> "Replacement":
        if self.until is not None and self.until <= self.start:
            raise ValueError("A bay must end after it starts.")
        return self


class ServiceSegment(Contract):
    no_trains_between: list[str] = Field(min_length=2, max_length=2)
    through: str | None


class EventPackage(Contract):
    package_id: str = Field(pattern=r"^PKG-\d{4}-[0-9A-Z]+$")
    approved_at: str = Field(pattern=_STAMP)
    approved_by: list[str] = Field(min_length=1)
    cause: str | None
    cause_status: Literal["suspected", "confirmed"]
    cause_basis: list[str]
    closed_track_section: str = Field(min_length=1)
    service_segment: ServiceSegment
    reopening_forecast: str | None = Field(pattern=_STAMP)
    replacement: list[Replacement]
    sources: list[str] = Field(min_length=1)


class PackageApproval(Contract):
    role: ApproverRole
    label: str = Field(min_length=1)
    fields: list[PackageField] = Field(min_length=1)


def changed_fields(now: dict, before: dict | None) -> list[PackageField]:
    """Protected fields that differ from the last accepted package (by alias).

    On the first package a field counts only if it is set.
    """
    if before is not None:
        return [f for f in PackageField.__args__ if now[f] != before[f]]
    return [f for f in PackageField.__args__ if now[f] not in (None, [])]


def required_roles(
    changed: list[PackageField], rules: list[PackageApproval]
) -> list[ApproverRole]:
    return [rule.role for rule in rules if set(rule.fields) & set(changed)]


def check_approvals(rules: list[PackageApproval]) -> None:
    fields = [f for rule in rules for f in rule.fields]
    if sorted(fields) != sorted(PackageField.__args__):
        raise ValueError("Every package field needs exactly one approving role.")
    if len({r.role for r in rules}) != len(rules):
        raise ValueError("Each approving role is listed once.")


def check_package(package: EventPackage, rules: list[PackageApproval]) -> None:
    labels = {r.label for r in rules}
    if not set(package.approved_by) <= labels or len(set(package.approved_by)) != len(
        package.approved_by
    ):
        raise ValueError(f"{package.package_id} names an unknown approver.")


class SharedEvents(Contract):
    incident: str = Field(pattern=r"^CL-\d{4}-\d{2}$")
    packages: list[EventPackage] = Field(min_length=1)
    package_approval: list[PackageApproval]

    @model_validator(mode="after")
    def _consistent(self) -> "SharedEvents":
        check_approvals(self.package_approval)
        ids = [p.package_id for p in self.packages]
        if len(set(ids)) != len(ids):
            raise ValueError("Package IDs must be unique.")
        for package in self.packages:
            check_package(package, self.package_approval)
        return self


def load_shared(root: Path) -> SharedEvents:
    """Read and validate the shared golden fixture, or raise."""
    data = json.loads((root / EVENTS).read_text(encoding="utf-8"))
    return SharedEvents.model_validate(data)
