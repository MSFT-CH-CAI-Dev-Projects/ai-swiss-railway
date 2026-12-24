"""Steps 7 and 8: validate a proposal answer, apply it, and re-check the text.

The model may delete an affected sentence, insert or replace one with a
catalogue sentence whose gaps name current fields, or reword an affected
sentence with every time, bay, place and step-free statement as a placeholder
naming a current field. Code fills every value. A change that breaks a rule
rejects the draft's whole proposal, visibly and with its reason. U5 adds the
model call.
"""

import re
from dataclasses import dataclass
from typing import Literal

from ..shared import Contract
from .claims import Context, Finding
from .contract import Change, DraftProposal, ProposalAnswer
from .fixtures import Channel, Language
from .rules import (
    CLOCK,
    check_draft,
    cues,
    fill,
    resolve,
    sentences,
    when_matches,
)
from .template import sized

ChangeReason = Literal[
    "draftNotInGroup",
    "draftRepeated",
    "draftNotEligible",
    "targetNotFound",
    "sentenceNotAffected",
    "unsupportedNeedsDeletion",
    "unknownSentence",
    "sentenceNotApplicable",
    "gapMismatch",
    "gapFieldMismatch",
    "gapWithoutValue",
    "placeholderWithoutValue",
    "literalValue",
]

_GAP = re.compile(r"\{(\w+)\}")
_PLACEHOLDER = re.compile(r"\{([^{}]+)\}")


class ChangeRejection(Contract):
    index: int | None
    kind: str | None
    reason: ChangeReason


class AppliedChange(Contract):
    kind: Literal["delete", "catalogue", "reword"]
    target: str | None
    after: str | None
    sentence_id: str | None
    text: str | None


class Recheck(Contract):
    passed: bool
    codes: list[str]


class Proposal(Contract):
    """One draft's proposal: the applied text and its re-check, or why not."""

    draft_id: str
    text: str | None
    changes: list[AppliedChange]
    recheck: Recheck | None
    rejected: list[ChangeRejection]


class _Invalid(Exception):
    def __init__(self, reason: ChangeReason) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class _Draft:
    ctx: Context
    channel: Channel
    language: Language
    findings: list[Finding]
    text: str

    def _sentence(self, sentence: str) -> None:
        if sentence not in {s.text for s in sentences(self.text)}:
            raise _Invalid("targetNotFound")
        if self.text.count(sentence) != 1:
            raise _Invalid("targetNotFound")

    def _affected(self, target: str, replacing: bool) -> None:
        spans = [f for f in self.findings if f.span in target]
        if not spans:
            raise _Invalid("sentenceNotAffected")
        if replacing and any(f.status == "unsupported" for f in spans):
            raise _Invalid("unsupportedNeedsDeletion")

    def _place(self, new: str, change: Change) -> None:
        if change.target is not None:
            self.text = self.text.replace(change.target, new, 1)
        else:
            assert change.after is not None
            self.text = self.text.replace(change.after, f"{change.after} {new}", 1)

    def apply(self, change: Change) -> AppliedChange:
        if change.target is not None:
            self._sentence(change.target)
            self._affected(change.target, change.kind != "delete")
        if change.after is not None:
            self._sentence(change.after)
        new = None
        if change.kind == "delete":
            target = change.target or ""
            for removed in (f" {target}", f"{target} ", f"{target}\n", target):
                if removed in self.text:
                    self.text = self.text.replace(removed, "", 1)
                    break
        elif change.kind == "catalogue":
            new = self._catalogue(change)
            self._place(new, change)
        else:
            new = self._reword(change.text or "")
            self._place(new, change)
        return AppliedChange(
            kind=change.kind,
            target=change.target,
            after=change.after,
            sentence_id=change.sentence_id,
            text=new,
        )

    def _catalogue(self, change: Change) -> str:
        fx, version = self.ctx.fx, self.ctx.version
        sentence = next(
            (s for s in fx.catalogue.sentences if s.id == change.sentence_id), None
        )
        if sentence is None:
            raise _Invalid("unknownSentence")
        if not when_matches(sentence.when, version, self.ctx.sources.related):
            raise _Invalid("sentenceNotApplicable")
        try:
            text = sized(fx, sentence.id, self.language, self.channel.size)
        except KeyError:
            raise _Invalid("unknownSentence") from None
        if sorted(g.gap for g in change.gaps) != sorted(set(_GAP.findall(text))):
            raise _Invalid("gapMismatch")
        values = {}
        for gap in change.gaps:
            allowed = fx.catalogue.gap_fields[gap.gap]
            if allowed.startswith("related."):
                related = next(
                    (
                        r
                        for r in self.ctx.sources.related
                        if r.situation_number == gap.situation
                    ),
                    None,
                )
                if related is None or gap.path != allowed.removeprefix("related."):
                    raise _Invalid("gapFieldMismatch")
                facts: object = related.model_dump(by_alias=True)
            else:
                pattern = re.escape(allowed).replace(r"\[\]", r"\[\d+\]")
                if gap.situation is not None or not re.fullmatch(pattern, gap.path):
                    raise _Invalid("gapFieldMismatch")
                facts = version.facts()
            values[gap.gap] = _value(facts, gap.path)
        return fill(text, values)

    def _reword(self, wording: str) -> str:
        literal = _PLACEHOLDER.sub("", wording)
        cue = cues(self.ctx.fx, self.language)
        if (
            CLOCK.search(literal)
            or cue.bay.search(literal)
            or cue.step_free.search(literal)
            or any(place in literal for place in _places(self.ctx))
        ):
            raise _Invalid("literalValue")
        facts = self.ctx.version.facts()

        def value(match: re.Match[str]) -> str:
            try:
                return _value(facts, match.group(1))
            except _Invalid:
                raise _Invalid("placeholderWithoutValue") from None

        return _PLACEHOLDER.sub(value, wording)


def _value(facts: object, path: str) -> str:
    try:
        value = resolve(facts, path)
    except (KeyError, IndexError, TypeError):
        raise _Invalid("gapWithoutValue") from None
    if not isinstance(value, str) or not value:
        raise _Invalid("gapWithoutValue")
    return value


def _places(ctx: Context) -> set[str]:
    """Place names a rewording must take from fields, never write itself."""
    version = ctx.version
    segment = version.service_segment
    places = set(segment.no_trains_between)
    for stop in [r.stop for r in version.replacement] + [
        r.stop for r in ctx.sources.related
    ]:
        places |= {stop, stop.split(",")[0]}
    places |= {r.station for r in ctx.sources.related}
    if segment.through:
        places |= {
            p.strip() for p in re.split(r"–| via ", segment.through) if p.strip()
        }
    return {p for p in places if p}


def _propose(
    ctx: Context,
    item: DraftProposal,
    channel: Channel,
    language: Language,
    findings: list[Finding],
    text: str,
) -> Proposal:
    draft = _Draft(ctx, channel, language, findings, text)
    applied, rejected = [], []
    for index, change in enumerate(item.changes):
        try:
            applied.append(draft.apply(change))
        except _Invalid as invalid:
            rejected.append(
                ChangeRejection(index=index, kind=change.kind, reason=invalid.reason)
            )
    if rejected:
        return Proposal(
            draft_id=item.draft_id,
            text=None,
            changes=applied,
            recheck=None,
            rejected=rejected,
        )
    check = check_draft(ctx.fx, ctx.sources, channel, language, draft.text)
    return Proposal(
        draft_id=item.draft_id,
        text=draft.text,
        changes=applied,
        recheck=Recheck(passed=not check.codes, codes=check.codes),
        rejected=[],
    )


def proposals_for(
    ctx: Context,
    language: Language,
    texts: dict[str, str],
    findings: dict[str, list[Finding] | None],
    answer: ProposalAnswer,
) -> tuple[dict[str, Proposal], list[ChangeRejection]]:
    """Each proposed draft of a language group; `findings` is None for a draft
    whose state allows no proposal."""
    channels = {c.id: c for c in ctx.fx.channels.channels}
    seen: dict[str, int] = {}
    for item in answer.drafts:
        seen[item.draft_id] = seen.get(item.draft_id, 0) + 1
    stray, result = [], {}
    for item in answer.drafts:
        draft_id = item.draft_id
        if draft_id not in texts:
            stray.append(
                ChangeRejection(index=None, kind=None, reason="draftNotInGroup")
            )
            continue
        reason: ChangeReason | None = None
        if seen[draft_id] > 1:
            reason = "draftRepeated"
        elif not findings.get(draft_id):
            reason = "draftNotEligible"
        if reason is not None:
            result[draft_id] = Proposal(
                draft_id=draft_id,
                text=None,
                changes=[],
                recheck=None,
                rejected=[ChangeRejection(index=None, kind=None, reason=reason)],
            )
            continue
        channel = channels[draft_id.split("-")[0]]  # type: ignore[index]
        result[draft_id] = _propose(
            ctx, item, channel, language, findings[draft_id] or [], texts[draft_id]
        )
    return result, stray
