"""Typed, cross-checked runtime fixtures of UC-002.

The fixture root holds only synthetic files from data/synthetic/uc-002/runtime,
and the shared root the golden packages both demos are tested against. Files
are read by fixed names, never from a path a request supplies.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, model_validator

from ..shared import (
    ApproverRole,
    Contract,
    EventPackage,
    SharedEvents,
    check_package,
    load_shared,
)
from .contract import CheckAnswer, FieldCitation, SituationCitation

LANGUAGES = ("de", "fr", "it", "en")
CHANNELS = ("display", "announcement", "app")
DRAFT_SETS = ("A", "B", "C")

Language = Literal["de", "fr", "it", "en"]
ChannelId = Literal["display", "announcement", "app"]
Size = Literal["S", "L"]
Element = Literal[
    "title",
    "reason",
    "duration",
    "information",
    "consequence",
    "recommendation",
    "remark",
]
ELEMENTS = Element.__args__
Slot = Literal[
    "title",
    "reason",
    "duration",
    "information",
    "consequence",
    "recommendation",
    "bays",
    "accessibility",
    "nextInformation",
]
CaseId = Literal["A", "B", "B-prime", "C"]
WHEN_PATHS = {
    "cause",
    "causeStatus",
    "duration",
    "serviceSegment.through",
    "replacement",
    "related.alertCause",
}
_GAP = re.compile(r"\{([a-zA-Z]+)\}")


def _clock(value: str) -> str:
    # Two-digit fields, so clock times compare correctly as text.
    _require(re.fullmatch(r"\d{2}:\d{2}", value) is not None, f"Use HH:MM: {value}.")
    datetime.strptime(value, "%H:%M")
    return value


def _stamp(value: str) -> str:
    _require(
        re.fullmatch(r"\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}", value) is not None,
        f"Use dd.mm.yyyy HH:MM: {value}.",
    )
    datetime.strptime(value, "%d.%m.%Y %H:%M")
    return value


def _date(value: str) -> str:
    datetime.strptime(value, "%d.%m.%Y")
    return value


Clock = Annotated[str, AfterValidator(_clock)]
Stamp = Annotated[str, AfterValidator(_stamp)]
Day = Annotated[str, AfterValidator(_date)]
Text = Annotated[str, Field(min_length=1)]


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _unique(ids: list[str], what: str) -> set[str]:
    _require(len(ids) == len(set(ids)), f"Duplicate {what} ID.")
    return set(ids)


# Catalogue, channels and cues


class Sentence(Contract):
    id: Text
    slot: Slot
    when: dict[str, str | list[str]]
    texts: dict[Language, dict[Size, Text]]

    @model_validator(mode="after")
    def _complete(self) -> "Sentence":
        _require(
            set(self.texts) == set(LANGUAGES),
            f"Sentence {self.id} needs every language.",
        )
        sizes = {frozenset(t) for t in self.texts.values()}
        _require(len(sizes) == 1, f"Sentence {self.id} needs the same sizes in all.")
        _require(set(self.when) <= WHEN_PATHS, f"Sentence {self.id} has an odd when.")
        return self


class Catalogue(Contract):
    gap_fields: dict[str, Text]
    sentences: list[Sentence] = Field(min_length=1)

    @model_validator(mode="after")
    def _gaps_declared(self) -> "Catalogue":
        _unique([s.id for s in self.sentences], "sentence")
        for sentence in self.sentences:
            gaps = {
                size: {
                    frozenset(_GAP.findall(sentence.texts[lang][size]))
                    for lang in LANGUAGES
                }
                for size in sentence.texts["de"]
            }
            for size, found in gaps.items():
                _require(
                    len(found) == 1,
                    f"Sentence {sentence.id} {size} has different gaps per language.",
                )
                _require(
                    next(iter(found)) <= set(self.gap_fields),
                    f"Sentence {sentence.id} has an undeclared gap.",
                )
        return self


class Channel(Contract):
    id: ChannelId
    size: Size
    max_chars: int = Field(gt=0)
    required_elements: list[Element]
    template: list[Slot] = Field(min_length=1)


class Channels(Contract):
    languages: list[Language]
    channels: list[Channel]

    @model_validator(mode="after")
    def _complete(self) -> "Channels":
        _require(tuple(self.languages) == LANGUAGES, "Channels need all languages.")
        _require(
            tuple(c.id for c in self.channels) == CHANNELS,
            "Channels need display, announcement and app in order.",
        )
        return self


class Cue(Contract):
    bay_words: list[Text] = Field(min_length=1)
    reopening: list[Text] = Field(min_length=1)
    next_information: list[Text] = Field(min_length=1)
    step_free: list[Text] = Field(min_length=1)
    duration: list[Text] = Field(min_length=1)
    start: list[Text] = Field(alias="from", min_length=1)
    until: list[Text] = Field(min_length=1)


class Cues(Contract):
    languages: dict[Language, Cue]

    @model_validator(mode="after")
    def _complete(self) -> "Cues":
        _require(set(self.languages) == set(LANGUAGES), "Cues need all languages.")
        return self


# Situation, notes, packages and drafts


class Save(Contract):
    version: int = Field(ge=1)
    package: Text
    versioned_at: Stamp
    next_information_at: Clock | None
    duration: Text
    validity_end: Stamp
    step_free_route: str | None
    texts: dict[Element, dict[Language, str | None]]

    @model_validator(mode="after")
    def _all_languages(self) -> "Save":
        for element, texts in self.texts.items():
            _require(
                set(texts) == set(LANGUAGES),
                f"Version {self.version} {element} needs every language.",
            )
        return self


class Related(Contract):
    situation_number: str = Field(pattern=r"^VTB-\d{4}-\d{4}$")
    alert_cause: Text
    station: Text
    stop: Text
    track: Text
    active_since: Day
    active_until: Day | None
    texts: dict[Language, Text]

    @model_validator(mode="after")
    def _all_languages(self) -> "Related":
        _require(set(self.texts) == set(LANGUAGES), "Related texts need all.")
        return self


class Situation(Contract):
    situation_number: str = Field(pattern=r"^VTB-\d{4}-\d{4}$")
    operator: Text
    elements: list[Element]
    saves: list[Save] = Field(min_length=1)
    related: list[Related]

    @model_validator(mode="after")
    def _versions(self) -> "Situation":
        _require(tuple(self.elements) == ELEMENTS, "Elements must be complete.")
        _require(
            [s.version for s in self.saves] == list(range(1, len(self.saves) + 1)),
            "Saved versions must count up from 1.",
        )
        _require(
            set(self.saves[0].texts) == set(ELEMENTS),
            "The first version needs every element.",
        )
        times = [
            datetime.strptime(s.versioned_at, "%d.%m.%Y %H:%M") for s in self.saves
        ]
        _require(times == sorted(times), "Versions must be saved in order.")
        _unique([r.situation_number for r in self.related], "related situation")
        return self

    def save(self, version: int) -> Save:
        return self.saves[version - 1]


class Note(Contract):
    id: str = Field(pattern=r"^NOTE-\d{4}-\d{2}$")
    situation: str = Field(pattern=r"^VTB-\d{4}-\d{4}$")
    sender: ApproverRole = Field(alias="from")
    received_at: Stamp
    effective_from: Clock
    language: Language
    text: Text


class Notes(Contract):
    notes: list[Note]


class Packages(Contract):
    packages: list[EventPackage] = Field(min_length=1)


class Draft(Contract):
    id: str
    channel: ChannelId
    language: Language
    based_on: int = Field(ge=1)
    text: Text

    @model_validator(mode="after")
    def _named(self) -> "Draft":
        _require(
            self.id == f"{self.channel}-{self.language}",
            f"Draft {self.id} must be named channel-language.",
        )
        return self


class DraftSet(Contract):
    case: Literal["A", "B", "C"]
    drafts: list[Draft]

    @model_validator(mode="after")
    def _complete(self) -> "DraftSet":
        ids = _unique([d.id for d in self.drafts], "draft")
        _require(
            ids == {f"{c}-{lang}" for c in CHANNELS for lang in LANGUAGES},
            f"Case {self.case} needs one draft per channel and language.",
        )
        return self


# Cases


class Step(Contract):
    at: Clock
    kind: Literal["ingestPackage", "saveVersion", "receiveNote"]
    package: str | None = None
    version: int | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _one_reference(self) -> "Step":
        given = {
            "ingestPackage": self.package,
            "saveVersion": self.version,
            "receiveNote": self.note,
        }
        _require(
            given[self.kind] is not None
            and sum(v is not None for v in given.values()) == 1,
            f"A {self.kind} step names exactly its own reference.",
        )
        return self


class PresetEdit(Contract):
    draft_id: Text
    text: Text


class PresetDecision(Contract):
    id: Text
    note: Text
    bay: str = Field(pattern=r"^[A-Z]$")
    start: Clock = Field(alias="from")
    package: str | None


class Case(Contract):
    id: CaseId
    title_key: Text
    drafts: Literal["A", "B", "C"]
    opens_at: Clock
    history: list[Step] = Field(min_length=1)
    script: list[Step]
    preset_edits: list[PresetEdit]
    preset_decisions: list[PresetDecision]
    fixed_responses: list[Language]

    @model_validator(mode="after")
    def _timeline(self) -> "Case":
        times = [s.at for s in self.history + self.script]
        _require(times == sorted(times), f"Case {self.id} steps must be in order.")
        _require(
            all(s.at <= self.opens_at for s in self.history)
            and all(s.at >= self.opens_at for s in self.script),
            f"Case {self.id} history ends and script starts when it opens.",
        )
        _require(
            self.history[-1].kind == "saveVersion",
            f"Case {self.id} opens on a saved version.",
        )
        _unique([d.draft_id for d in self.preset_edits], "preset edit")
        _unique([d.id for d in self.preset_decisions], "preset decision")
        return self

    @property
    def opening_version(self) -> int:
        return self.history[-1].version or 0


class GateTest(Contract):
    id: str = Field(pattern=r"^G\d+$")
    case: CaseId
    draft_id: Text
    origin: Literal["edit", "proposal"]
    text: Text


class Cases(Contract):
    fixture_version: Text
    scenario_date: Day
    situation: str = Field(pattern=r"^VTB-\d{4}-\d{4}$")
    cases: list[Case]
    gate_tests: list[GateTest]

    @model_validator(mode="after")
    def _ids(self) -> "Cases":
        _unique([c.id for c in self.cases], "case")
        _unique([g.id for g in self.gate_tests], "gate test")
        return self

    def case(self, case_id: str) -> Case:
        return next(c for c in self.cases if c.id == case_id)


# All fixtures


class Fixtures(Contract):
    catalogue: Catalogue
    channels: Channels
    cues: Cues
    situation: Situation
    notes: Notes
    packages: Packages
    golden: SharedEvents
    drafts: dict[Literal["A", "B", "C"], DraftSet]
    cases: Cases
    fixed: dict[str, CheckAnswer]

    @model_validator(mode="after")
    def _cross_references(self) -> "Fixtures":
        self._check_packages()
        self._check_situation()
        for case in self.cases.cases:
            self._check_case(case)
        for test in self.cases.gate_tests:
            _require(
                test.draft_id in self.draft_ids,
                f"Gate test {test.id} names an unknown draft.",
            )
        expected = {
            f"{c.id}-{lang}" for c in self.cases.cases for lang in c.fixed_responses
        }
        _require(
            set(self.fixed) == expected,
            "Fixed responses must be exactly those the cases name.",
        )
        for answer in self.fixed.values():
            self.check_citations(answer)
        return self

    def check_citations(self, answer: CheckAnswer) -> None:
        """Every citation names a saved version, related situation or note."""
        related = {r.situation_number for r in self.situation.related}
        notes = {n.id for n in self.notes.notes}
        for draft in answer.drafts:
            for claim in draft.claims:
                for cite in claim.citations:
                    if isinstance(cite, FieldCitation):
                        ok = cite.version <= len(self.situation.saves)
                    elif isinstance(cite, SituationCitation):
                        ok = cite.situation in related
                    else:
                        ok = cite.note in notes
                    _require(ok, f"{draft.draft_id} cites an unknown source.")

    @property
    def draft_ids(self) -> set[str]:
        return {f"{c}-{lang}" for c in CHANNELS for lang in LANGUAGES}

    def package(self, package_id: str) -> EventPackage | None:
        return next(
            (
                p
                for p in self.golden.packages + self.packages.packages
                if p.package_id == package_id
            ),
            None,
        )

    def _check_packages(self) -> None:
        _unique(
            [p.package_id for p in self.golden.packages + self.packages.packages],
            "package",
        )
        for package in self.packages.packages:
            check_package(package, self.golden.package_approval)
        _require(
            {s.slot for s in self.catalogue.sentences}
            >= {slot for c in self.channels.channels for slot in c.template},
            "Every template slot needs a catalogue sentence.",
        )

    def _check_situation(self) -> None:
        situation = self.situation
        _require(
            situation.situation_number == self.cases.situation,
            "The cases name another situation.",
        )
        for save in situation.saves:
            _require(
                self.package(save.package) is not None,
                f"Version {save.version} names an unknown package.",
            )
        for note in self.notes.notes:
            _require(
                note.situation == situation.situation_number,
                f"{note.id} belongs to another situation.",
            )
        _unique([n.id for n in self.notes.notes], "note")

    def _check_case(self, case: Case) -> None:
        notes = {n.id for n in self.notes.notes}
        ingested: set[str] = set()
        saved: list[int] = []
        for step in case.history + case.script:
            if step.kind == "ingestPackage":
                _require(
                    self.package(step.package or "") is not None,
                    f"Case {case.id} ingests an unknown package.",
                )
                ingested.add(step.package or "")
            elif step.kind == "saveVersion":
                version = step.version or 0
                _require(
                    1 <= version <= len(self.situation.saves),
                    f"Case {case.id} saves an unknown version.",
                )
                _require(
                    self.situation.save(version).package in ingested,
                    f"Case {case.id} saves version {version} before its package.",
                )
                saved.append(version)
            else:
                _require(step.note in notes, f"Case {case.id} names an unknown note.")
        _require(
            saved == list(range(1, len(saved) + 1)),
            f"Case {case.id} must save versions in order.",
        )
        opening = case.opening_version
        _require(
            all(d.based_on <= opening for d in self.drafts[case.drafts].drafts),
            f"Case {case.id} has a draft based on a later version.",
        )
        for edit in case.preset_edits:
            _require(
                edit.draft_id in self.draft_ids,
                f"Case {case.id} edits an unknown draft.",
            )
        for decision in case.preset_decisions:
            _require(
                decision.note in notes,
                f"Case {case.id} decides on an unknown note.",
            )
            _require(
                decision.package is None or self.package(decision.package) is not None,
                f"Case {case.id} decision cites an unknown package.",
            )
        for language in case.fixed_responses:
            answer = self.fixed.get(f"{case.id}-{language}")
            _require(answer is not None, f"Case {case.id} lacks a fixed response.")
            ids = [d.draft_id for d in answer.drafts]
            _require(
                _unique(ids, "fixed draft") == {f"{c}-{language}" for c in CHANNELS},
                f"Case {case.id} fixed response must cover its language group.",
            )


def _read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def load_fixtures(root: Path, shared: Path) -> Fixtures:
    """Read and validate every runtime fixture and the golden packages, or raise."""
    folder = root / "fixed"
    # Every file in the folder is read, so a stray or missing one fails validation.
    fixed = (
        {path.stem: _read(path) for path in sorted(folder.glob("*.json"))}
        if folder.is_dir()
        else {}
    )
    return Fixtures.model_validate(
        {
            "catalogue": _read(root / "catalogue.json"),
            "channels": _read(root / "channels.json"),
            "cues": _read(root / "cues.json"),
            "situation": _read(root / "situation.json"),
            "notes": _read(root / "notes.json"),
            "packages": _read(root / "packages.json"),
            "golden": load_shared(shared),
            "drafts": {
                key: _read(root / "drafts" / f"{key}.json") for key in DRAFT_SETS
            },
            "cases": _read(root / "cases.json"),
            "fixed": fixed,
        }
    )
