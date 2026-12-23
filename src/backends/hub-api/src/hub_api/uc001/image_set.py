"""The UC-001 image set: generated stills with ground truth for the Live evaluation.

The set lives in `data/synthetic/uc-001/evaluation/image-set/`, outside the
deployed image. Each still has the synthetic alert record its detector sent,
which is also the device's own result, and the ground truth from its scene
description. A generated image proves nothing about real detection, so the
evaluation reports counts without a pass mark.
"""

import json
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .fixtures import Alert, Fixture, ObservationType, ObservedObject, UnknownItem
from .vision import jpeg_size

Region = Annotated[list[int], Field(min_length=4, max_length=4)]
OBSTRUCTING = {"objectOnOverheadLine", "objectInClearance"}


class TruthObject(Fixture):
    type: ObservationType
    object: ObservedObject | None
    region: Region


class Hidden(Fixture):
    item: UnknownItem
    region: Region | None


class GroundTruth(Fixture):
    obstruction: bool | None
    judgeable: bool
    objects: list[TruthObject]
    hidden: list[Hidden]
    expected_verdict: Literal["discrepancies", "noDiscrepancyVisible", "cannotTell"]

    @model_validator(mode="after")
    def _consistent(self) -> "GroundTruth":
        blocked = any(o.type in OBSTRUCTING for o in self.objects)
        if not self.judgeable:
            if self.obstruction is not None or self.objects:
                raise ValueError("An unjudgeable still has no obstruction or objects.")
            if self.expected_verdict != "cannotTell":
                raise ValueError("An unjudgeable still expects cannotTell.")
        elif self.obstruction is None or self.obstruction != blocked:
            raise ValueError("Obstruction must match the objects on the line.")
        elif self.expected_verdict == "cannotTell":
            raise ValueError("A judgeable still doesn't expect cannotTell.")
        return self


class Still(Fixture):
    id: str = Field(pattern=r"^IS-\d{2}$")
    record: Alert
    prompt: str = Field(min_length=1)
    ground_truth: GroundTruth
    people_visible: Literal[False]

    @property
    def file(self) -> str:
        return self.record.snapshot.file

    @property
    def device_obstruction(self) -> bool:
        """The device's own result: it raised an obstruction, not a nearby object."""
        return self.record.event_class == "obstruction"


class ImageSet(Fixture):
    people_checked_on: date
    stills: list[Still]

    @model_validator(mode="after")
    def _unique(self) -> "ImageSet":
        for values, what in (
            ([s.id for s in self.stills], "ID"),
            ([s.file for s in self.stills], "file"),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"Duplicate image-set {what}.")
        return self


def load_image_set(folder: Path) -> ImageSet:
    """Read the manifest and check that every still exists and holds its regions."""
    image_set = ImageSet.model_validate(
        json.loads((folder / "image-set.json").read_text("utf-8"))
    )
    for still in image_set.stills:
        width, height = jpeg_size((folder / still.file).read_bytes())
        truth = still.ground_truth
        regions = [o.region for o in truth.objects] + [h.region for h in truth.hidden]
        for x, y, w, h in (r for r in regions if r is not None):
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
                raise ValueError(f"{still.id} has a region outside its still.")
    return image_set
