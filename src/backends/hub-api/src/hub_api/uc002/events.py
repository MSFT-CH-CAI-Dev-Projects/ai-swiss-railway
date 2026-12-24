"""The session event log the browser sends with every UC-002 request.

Arrivals and saves follow the case script. People's actions name the draft
revision they acted on. Result events carry a claim check or proposal answer
in the model contract, with the source snapshot and session epoch it was
computed for, and the reducer re-validates them on every request. Edited
draft text and adjusted version wording are typed presenter text (decision
0012): capped here, shown as entered, and never logged.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from .contract import CheckAnswer, ProposalAnswer
from .fixtures import CaseId, Element, Language

Mode = Literal["live", "replay", "offline"]
Target = Literal["drafts", "template"]
Failure = Literal["invalidOutput", "refused", "timeout", "unavailable", "limit"]
StepKind = Literal["ingestPackage", "receiveNote", "saveVersion"]
ActionKind = Literal[
    "acceptProposal",
    "rejectProposal",
    "editDraft",
    "recordDecision",
    "approveDrafts",
    "publish",
    "runGateTests",
]
ResultKind = Literal["checkResult", "proposalResult"]
EventKind = StepKind | ActionKind | ResultKind

Clock = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
Id = Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")]
DraftId = Annotated[str, Field(pattern=r"^(display|announcement|app)-(de|fr|it|en)$")]
NoteId = Annotated[str, Field(pattern=r"^NOTE-\d{4}-\d{2}$")]
PackageId = Annotated[str, Field(pattern=r"^PKG-\d{4}-[0-9A-Z]+$")]
Typed = Annotated[str, Field(min_length=1, max_length=500)]

MAX_EVENTS = 400
TEST_FIXTURE = "testFixture"


class Payload(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, extra="forbid", frozen=True, validate_by_name=True
    )


class Snapshot(Payload):
    """The sources and draft revisions a result was computed for."""

    version: int = Field(ge=1)
    open_notes: list[NoteId] = Field(max_length=10)
    revisions: dict[DraftId, int] = Field(max_length=3)


class Report(Payload):
    target: Target
    language: Language
    snapshot: Snapshot
    mode: Mode
    run: Id
    epoch: Id
    failure: Failure | None = None

    @model_validator(mode="after")
    def _revisions_for_drafts(self) -> "Report":
        revisions = self.snapshot.revisions
        if self.target == "template" and revisions:
            raise ValueError("Template output has no draft revisions.")
        if any(not d.endswith(f"-{self.language}") for d in revisions):
            raise ValueError("A result covers one language group.")
        return self


class CheckReport(Report):
    """One claim-check call: the answer, or why the call failed."""

    answer: CheckAnswer | None

    @model_validator(mode="after")
    def _answer_or_failure(self) -> "CheckReport":
        if (self.answer is None) == (self.failure is None):
            raise ValueError("A check result has an answer or a failure.")
        return self


class ProposalReport(Report):
    answer: ProposalAnswer | None

    @model_validator(mode="after")
    def _answer_or_failure(self) -> "ProposalReport":
        if (self.answer is None) == (self.failure is None):
            raise ValueError("A proposal result has an answer or a failure.")
        return self


class DraftRevision(Payload):
    draft_id: DraftId
    revision: int = Field(ge=1)


class Decision(Payload):
    """A handover decision: the value, its start and the package it rests on."""

    note: NoteId
    bay: str = Field(pattern=r"^[A-Z]$")
    start: Clock = Field(alias="from")
    package: PackageId | None


FIELDS: dict[str, set[str]] = {
    "ingestPackage": {"package"},
    "receiveNote": {"note"},
    "saveVersion": {"package", "base", "wording"},
    "acceptProposal": {"draft_id", "revision"},
    "rejectProposal": {"draft_id", "revision"},
    "editDraft": {"draft_id", "revision", "text"},
    "recordDecision": {"decision"},
    "approveDrafts": {"drafts"},
    "publish": set(),
    "runGateTests": set(),
    "checkResult": {"check"},
    "proposalResult": {"proposal"},
}
OPTIONAL = {"wording"}


class Event(Payload):
    seq: int = Field(ge=1)
    kind: EventKind
    at: Clock
    package: PackageId | None = None
    note: NoteId | None = None
    base: int | None = Field(default=None, ge=1)
    wording: dict[Element, dict[Language, Typed]] | None = None
    draft_id: DraftId | None = None
    revision: int | None = Field(default=None, ge=1)
    text: Typed | None = None
    decision: Decision | None = None
    drafts: list[DraftRevision] | None = Field(
        default=None, min_length=1, max_length=12
    )
    check: CheckReport | None = None
    proposal: ProposalReport | None = None

    @model_validator(mode="after")
    def _shape(self) -> "Event":
        allowed = FIELDS[self.kind]
        given = {
            name
            for name in Event.model_fields
            if name not in ("seq", "kind", "at") and getattr(self, name) is not None
        }
        if not given <= allowed or not (allowed - OPTIONAL) <= given:
            raise ValueError(f"{self.kind} carries exactly its own fields.")
        return self


class Envelope(Payload):
    case_id: CaseId
    mode: Mode
    fixture_version: str = Field(max_length=40)
    epoch: Id
    events: list[Event] = Field(max_length=MAX_EVENTS)
