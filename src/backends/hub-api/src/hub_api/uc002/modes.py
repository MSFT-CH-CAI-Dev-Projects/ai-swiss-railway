"""Recorded and pre-authored model output for Replay and Offline (no inference).

Each entry is keyed by its operation and a hash of its full canonical input:
for a claim check, the target, the language group and everything the model
sees besides the instructions (the drafts at their current revisions and the
source snapshot). An input without an entry is «not recorded»; nothing borrows
a nearby result. Replay plays recorded Live runs; Offline plays answers written
by hand from the spec, labelled pre-authored. Both go through the same
validation as Live output.
"""

import hashlib
import json
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field

from ..shared import Contract
from .contract import CheckAnswer
from .events import Id, Target
from .fixtures import Language

PRE_AUTHORED = "preAuthored"
Key = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Label = Annotated[str, Field(min_length=1, max_length=60)]


def input_key(
    operation: str, target: Target, language: Language, data: dict[str, Any]
) -> str:
    canonical = json.dumps(
        {"operation": operation, "target": target, "language": language, "input": data},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


class RecordedCheck(Contract):
    """One recorded claim-check call; the label names its scripted step."""

    operation: Literal["check"]
    key: Key
    label: Label
    run: Id
    answer: CheckAnswer


class Manifest(Contract):
    fixture_version: str
    runs: list[RecordedCheck] = Field(max_length=300)


class AuthoredCheck(Contract):
    operation: Literal["check"]
    key: Key
    label: Label
    answer: CheckAnswer


class Offline(Contract):
    fixture_version: str
    run: Literal["preAuthored"]
    checks: list[AuthoredCheck] = Field(max_length=300)


class Recordings:
    def __init__(self, root: Path, version: str) -> None:
        manifest = Manifest.model_validate(_read(root / "replay" / "manifest.json"))
        offline = Offline.model_validate(_read(root / "offline" / "checks.json"))
        for found, name in ((manifest, "Replay manifest"), (offline, "Offline")):
            if found.fixture_version != version:
                raise ValueError(f"The {name} belongs to other fixtures.")
        self.replay = _unique({r.key: r for r in manifest.runs}, manifest.runs)
        self.offline = _unique({c.key: c for c in offline.checks}, offline.checks)

    def recorded_check(self, key: str) -> RecordedCheck | None:
        return self.replay.get(key)

    def authored_check(self, key: str) -> AuthoredCheck | None:
        return self.offline.get(key)


def _unique[T](found: dict[str, T], entries: list[Any]) -> dict[str, T]:
    if len(found) != len(entries):
        raise ValueError("An input is recorded twice.")
    return found


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))
