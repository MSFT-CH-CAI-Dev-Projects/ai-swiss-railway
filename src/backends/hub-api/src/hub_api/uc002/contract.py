"""Model-output contract of UC-002's claim check and proposals.

These shapes become the strict JSON schemas of the structured-output calls
(processing steps 5 and 7). Azure OpenAI's strict mode rejects or ignores
type-specific keywords such as pattern, minLength, minimum and minItems, and
unions other than anyOf, so every constraint here is an after-validator that
code applies and the schema doesn't show. Values the model cites are strings
or empty, and code re-validates every span, citation and change against the
sources.
"""

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, model_validator

from ..shared import Contract

ClaimType = Literal["bay", "time", "duration", "route", "stepFree", "other"]
TimeMeaning = Literal["reopening", "nextInformation", "bay", "validityEnd", "other"]
ClaimStatus = Literal[
    "supported", "contradiction", "stale", "unsupported", "sourceConflict"
]


def _matching(pattern: str) -> AfterValidator:
    compiled = re.compile(pattern)

    def check(value: str) -> str:
        if not compiled.fullmatch(value):
            raise ValueError(f"Expected {pattern}.")
        return value

    return AfterValidator(check)


def _filled(value: str) -> str:
    if not value.strip():
        raise ValueError("Text must not be empty.")
    return value


def _some[T](items: list[T]) -> list[T]:
    if not items:
        raise ValueError("At least one item is needed.")
    return items


def _positive(value: int) -> int:
    if value < 1:
        raise ValueError("Versions count from 1.")
    return value


Text = Annotated[str, AfterValidator(_filled)]
DraftId = Annotated[str, _matching(r"(display|announcement|app)-(de|fr|it|en)")]
FieldPath = Annotated[str, _matching(r"[a-zA-Z]+(\[\d+\])?(\.[a-zA-Z]+(\[\d+\])?)*")]
SituationId = Annotated[str, _matching(r"VTB-\d{4}-\d{4}")]
NoteId = Annotated[str, _matching(r"NOTE-\d{4}-\d{2}")]
Version = Annotated[int, AfterValidator(_positive)]


class FieldCitation(Contract):
    kind: Literal["field"]
    path: FieldPath
    version: Version
    value: str | None


class SituationCitation(Contract):
    kind: Literal["situation"]
    situation: SituationId
    path: FieldPath
    value: str | None


class NoteCitation(Contract):
    kind: Literal["note"]
    note: NoteId
    passage: Text


# A plain union keeps the schema an anyOf; each member's kind is a constant.
Citation = FieldCitation | SituationCitation | NoteCitation


class Claim(Contract):
    span: Text
    claim_type: ClaimType
    time_meaning: TimeMeaning | None
    status: ClaimStatus
    citations: Annotated[list[Citation], AfterValidator(_some)]
    missing_fact: FieldPath | None

    @model_validator(mode="after")
    def _meaning_only_for_times(self) -> "Claim":
        if (self.claim_type == "time") != (self.time_meaning is not None):
            raise ValueError("A time claim, and only a time claim, has a meaning.")
        return self


class DraftClaims(Contract):
    draft_id: DraftId
    claims: list[Claim]


class CheckAnswer(Contract):
    """One claim-check call: every draft of one language group."""

    drafts: Annotated[list[DraftClaims], AfterValidator(_some)]


class Gap(Contract):
    gap: Text
    situation: SituationId | None
    path: FieldPath


class Change(Contract):
    kind: Literal["delete", "catalogue", "reword"]
    target: str | None
    after: str | None
    sentence_id: str | None
    gaps: list[Gap]
    text: str | None

    @model_validator(mode="after")
    def _shape(self) -> "Change":
        if self.kind == "delete":
            ok = self.target and not (
                self.after or self.sentence_id or self.gaps or self.text
            )
        elif self.kind == "catalogue":
            ok = (
                self.sentence_id
                and (self.target is None) != (self.after is None)
                and self.text is None
            )
        else:
            ok = (
                self.target
                and self.text
                and not (self.after or self.sentence_id or self.gaps)
            )
        if not ok:
            raise ValueError(f"A {self.kind} change has the wrong fields.")
        return self


class DraftProposal(Contract):
    draft_id: DraftId
    changes: Annotated[list[Change], AfterValidator(_some)]


class ProposalAnswer(Contract):
    """One proposal call: the drafts of one language group with findings."""

    drafts: Annotated[list[DraftProposal], AfterValidator(_some)]
