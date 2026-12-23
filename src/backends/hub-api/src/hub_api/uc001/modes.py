"""Recorded and pre-authored outputs for Replay and Offline (no inference).

Replay plays recorded Live outputs by case, branch and step. A step that
wasn't recorded is reported as such and never borrows another result.
Offline plays outputs written by hand from the spec, labelled pre-authored.
Both go through the same validation as Live output.
"""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from .agent import AgentPlan, ReasonConstraint
from .events import Id
from .vision import VisionOutput

CaseId = Literal["A", "C", "D"]
PRE_AUTHORED = "preAuthored"


class Recording(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, extra="forbid", frozen=True, validate_by_name=True
    )


class RecordedVision(Recording):
    case: CaseId
    branch: Literal["scenario"]
    step: Literal["vision"]
    run: Id
    output: VisionOutput


class RecordedPlan(Recording):
    case: CaseId
    branch: Literal["scenario"]
    step: Literal["plan"]
    run: Id
    output: AgentPlan


class RecordedConstraint(Recording):
    """The agent's reading of a preset reason; the branch is the preset's ID."""

    case: CaseId
    branch: Id
    step: Literal["constraint"]
    run: Id
    output: ReasonConstraint


RecordedRun = Annotated[
    RecordedVision | RecordedPlan | RecordedConstraint, Field(discriminator="step")
]


class Manifest(Recording):
    fixture_version: str
    runs: list[RecordedRun] = Field(max_length=200)


class OfflineVision(Recording):
    run: Literal["preAuthored"]
    cases: dict[CaseId, VisionOutput]


class OfflinePlan(Recording):
    """Initial choices per case and constraints per preset reason."""

    run: Literal["preAuthored"]
    cases: dict[CaseId, AgentPlan]
    reasons: dict[Id, ReasonConstraint]


class Recordings:
    def __init__(self, root: Path, version: str) -> None:
        manifest = Manifest.model_validate(_read(root / "replay" / "manifest.json"))
        if manifest.fixture_version != version:
            raise ValueError("The Replay manifest belongs to other fixtures.")
        keys = [(r.case, r.branch, r.step) for r in manifest.runs]
        if len(keys) != len(set(keys)):
            raise ValueError("The Replay manifest records a step twice.")
        self.replay = {(r.case, r.branch, r.step): r for r in manifest.runs}
        self.offline = OfflineVision.model_validate(
            _read(root / "offline" / "vision.json")
        )
        self.offline_plans = OfflinePlan.model_validate(
            _read(root / "offline" / "plan.json")
        )

    def recorded_vision(self, case: str) -> RecordedVision | None:
        found = self.replay.get((case, "scenario", "vision"))  # type: ignore[arg-type]
        return found if isinstance(found, RecordedVision) else None

    def recorded_plan(self, case: str) -> RecordedPlan | None:
        found = self.replay.get((case, "scenario", "plan"))  # type: ignore[arg-type]
        return found if isinstance(found, RecordedPlan) else None

    def recorded_constraint(self, case: str, preset: str) -> RecordedConstraint | None:
        found = self.replay.get((case, preset, "constraint"))  # type: ignore[arg-type]
        return found if isinstance(found, RecordedConstraint) else None

    def offline_vision(self, case: str) -> VisionOutput:
        return self.offline.cases[case]  # type: ignore[index]

    def offline_plan(self, case: str) -> AgentPlan | None:
        return self.offline_plans.cases.get(case)  # type: ignore[call-overload]

    def offline_constraint(self, preset: str) -> ReasonConstraint | None:
        return self.offline_plans.reasons.get(preset)


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))
