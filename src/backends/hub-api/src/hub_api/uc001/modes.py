"""Recorded and pre-authored outputs for Replay and Offline (no inference).

Replay plays recorded Live outputs by case, branch and step. A step that
wasn't recorded is reported as such and never borrows another result.
Offline plays outputs written by hand from the spec, labelled pre-authored.
Both go through the same validation as Live output.
"""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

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


class Manifest(Recording):
    fixture_version: str
    runs: list[RecordedVision] = Field(max_length=200)


class OfflineVision(Recording):
    run: Literal["preAuthored"]
    cases: dict[CaseId, VisionOutput]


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

    def recorded_vision(self, case: str) -> RecordedVision | None:
        return self.replay.get((case, "scenario", "vision"))  # type: ignore[arg-type]

    def offline_vision(self, case: str) -> VisionOutput:
        return self.offline.cases[case]  # type: ignore[index]


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))
