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
from .explain import MAX_TEXT
from .fixtures import Language, Perspective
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


class RecordedExplanation(Recording):
    """One card's text; the branch is the card's content key, such as "C5b OPT-3415-R2"."""

    case: CaseId
    branch: Id
    step: Literal["explain"]
    language: Language
    perspective: Perspective
    run: Id
    text: str = Field(min_length=1, max_length=MAX_TEXT)


RecordedRun = Annotated[
    RecordedVision | RecordedPlan | RecordedConstraint | RecordedExplanation,
    Field(discriminator="step"),
]


def key(run: RecordedRun) -> tuple[str, ...]:
    """A recording's key: case, branch and step, and for texts their language."""
    base = (run.case, run.branch, run.step)
    if isinstance(run, RecordedExplanation):
        return (*base, run.language, run.perspective)
    return base


class Manifest(Recording):
    fixture_version: str
    runs: list[RecordedRun] = Field(max_length=300)


class OfflineVision(Recording):
    run: Literal["preAuthored"]
    cases: dict[CaseId, VisionOutput]


class OfflinePlan(Recording):
    """Initial choices per case and constraints per preset reason."""

    run: Literal["preAuthored"]
    cases: dict[CaseId, AgentPlan]
    reasons: dict[Id, ReasonConstraint]


OfflineText = Annotated[str, Field(min_length=1, max_length=MAX_TEXT)]


class OfflineExplanations(Recording):
    """Texts per case and card content key, by perspective and language."""

    run: Literal["preAuthored"]
    cases: dict[CaseId, dict[Id, dict[Perspective, dict[Language, OfflineText]]]]


class Recordings:
    def __init__(self, root: Path, version: str) -> None:
        manifest = Manifest.model_validate(_read(root / "replay" / "manifest.json"))
        if manifest.fixture_version != version:
            raise ValueError("The Replay manifest belongs to other fixtures.")
        keys = [key(r) for r in manifest.runs]
        if len(keys) != len(set(keys)):
            raise ValueError("The Replay manifest records a step twice.")
        self.replay = {key(r): r for r in manifest.runs}
        self.offline = OfflineVision.model_validate(
            _read(root / "offline" / "vision.json")
        )
        self.offline_plans = OfflinePlan.model_validate(
            _read(root / "offline" / "plan.json")
        )
        self.offline_texts = OfflineExplanations.model_validate(
            _read(root / "offline" / "explanations.json")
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

    def recorded_explanation(
        self, case: str, card: str, language: str, perspective: str
    ) -> RecordedExplanation | None:
        found = self.replay.get((case, card, "explain", language, perspective))
        return found if isinstance(found, RecordedExplanation) else None

    def offline_explanation(
        self, case: str, card: str, language: str, perspective: str
    ) -> str | None:
        texts = self.offline_texts.cases.get(case, {}).get(card, {})  # type: ignore[call-overload]
        return texts.get(perspective, {}).get(language)


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))
