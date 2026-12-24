"""Step 6: validate a claim-check answer and merge it with the rule findings.

The model's answer is data. Code checks every span, citation, note passage and
missing fact against the sources of the snapshot the answer was computed for,
attaches each field's provenance, and merges model and rule findings by
overlapping span and claim type. A rule finding stands whatever the model
says; anything code can't confirm makes the draft «cannot verify», with the
rejected output and its reason kept for the screen. U4 adds the model call.
"""

import re
from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field

from ..shared import Contract
from .contract import (
    CheckAnswer,
    Citation,
    Claim,
    ClaimStatus,
    ClaimType,
    DraftClaims,
    FieldCitation,
    NoteCitation,
    SituationCitation,
    TimeMeaning,
)
from .fixtures import Fixtures, Note
from .rules import (
    DraftCheck,
    NoteConflict,
    RuleClaim,
    Sources,
    Version,
    covers,
    resolve,
)

ReviewState = Literal["noContradictions", "findings", "handover", "cannotVerify"]
Origin = Literal["rules", "ai", "both"]
Reason = Literal[
    "callFailed",
    "draftMissing",
    "draftRepeated",
    "draftNotInGroup",
    "noClaims",
    "spanNotFound",
    "versionNotFound",
    "fieldNotFound",
    "citationValueMismatch",
    "situationNotRelated",
    "noteNotOpen",
    "passageNotFound",
    "citationNotRelevant",
    "staleWithoutEarlier",
    "missingFactNotEmpty",
    "conflictNotFound",
    "meaningMismatch",
    "claimNotCovered",
]

BAY_FIELD = re.compile(r"replacement\[\d+\]\.(bay|from|until|stop)")
BAY_TIME = re.compile(r"replacement\[\d+\]\.(from|until)")
MEANING_FIELD = {
    "reopening": "times.reopeningForecast",
    "nextInformation": "times.nextInformationAt",
    "validityEnd": "times.validityEnd",
}


class Provenance(Contract):
    """The package a version's field came from, and that package's sources."""

    package: str
    sources: list[str]


class CitedField(Contract):
    kind: Literal["field"] = "field"
    path: str
    version: int
    value: str | None
    provenance: Provenance


class CitedSituation(Contract):
    kind: Literal["situation"] = "situation"
    situation: str
    path: str
    value: str | None


class CitedNote(Contract):
    kind: Literal["note"] = "note"
    note: str
    passage: str
    received_at: str
    effective_from: str


Cited = Annotated[CitedField | CitedSituation | CitedNote, Field(discriminator="kind")]


class MissingFact(Contract):
    """An empty field of the current version, or the fact two sources dispute
    for a time window. Shown as missing, never filled in."""

    path: str | None = None
    fact: str | None = None
    stop: str | None = None
    start: str | None = Field(default=None, alias="from")
    until: str | None = None


class Finding(Contract):
    span: str
    start: int
    claim_type: ClaimType
    time_meaning: TimeMeaning | None = None
    status: ClaimStatus
    origin: Origin
    codes: list[str]
    citations: list[Cited]
    missing_fact: MissingFact | None = None
    equals_version: int | None = None


class RejectedOutput(Contract):
    """Model output code couldn't confirm, shown with its reason."""

    draft_id: str
    reason: Reason
    span: str | None = None
    citation: Citation | None = None
    actual_value: str | None = None


class DraftReview(Contract):
    draft_id: str
    state: ReviewState
    findings: list[Finding]
    rejected: list[RejectedOutput]
    fields_checked: list[str]


@dataclass(frozen=True)
class Context:
    """The snapshot a result is validated against."""

    fx: Fixtures
    versions: list[Version]
    sources: Sources
    notes: list[Note]

    @property
    def version(self) -> Version:
        return self.sources.version

    def provenance(self, version: int) -> Provenance:
        package_id = self.versions[version - 1].meta.package
        package = self.fx.package(package_id)
        return Provenance(
            package=package_id, sources=list(package.sources) if package else []
        )

    def field(self, path: str, version: int | None = None) -> CitedField:
        number = version or self.version.meta.version
        _, value = _leaf(self.versions[number - 1].facts(), path)
        return CitedField(
            path=path,
            version=number,
            value=value,
            provenance=self.provenance(number),
        )

    def note(self, note_id: str, passage: str) -> CitedNote:
        note = next(n for n in self.notes if n.id == note_id)
        return CitedNote(
            note=note.id,
            passage=passage,
            received_at=note.received_at,
            effective_from=note.effective_from,
        )


def _leaf(facts: object, path: str) -> tuple[bool, str | None]:
    """A string or empty value at the path, or False if there is none."""
    try:
        value = resolve(facts, path)
    except (KeyError, IndexError, TypeError):
        return False, None
    if isinstance(value, dict | list):
        return False, None
    return True, None if value is None else str(value)


# Citations


def _citation_problem(ctx: Context, cite: Citation) -> tuple[Reason | None, str | None]:
    """Why a citation doesn't hold, and the value the source actually has."""
    if isinstance(cite, FieldCitation):
        if not 1 <= cite.version <= len(ctx.versions):
            return "versionNotFound", None
        found, value = _leaf(ctx.versions[cite.version - 1].facts(), cite.path)
    elif isinstance(cite, SituationCitation):
        related = {r.situation_number: r for r in ctx.sources.related}
        if cite.situation not in related:
            return "situationNotRelated", None
        found, value = _leaf(
            related[cite.situation].model_dump(by_alias=True), cite.path
        )
    else:
        note = next((n for n in ctx.notes if n.id == cite.note), None)
        if note is None:
            return "noteNotOpen", None
        return (None if cite.passage in note.text else "passageNotFound"), None
    if not found:
        return "fieldNotFound", None
    return (None if value == cite.value else "citationValueMismatch"), value


def _relevant(claim: Claim, cite: Citation) -> bool:
    """A citation fits its claim type, and a time claim the field of its meaning."""
    path = cite.path if isinstance(cite, FieldCitation) else None
    match claim.claim_type:
        case "bay":
            return isinstance(cite, NoteCitation) or bool(
                path and BAY_FIELD.fullmatch(path)
            )
        case "time":
            if claim.time_meaning == "bay":
                return isinstance(cite, NoteCitation) or bool(
                    path and BAY_TIME.fullmatch(path)
                )
            wanted = MEANING_FIELD.get(claim.time_meaning or "")
            return path is not None and (wanted is None or path == wanted)
        case "stepFree":
            return isinstance(cite, SituationCitation) or path == "stepFreeRoute"
        case "duration":
            return path == "duration"
    return True


def _conflict(ctx: Context, claim: Claim) -> NoteConflict | None:
    """The conflict of an open note that a source-conflict claim cites."""
    for cite in claim.citations:
        if not isinstance(cite, NoteCitation):
            continue
        for conflict in ctx.sources.conflicts:
            if conflict.note == cite.note and conflict.passage in cite.passage:
                return conflict
    return None


def _claim_problems(
    ctx: Context, draft_id: str, text: str, claim: Claim
) -> list[RejectedOutput]:
    def reject(reason: Reason, **extra: object) -> RejectedOutput:
        return RejectedOutput(
            draft_id=draft_id,
            reason=reason,
            span=claim.span,
            **extra,  # type: ignore[arg-type]
        )

    problems = []
    if claim.span not in text:
        problems.append(reject("spanNotFound"))
    for cite in claim.citations:
        reason, actual = _citation_problem(ctx, cite)
        if reason is None and not _relevant(claim, cite):
            reason = "citationNotRelevant"
        if reason is not None:
            problems.append(reject(reason, citation=cite, actual_value=actual))
    current = ctx.version.meta.version
    if claim.status == "stale":
        versions = {c.version for c in claim.citations if isinstance(c, FieldCitation)}
        if current not in versions or not any(v < current for v in versions):
            problems.append(reject("staleWithoutEarlier"))
    if claim.status == "sourceConflict":
        if _conflict(ctx, claim) is None:
            problems.append(reject("conflictNotFound"))
    elif claim.missing_fact is not None:
        try:
            value = resolve(ctx.version.facts(), claim.missing_fact)
        except (KeyError, IndexError, TypeError):
            problems.append(reject("fieldNotFound"))
        else:
            if value not in (None, "", [], {}):
                problems.append(reject("missingFactNotEmpty", actual_value=str(value)))
    return problems


# Merge


def _positions(text: str, span: str) -> list[int]:
    return [m.start() for m in re.finditer(re.escape(span), text)]


def _overlaps(rule: RuleClaim, start: int, span: str) -> bool:
    return start < rule.start + len(rule.span) and rule.start < start + len(span)


def _same_meaning(rule: str | None, model: str | None) -> bool:
    # The rules have no validity-end meaning; such a time is «other» to them.
    return rule == model or (rule == "other" and model == "validityEnd")


def _bay_letter(span: str) -> str:
    return span.rstrip()[-1]


def _rule_conflict(ctx: Context, letter: str) -> NoteConflict | None:
    for conflict in ctx.sources.conflicts:
        for entry in ctx.version.replacement:
            if entry.bay == letter != conflict.bay and covers(entry, conflict):
                return conflict
    return None


def _conflict_missing(conflict: NoteConflict) -> MissingFact:
    return MissingFact(
        fact="bay", stop=conflict.stop, start=conflict.start, until=conflict.until
    )


def rule_citations(ctx: Context, claim: RuleClaim) -> list[Cited]:
    """The sources behind a rule finding that no model claim confirmed."""
    version = ctx.version
    entries = range(len(version.replacement))
    cited: list[Cited] = []
    match claim.claim_type:
        case "bay":
            conflict = (
                _rule_conflict(ctx, _bay_letter(claim.span))
                if claim.status == "sourceConflict"
                else None
            )
            if conflict is not None:
                cited.append(ctx.field(f"{conflict.conflicts_with}.bay"))
                cited.append(ctx.note(conflict.note, conflict.passage))
            else:
                cited += [ctx.field(f"replacement[{i}].bay") for i in entries]
            if claim.equals_version:
                earlier = ctx.versions[claim.equals_version - 1]
                letter = _bay_letter(claim.span)
                cited += [
                    ctx.field(f"replacement[{i}].bay", claim.equals_version)
                    for i, e in enumerate(earlier.replacement)
                    if e.bay == letter
                ]
        case "time":
            meaning = claim.time_meaning or "other"
            if meaning in MEANING_FIELD:
                cited.append(ctx.field(MEANING_FIELD[meaning]))
            elif meaning == "bay":
                cited += [
                    ctx.field(f"replacement[{i}].{end}")
                    for i in entries
                    for end in ("from", "until")
                ]
            elif "validityEndInText" in claim.codes:
                cited.append(ctx.field("times.validityEnd"))
        case "stepFree":
            cited.append(ctx.field("stepFreeRoute"))
            if claim.situation:
                related = next(
                    r
                    for r in ctx.sources.related
                    if r.situation_number == claim.situation
                )
                cited.append(
                    CitedSituation(
                        situation=claim.situation,
                        path="alertCause",
                        value=related.alert_cause,
                    )
                )
        case "duration":
            cited.append(ctx.field("duration"))
    return cited


def _cite(ctx: Context, cite: Citation) -> Cited:
    if isinstance(cite, FieldCitation):
        return CitedField(
            path=cite.path,
            version=cite.version,
            value=cite.value,
            provenance=ctx.provenance(cite.version),
        )
    if isinstance(cite, SituationCitation):
        return CitedSituation(
            situation=cite.situation, path=cite.path, value=cite.value
        )
    return ctx.note(cite.note, cite.passage)


def _model_missing(ctx: Context, claim: Claim) -> MissingFact | None:
    if claim.status == "sourceConflict":
        conflict = _conflict(ctx, claim)
        return _conflict_missing(conflict) if conflict else None
    return MissingFact(path=claim.missing_fact) if claim.missing_fact else None


def rule_finding(ctx: Context, claim: RuleClaim) -> Finding:
    """A rule finding with the sources the rules used."""
    return Finding(
        span=claim.span,
        start=claim.start,
        claim_type=claim.claim_type,
        time_meaning=claim.time_meaning,
        status=claim.status,
        origin="rules",
        codes=list(claim.codes),
        citations=rule_citations(ctx, claim),
        missing_fact=_rule_missing(ctx, claim),
        equals_version=claim.equals_version,
    )


def _rule_missing(ctx: Context, claim: RuleClaim) -> MissingFact | None:
    if claim.status == "sourceConflict":
        conflict = _rule_conflict(ctx, _bay_letter(claim.span))
        return _conflict_missing(conflict) if conflict else None
    return MissingFact(path=claim.missing_fact) if claim.missing_fact else None


def rule_findings(ctx: Context, check: DraftCheck) -> list[Finding]:
    return [rule_finding(ctx, c) for c in check.findings]


def _merge(
    ctx: Context, draft_id: str, text: str, check: DraftCheck, entry: DraftClaims
) -> tuple[list[Finding], list[RejectedOutput], list[str]]:
    problems: list[RejectedOutput] = []
    valid: list[tuple[Claim, list[int], bool]] = []
    for claim in entry.claims:
        issues = _claim_problems(ctx, draft_id, text, claim)
        problems += issues
        valid.append((claim, _positions(text, claim.span), not issues))
    if not entry.claims:
        problems.append(RejectedOutput(draft_id=draft_id, reason="noClaims"))

    findings: list[Finding] = []
    merged: set[int] = set()
    for rule in check.claims:
        over = [
            i
            for i, (claim, positions, _) in enumerate(valid)
            if claim.claim_type == rule.claim_type
            and any(_overlaps(rule, p, claim.span) for p in positions)
        ]
        if rule.claim_type == "time":
            for i in over:
                if not _same_meaning(rule.time_meaning, valid[i][0].time_meaning):
                    problems.append(
                        RejectedOutput(
                            draft_id=draft_id, reason="meaningMismatch", span=rule.span
                        )
                    )
        if not over and rule.status == "supported":
            problems.append(
                RejectedOutput(
                    draft_id=draft_id, reason="claimNotCovered", span=rule.span
                )
            )
        if rule.status == "supported":
            continue
        flagged = [i for i in over if valid[i][2] and valid[i][0].status != "supported"]
        merged.update(flagged)
        finding = rule_finding(ctx, rule)
        if flagged:
            cites = [_cite(ctx, c) for i in flagged for c in valid[i][0].citations]
            finding = finding.model_copy(update={"origin": "both", "citations": cites})
        findings.append(finding)
    for i, (claim, positions, ok) in enumerate(valid):
        if not ok or claim.status == "supported" or i in merged:
            continue
        stale = [
            c.version
            for c in claim.citations
            if isinstance(c, FieldCitation) and c.version < ctx.version.meta.version
        ]
        findings.append(
            Finding(
                span=claim.span,
                start=positions[0],
                claim_type=claim.claim_type,
                time_meaning=claim.time_meaning,
                status=claim.status,
                origin="ai",
                codes=[],
                citations=[_cite(ctx, c) for c in claim.citations],
                missing_fact=_model_missing(ctx, claim),
                equals_version=max(stale) if claim.status == "stale" else None,
            )
        )
    checked = [
        c.path
        for claim, _, ok in valid
        if ok
        for c in claim.citations
        if isinstance(c, FieldCitation) and c.version == ctx.version.meta.version
    ]
    findings.sort(key=lambda f: f.start)
    return findings, problems, list(dict.fromkeys(checked))


def state_of(
    findings: list[Finding], problems: list[RejectedOutput], check: DraftCheck
) -> ReviewState:
    if problems:
        return "cannotVerify"
    if any(f.status == "sourceConflict" for f in findings):
        return "handover"
    if findings or check.draft_codes:
        return "findings"
    return "noContradictions"


def review_group(
    ctx: Context,
    texts: dict[str, str],
    checks: dict[str, DraftCheck],
    answer: CheckAnswer | None,
    failed: bool,
) -> tuple[dict[str, DraftReview], list[RejectedOutput]]:
    """Every draft of one language group, from one validated answer."""
    stray: list[RejectedOutput] = []
    entries: dict[str, list[DraftClaims]] = {d: [] for d in texts}
    for item in answer.drafts if answer else []:
        if item.draft_id in entries:
            entries[item.draft_id].append(item)
        else:
            stray.append(
                RejectedOutput(draft_id=item.draft_id, reason="draftNotInGroup")
            )
    reviews = {}
    for draft_id, text in texts.items():
        check = checks[draft_id]
        given = entries[draft_id]
        problems: list[RejectedOutput] = []
        checked: list[str] = []
        if failed:
            problems.append(RejectedOutput(draft_id=draft_id, reason="callFailed"))
        elif not given:
            problems.append(RejectedOutput(draft_id=draft_id, reason="draftMissing"))
        elif len(given) > 1:
            problems.append(RejectedOutput(draft_id=draft_id, reason="draftRepeated"))
        if failed or len(given) != 1:
            findings = rule_findings(ctx, check)
        else:
            findings, found, checked = _merge(ctx, draft_id, text, check, given[0])
            problems += found
        reviews[draft_id] = DraftReview(
            draft_id=draft_id,
            state=state_of(findings, problems, check),
            findings=findings,
            rejected=problems,
            fields_checked=checked,
        )
    return reviews, stray
