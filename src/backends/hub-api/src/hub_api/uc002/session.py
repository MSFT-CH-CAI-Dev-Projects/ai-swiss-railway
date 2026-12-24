"""The UC-002 session reducer.

The browser sends the whole event log with every request, and this module
replays it in order. It rejects the first event that breaks a rule and
otherwise derives the session: packages, versions and notes, each draft's
revisions, re-validated check and proposal results, the draft states,
approvals bound to a revision and source snapshot, publication through the
gate, and the template comparison. Nothing is stored on the server, and model
output changes nothing on its own: every state change needs a person's event.
"""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from ..shared import Contract, EventPackage
from .claims import (
    Context,
    DraftInput,
    DraftReview,
    Finding,
    RejectedOutput,
    review_group,
)
from .claims import rule_findings as findings_of
from .contract import CheckAnswer
from .diff import VersionDiff, diff
from .events import (
    TEST_FIXTURE,
    CheckReport,
    Envelope,
    Event,
    Mode,
    ProposalReport,
    Report,
    Snapshot,
    Target,
)
from .fixtures import (
    CHANNELS,
    Case,
    Channel,
    Fixtures,
    Language,
    Note,
    PresetDecision,
    Step,
)
from .gate import GateTestResult, gate, gate_tests
from .proposals import ChangeRejection, Proposal, proposals_for
from .rules import (
    DecisionReason,
    DraftCheck,
    IngestResult,
    NoteConflict,
    Sources,
    Timeline,
    Version,
    build_version,
    check_decision,
    check_draft,
    check_text,
    ingest,
    note_conflicts,
    related_for,
    sources_for,
)
from .template import RegenerationCounts, regeneration_alone, template_drafts

Code = Literal[
    "outOfOrder",
    "stepPending",
    "unexpectedStep",
    "packageNotAccepted",
    "outdatedVersion",
    "wordingFindings",
    "wrongMode",
    "otherSession",
    "outdatedResult",
    "notTestFixture",
    "noProposal",
    "proposalFailsRecheck",
    "alreadyDecided",
    "outdatedRevision",
    "noChange",
    "noteNotOpen",
    "duplicateDraft",
    "draftBlocked",
    "bulkWithFindings",
    "alreadyApproved",
    "nothingToPublish",
    "noGateTests",
]
DraftState = Literal[
    "unchecked", "noContradictions", "findings", "handover", "cannotVerify", "rechecked"
]
RevisionOrigin = Literal["unchanged", "proposal", "edit"]
SnapshotKey = tuple[int, tuple[str, ...]]

STEPS = {"ingestPackage", "receiveNote", "saveVersion"}
BLOCKED: set[DraftState] = {"unchecked", "handover", "cannotVerify"}
WITHOUT_FINDINGS: set[DraftState] = {"noContradictions", "rechecked"}
HELD: set[DraftState] = {"handover", "cannotVerify"}


class Rejected(Exception):
    """The first event of the log that the rules don't allow."""

    def __init__(self, event: Event, code: Code) -> None:
        super().__init__(code)
        self.seq, self.kind, self.code = event.seq, event.kind, code


# State views


class SnapshotView(Contract):
    version: int
    open_notes: list[str]


class IngestView(Contract):
    at: str
    result: IngestResult


class NoteView(Contract):
    id: str
    received_at: str
    effective_from: str
    open: bool
    closed_by: int | None
    conflicts: list[NoteConflict]


class DecisionView(Contract):
    seq: int
    at: str
    note: str
    bay: str
    start: str = Field(alias="from")
    package: str | None
    reason: DecisionReason | None
    holds: bool


class Review(Contract):
    state: DraftState
    findings: list[Finding]
    rejected: list[RejectedOutput]
    fields_checked: list[str]
    check: int | None
    label: Literal["testFixture"] | None
    held: int | None = None


class ProposalView(Contract):
    seq: int
    revision: int | None
    mode: Mode
    run: str
    status: Literal["pending", "accepted", "rejected", "outdated"]
    proposal: Proposal


class ApprovalView(Contract):
    revision: int
    at: str
    current: bool


class PublicationEntry(Contract):
    seq: int
    at: str
    draft_id: str
    revision: int
    origin: RevisionOrigin
    text: str
    version: int
    open_notes: list[str]
    published: bool
    codes: list[str]


class DraftView(Contract):
    id: str
    channel: str
    language: Language
    size: str
    max_chars: int
    based_on: int
    revision: int
    origin: RevisionOrigin
    text: str
    edited: bool
    rules: DraftCheck
    review: Review
    proposal: ProposalView | None
    approval: ApprovalView | None
    approvable: bool
    bulk_approvable: bool
    publication: PublicationEntry | None


class TemplateView(Contract):
    id: str
    text: str
    rules: DraftCheck
    review: Review
    proposal: ProposalView | None


class CheckView(Contract):
    seq: int
    target: Target
    language: Language
    mode: Mode
    run: str
    failure: str | None
    label: Literal["testFixture"] | None
    current: bool
    rejected: list[RejectedOutput]


class AiReviewCounts(Contract):
    """Steps 5 to 8 on both targets; AI-only findings are counted apart."""

    existing_findings: int
    template_findings: int
    ai_only_existing: int
    ai_only_template: int
    existing_handovers: int
    template_handovers: int


class ReviewerEdits(Contract):
    existing: int
    template: Literal["notExercised"] = "notExercised"


class Comparison(Contract):
    snapshot: SnapshotView
    regeneration_alone: RegenerationCounts
    after_ai_review: AiReviewCounts | None
    reviewer_edits: ReviewerEdits
    template_enough: bool


class State(Contract):
    case_id: str
    mode: Mode
    fixture_version: str
    epoch: str
    applied: int
    clock: str
    situation_number: str
    next_step: Step | None
    ingests: list[IngestView]
    versions: list[Version]
    current: int
    diff: VersionDiff | None
    related: list[str]
    notes: list[NoteView]
    decisions: list[DecisionView]
    snapshot: SnapshotView
    drafts: list[DraftView]
    template: list[TemplateView]
    checks: list[CheckView]
    publications: list[PublicationEntry]
    gate_tests: list[GateTestResult] | None
    comparison: Comparison


# Session records


@dataclass(frozen=True)
class Revision:
    number: int
    text: str
    origin: RevisionOrigin
    based_on: int


@dataclass
class CheckRecord:
    seq: int
    report: CheckReport
    key: SnapshotKey
    reviews: dict[str, DraftReview]
    rejected: list[RejectedOutput]


@dataclass
class ProposalRecord:
    seq: int
    report: ProposalReport
    key: SnapshotKey
    proposals: dict[str, Proposal]
    rejected: list[ChangeRejection]


@dataclass
class Approval:
    seq: int
    revision: int
    key: SnapshotKey
    at: str


def group(language: str) -> list[str]:
    return [f"{channel}-{language}" for channel in CHANNELS]


@dataclass
class Session:
    fx: Fixtures
    case: Case
    envelope: Envelope
    clock: str = ""
    applied: int = 0
    step: int = 0
    timeline: Timeline = field(default_factory=Timeline)
    ingests: list[IngestView] = field(default_factory=list)
    revisions: dict[str, list[Revision]] = field(default_factory=dict)
    checks: list[CheckRecord] = field(default_factory=list)
    proposals: list[ProposalRecord] = field(default_factory=list)
    decided: dict[tuple[str, int], Literal["accepted", "rejected"]] = field(
        default_factory=dict
    )
    decisions: list[DecisionView] = field(default_factory=list)
    closed: dict[str, int] = field(default_factory=dict)
    approvals: dict[str, Approval] = field(default_factory=dict)
    publications: list[PublicationEntry] = field(default_factory=list)
    published: set[int] = field(default_factory=set)
    gate_results: list[GateTestResult] | None = None
    edited: set[str] = field(default_factory=set)
    _sources: dict[SnapshotKey, Sources] = field(default_factory=dict)
    _templates: dict[int, dict[str, str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.clock = self.case.opens_at
        for draft in self.fx.drafts[self.case.drafts].drafts:
            self.revisions[draft.id] = [
                Revision(1, draft.text, "unchanged", draft.based_on)
            ]
        for step in self.case.history:
            self._step(step.kind, step.at, step.package, step.note, step.version)

    # Sources

    @property
    def version(self) -> Version:
        return self.timeline.versions[-1]

    @property
    def open_notes(self) -> list[Note]:
        return [n for n in self.timeline.notes if n.id not in self.closed]

    @property
    def key(self) -> SnapshotKey:
        return (self.version.meta.version, tuple(n.id for n in self.open_notes))

    @property
    def sources(self) -> Sources:
        key = self.key
        if key not in self._sources:
            self._sources[key] = sources_for(
                self.fx, self.timeline.versions, self.open_notes
            )
        return self._sources[key]

    @property
    def context(self) -> Context:
        return Context(
            self.fx, list(self.timeline.versions), self.sources, self.open_notes
        )

    def channel(self, draft_id: str) -> Channel:
        return next(
            c for c in self.fx.channels.channels if c.id == draft_id.split("-")[0]
        )

    def rule_check(self, draft_id: str, text: str) -> DraftCheck:
        language = draft_id.split("-")[1]
        return check_draft(
            self.fx,
            self.sources,
            self.channel(draft_id),
            language,  # type: ignore[arg-type]
            text,
        )

    def current(self, draft_id: str) -> Revision:
        return self.revisions[draft_id][-1]

    def template_texts(self) -> dict[str, str]:
        number = self.version.meta.version
        if number not in self._templates:
            self._templates[number] = template_drafts(self.fx, self.version)
        return self._templates[number]

    # Reviews and states

    def _check_for(
        self, target: Target, draft_id: str, revision: int | None
    ) -> CheckRecord | None:
        language = draft_id.split("-")[1]
        for record in reversed(self.checks):
            report = record.report
            if (
                report.target == target
                and report.language == language
                and record.key == self.key
                and (
                    revision is None
                    or report.snapshot.revisions.get(draft_id) == revision
                )
            ):
                return record
        return None

    def review(self, draft_id: str) -> Review:
        revision = self.current(draft_id)
        record = self._check_for("drafts", draft_id, revision.number)
        if record is not None:
            return self._from_record(record, draft_id)
        check = self.rule_check(draft_id, revision.text)
        findings = findings_of(self.context, check)
        earlier = self._check_for("drafts", draft_id, None)
        kept = earlier.reviews.get(draft_id) if earlier is not None else None
        if revision.origin == "unchanged":
            state: DraftState = "unchecked"
        elif earlier is not None and kept is not None and kept.state in HELD:
            # A re-check never clears these; only a claim check of this revision can.
            return Review(
                state=kept.state,
                findings=findings,
                rejected=kept.rejected,
                fields_checked=[],
                check=None,
                label=TEST_FIXTURE if earlier.report.run == TEST_FIXTURE else None,
                held=earlier.seq,
            )
        elif check.state == "handover":
            state = "handover"
        else:
            state = "findings" if findings or check.draft_codes else "rechecked"
        return Review(
            state=state,
            findings=findings,
            rejected=[],
            fields_checked=[],
            check=None,
            label=None,
        )

    def template_review(self, draft_id: str) -> Review:
        record = self._check_for("template", draft_id, None)
        if record is not None:
            return self._from_record(record, draft_id)
        check = self.rule_check(draft_id, self.template_texts()[draft_id])
        return Review(
            state="unchecked",
            findings=findings_of(self.context, check),
            rejected=[],
            fields_checked=[],
            check=None,
            label=None,
        )

    def _from_record(self, record: CheckRecord, draft_id: str) -> Review:
        reviewed = record.reviews[draft_id]
        return Review(
            state=reviewed.state,
            findings=reviewed.findings,
            rejected=reviewed.rejected,
            fields_checked=reviewed.fields_checked,
            check=record.seq,
            label=TEST_FIXTURE if record.report.run == TEST_FIXTURE else None,
        )

    def _proposal_for(
        self, target: Target, draft_id: str, revision: int | None
    ) -> ProposalRecord | None:
        for record in reversed(self.proposals):
            if (
                record.report.target == target
                and draft_id in record.proposals
                and record.key == self.key
                and (
                    revision is None
                    or record.report.snapshot.revisions.get(draft_id) == revision
                )
            ):
                return record
        return None

    # Replay

    def apply(self, event: Event) -> None:
        code = self.gate(event)
        if code:
            raise Rejected(event, code)
        self._do(event)
        self.applied += 1
        self.clock = event.at

    def gate(self, event: Event) -> Code | None:
        if event.seq != self.applied + 1 or event.at < self.clock:
            return "outOfOrder"
        script = self.case.script
        pending = script[self.step] if self.step < len(script) else None
        if event.kind in STEPS:
            return self._gate_step(event, pending)
        if pending is not None and event.at > pending.at:
            return "stepPending"
        match event.kind:
            case "checkResult":
                assert event.check is not None
                return self._gate_check(event.check)
            case "proposalResult":
                assert event.proposal is not None
                return self._gate_result(event.proposal)
            case "acceptProposal" | "rejectProposal":
                return self._gate_proposal_action(event)
            case "editDraft":
                revision = self.current(event.draft_id or "")
                if event.revision != revision.number:
                    return "outdatedRevision"
                return "noChange" if event.text == revision.text else None
            case "recordDecision":
                assert event.decision is not None
                open_ids = {n.id for n in self.open_notes}
                return None if event.decision.note in open_ids else "noteNotOpen"
            case "approveDrafts":
                return self._gate_approval(event)
            case "publish":
                return None if self._to_publish() else "nothingToPublish"
            case "runGateTests":
                tests = [t for t in self.fx.cases.gate_tests if t.case == self.case.id]
                return None if tests else "noGateTests"
        return "unexpectedStep"

    def _gate_step(self, event: Event, pending: Step | None) -> Code | None:
        if pending is None or pending.kind != event.kind or pending.at != event.at:
            return "unexpectedStep"
        if event.kind == "ingestPackage":
            return None if event.package == pending.package else "unexpectedStep"
        if event.kind == "receiveNote":
            return None if event.note == pending.note else "unexpectedStep"
        save = self.fx.situation.save(pending.version or 0)
        if event.package != save.package:
            return "unexpectedStep"
        if self.timeline.last is None or self.timeline.last.package_id != save.package:
            return "packageNotAccepted"
        if event.base != self.version.meta.version:
            return "outdatedVersion"
        return self._gate_wording(event, pending.version or 0)

    def _gate_wording(self, event: Event, number: int) -> Code | None:
        """Adjusted wording passes step 4 against the version it would save."""
        if not event.wording:
            return None
        preset = self._build(number, None)
        candidate = self._build(number, event.wording)
        open_notes = [
            n for n in self.open_notes if n.id not in self._closing(candidate)
        ]
        sources = Sources(
            version=candidate,
            earlier=list(self.timeline.versions),
            related=related_for(self.fx, candidate),
            conflicts=note_conflicts(self.fx, candidate, open_notes),
        )
        for element, texts in event.wording.items():
            for language, text in texts.items():
                if text == preset.texts[element][language]:
                    continue
                claims = check_text(self.fx, sources, language, text)
                if any(c.status != "supported" for c in claims):
                    return "wordingFindings"
        return None

    def _gate_result(self, report: Report) -> Code | None:
        if report.mode != self.envelope.mode:
            return "wrongMode"
        if report.epoch != self.envelope.epoch:
            return "otherSession"
        snapshot = report.snapshot
        if (snapshot.version, tuple(sorted(snapshot.open_notes))) != (
            self.key[0],
            tuple(sorted(self.key[1])),
        ):
            return "outdatedResult"
        if report.target == "drafts":
            drafts = group(report.language)
            if set(snapshot.revisions) != set(drafts) or any(
                snapshot.revisions[d] != self.current(d).number for d in drafts
            ):
                return "outdatedResult"
        return None

    def _gate_check(self, report: CheckReport) -> Code | None:
        code = self._gate_result(report)
        if code:
            return code
        fixed = self._fixed(report)
        if fixed is not None:
            ok = report.run == TEST_FIXTURE and report.answer == fixed
        else:
            ok = report.run != TEST_FIXTURE
        return None if ok else "notTestFixture"

    def _fixed(self, report: Report) -> CheckAnswer | None:
        return self.fixed_answer(report.target, report.language)

    def fixed_answer(self, target: Target, language: str) -> CheckAnswer | None:
        """Case B′'s test fixture answers its group's drafts in every mode."""
        if target != "drafts" or language not in self.case.fixed_responses:
            return None
        return self.fx.fixed[f"{self.case.id}-{language}"]

    # What a claim check reads

    def check_drafts(self, target: Target, language: str) -> list[DraftInput]:
        """The group's current revisions, or its template output."""
        if target == "template":
            texts = self.template_texts()
            number = self.version.meta.version
            return [DraftInput(d, number, texts[d], False) for d in group(language)]
        return [
            DraftInput(d, r.based_on, r.text, r.origin == "edit")
            for d in group(language)
            for r in [self.current(d)]
        ]

    def snapshot(self, target: Target, language: str) -> Snapshot:
        version, notes = self.key
        revisions = (
            {}
            if target == "template"
            else {d: self.current(d).number for d in group(language)}
        )
        return Snapshot(version=version, open_notes=list(notes), revisions=revisions)

    def _pending_proposal(
        self, draft_id: str
    ) -> tuple[ProposalRecord, Proposal] | None:
        revision = self.current(draft_id).number
        record = self._proposal_for("drafts", draft_id, revision)
        if record is None:
            return None
        return record, record.proposals[draft_id]

    def _gate_proposal_action(self, event: Event) -> Code | None:
        draft_id = event.draft_id or ""
        if event.revision != self.current(draft_id).number:
            return "outdatedRevision"
        found = self._pending_proposal(draft_id)
        if found is None or found[1].text is None:
            return "noProposal"
        record, proposal = found
        if (draft_id, record.seq) in self.decided:
            return "alreadyDecided"
        if event.kind == "acceptProposal" and not (
            proposal.recheck and proposal.recheck.passed
        ):
            return "proposalFailsRecheck"
        return None

    def _gate_approval(self, event: Event) -> Code | None:
        listed = event.drafts or []
        ids = [d.draft_id for d in listed]
        if len(ids) != len(set(ids)):
            return "duplicateDraft"
        states = {}
        for item in listed:
            if item.revision != self.current(item.draft_id).number:
                return "outdatedRevision"
            approval = self.approvals.get(item.draft_id)
            if (
                approval
                and approval.revision == item.revision
                and approval.key == self.key
            ):
                return "alreadyApproved"
            states[item.draft_id] = self.review(item.draft_id).state
        if any(state in BLOCKED for state in states.values()):
            return "draftBlocked"
        if len(listed) > 1 and any(s not in WITHOUT_FINDINGS for s in states.values()):
            return "bulkWithFindings"
        return None

    def _do(self, event: Event) -> None:
        match event.kind:
            case "ingestPackage" | "receiveNote" | "saveVersion":
                step = self.case.script[self.step]
                self._step(
                    event.kind,
                    event.at,
                    event.package,
                    event.note,
                    step.version,
                    event.wording,
                )
                self.step += 1
            case "checkResult":
                assert event.check is not None
                self._record_check(event.seq, event.check)
            case "proposalResult":
                assert event.proposal is not None
                self._record_proposals(event.seq, event.proposal)
            case "acceptProposal":
                draft_id = event.draft_id or ""
                found = self._pending_proposal(draft_id)
                assert found is not None and found[1].text is not None
                record, proposal = found
                self.decided[(draft_id, record.seq)] = "accepted"
                self._revise(draft_id, proposal.text or "", "proposal")
            case "rejectProposal":
                draft_id = event.draft_id or ""
                found = self._pending_proposal(draft_id)
                assert found is not None
                self.decided[(draft_id, found[0].seq)] = "rejected"
            case "editDraft":
                draft_id = event.draft_id or ""
                self._revise(draft_id, event.text or "", "edit")
                self.edited.add(draft_id)
            case "recordDecision":
                self._decide(event)
            case "approveDrafts":
                for item in event.drafts or []:
                    self.approvals[item.draft_id] = Approval(
                        event.seq, item.revision, self.key, event.at
                    )
            case "publish":
                self._publish(event)
            case "runGateTests":
                self.gate_results = gate_tests(self.fx, self.sources)

    # Steps and versions

    def _step(
        self,
        kind: str,
        at: str,
        package_id: str | None,
        note_id: str | None,
        number: int | None,
        wording: dict | None = None,
    ) -> None:
        timeline = self.timeline
        if kind == "ingestPackage":
            package = self.fx.package(package_id or "")
            assert package is not None
            result = ingest(package, timeline.last, self.fx.golden.package_approval)
            timeline.ingests.append(result)
            self.ingests.append(IngestView(at=at, result=result))
            if result.accepted:
                timeline.accepted[package.package_id] = (package, result)
                timeline.last = package
        elif kind == "receiveNote":
            timeline.notes.append(
                next(n for n in self.fx.notes.notes if n.id == note_id)
            )
        else:
            timeline.versions.append(self._build(number or 0, wording))
            self._close()

    def _build(self, number: int, wording: dict | None) -> Version:
        save = self.fx.situation.save(number)
        last: EventPackage | None = self.timeline.last
        assert last is not None and last.package_id == save.package
        previous = self.timeline.versions[-1] if self.timeline.versions else None
        if wording:
            texts = {e: dict(t) for e, t in save.texts.items()}
            for element, adjusted in wording.items():
                base = texts.get(element) or (
                    previous.texts[element] if previous else {}
                )
                texts[element] = {**base, **adjusted}
            save = save.model_copy(update={"texts": texts})
        return build_version(self.fx.situation.situation_number, save, last, previous)

    # Notes and handover

    def _closing(self, version: Version) -> set[str]:
        """Notes a holding decision closes once this version is saved."""
        return {
            d.note
            for d in self.decisions
            if d.holds and d.package == version.meta.package
        }

    def _close(self) -> None:
        for decision in self.decisions:
            if not decision.holds or decision.note in self.closed:
                continue
            saved = next(
                (
                    v.meta.version
                    for v in self.timeline.versions
                    if v.meta.package == decision.package
                ),
                None,
            )
            if saved is not None:
                self.closed[decision.note] = saved

    def _decide(self, event: Event) -> None:
        decision = event.decision
        assert decision is not None
        note = next(n for n in self.open_notes if n.id == decision.note)
        preset = PresetDecision(
            id=f"event-{event.seq}",
            note=decision.note,
            bay=decision.bay,
            start=decision.start,
            package=decision.package,
        )
        reason = check_decision(preset, note, self.timeline.accepted)
        self.decisions.append(
            DecisionView(
                seq=event.seq,
                at=event.at,
                note=decision.note,
                bay=decision.bay,
                start=decision.start,
                package=decision.package,
                reason=reason,
                holds=reason is None,
            )
        )
        self._close()

    # Drafts

    def _revise(self, draft_id: str, text: str, origin: RevisionOrigin) -> None:
        number = self.current(draft_id).number + 1
        self.revisions[draft_id].append(
            Revision(number, text, origin, self.version.meta.version)
        )

    def _texts(self, report: Report) -> dict[str, str]:
        drafts = group(report.language)
        if report.target == "template":
            template = self.template_texts()
            return {d: template[d] for d in drafts}
        return {d: self.current(d).text for d in drafts}

    def _record_check(self, seq: int, report: CheckReport) -> None:
        texts = self._texts(report)
        checks = {d: self.rule_check(d, t) for d, t in texts.items()}
        reviews, stray = review_group(
            self.context, texts, checks, report.answer, report.failure is not None
        )
        self.checks.append(CheckRecord(seq, report, self.key, reviews, stray))

    def _record_proposals(self, seq: int, report: ProposalReport) -> None:
        texts = self._texts(report)
        findings: dict[str, list[Finding] | None] = {}
        for draft_id in texts:
            review = (
                self.review(draft_id)
                if report.target == "drafts"
                else self.template_review(draft_id)
            )
            findings[draft_id] = review.findings if review.state == "findings" else None
        proposals, stray = (
            proposals_for(self.context, report.language, texts, findings, report.answer)
            if report.answer
            else ({}, [])
        )
        self.proposals.append(ProposalRecord(seq, report, self.key, proposals, stray))

    def _to_publish(self) -> list[tuple[str, Approval]]:
        found = []
        for draft_id, approval in self.approvals.items():
            if (
                approval.revision == self.current(draft_id).number
                and approval.key == self.key
                and approval.seq not in self.published
            ):
                found.append((draft_id, approval))
        order = list(self.revisions)
        return sorted(found, key=lambda item: order.index(item[0]))

    def _publish(self, event: Event) -> None:
        for draft_id, approval in self._to_publish():
            revision = self.current(draft_id)
            state = self.review(draft_id).state
            result = gate(
                self.fx,
                self.sources,
                draft_id,
                revision.text,
                revision.origin,
                state=state if state in ("handover", "cannotVerify") else None,  # type: ignore[arg-type]
            )
            self.published.add(approval.seq)
            self.publications.append(
                PublicationEntry(
                    seq=event.seq,
                    at=event.at,
                    draft_id=draft_id,
                    revision=revision.number,
                    origin=revision.origin,
                    text=revision.text,
                    version=self.key[0],
                    open_notes=list(self.key[1]),
                    published=not result.blocked,
                    codes=result.codes,
                )
            )

    # The state

    def _proposal_view(
        self, target: Target, draft_id: str, revision: int | None
    ) -> ProposalView | None:
        for record in reversed(self.proposals):
            report = record.report
            if report.target != target or draft_id not in record.proposals:
                continue
            made_for = report.snapshot.revisions.get(draft_id)
            decided = self.decided.get((draft_id, record.seq))
            if decided:
                status = decided
            elif record.key == self.key and made_for == revision:
                status = "pending"
            else:
                status = "outdated"
            return ProposalView(
                seq=record.seq,
                revision=made_for,
                mode=report.mode,
                run=report.run,
                status=status,
                proposal=record.proposals[draft_id],
            )
        return None

    def _draft_view(self, draft_id: str) -> DraftView:
        draft = next(
            d for d in self.fx.drafts[self.case.drafts].drafts if d.id == draft_id
        )
        channel = self.channel(draft_id)
        revision = self.current(draft_id)
        review = self.review(draft_id)
        approval = self.approvals.get(draft_id)
        current = bool(
            approval
            and approval.revision == revision.number
            and approval.key == self.key
        )
        approvable = review.state not in BLOCKED and not current
        return DraftView(
            id=draft_id,
            channel=channel.id,
            language=draft.language,
            size=channel.size,
            max_chars=channel.max_chars,
            based_on=draft.based_on,
            revision=revision.number,
            origin=revision.origin,
            text=revision.text,
            edited=draft_id in self.edited,
            rules=self.rule_check(draft_id, revision.text),
            review=review,
            proposal=self._proposal_view("drafts", draft_id, revision.number),
            approval=ApprovalView(
                revision=approval.revision, at=approval.at, current=current
            )
            if approval
            else None,
            approvable=approvable,
            bulk_approvable=approvable and review.state in WITHOUT_FINDINGS,
            publication=next(
                (p for p in reversed(self.publications) if p.draft_id == draft_id),
                None,
            ),
        )

    def _ai_review(self) -> AiReviewCounts | None:
        """Both targets' claim checks at this snapshot, or None until both ran;
        the existing drafts count as received (revision 1)."""
        existing, template = [], []
        for draft_id in self.revisions:
            record = self._check_for("drafts", draft_id, 1)
            other = self._check_for("template", draft_id, None)
            if record is None or other is None:
                return None
            existing.append(record.reviews[draft_id])
            template.append(other.reviews[draft_id])

        def count(reviews: list[DraftReview], state: str) -> int:
            return sum(r.state == state for r in reviews)

        def ai_only(reviews: list[DraftReview]) -> int:
            return sum(f.origin == "ai" for r in reviews for f in r.findings)

        return AiReviewCounts(
            existing_findings=count(existing, "findings"),
            template_findings=count(template, "findings"),
            ai_only_existing=ai_only(existing),
            ai_only_template=ai_only(template),
            existing_handovers=count(existing, "handover"),
            template_handovers=count(template, "handover"),
        )

    def comparison(self) -> Comparison:
        received = {d.id: d.text for d in self.fx.drafts[self.case.drafts].drafts}
        regeneration = regeneration_alone(
            self.fx, self.sources, received, self.template_texts()
        )
        after = self._ai_review()
        r = regeneration
        equal = (
            r.existing_issues == r.template_issues
            and r.existing_gate_blocks == r.template_gate_blocks
            and r.existing_handovers == r.template_handovers
            and r.template_gate_blocks == 0
            and r.template_handovers == 0
        )
        if after is not None:
            equal = equal and (
                after.existing_findings == after.template_findings
                and after.ai_only_existing == after.ai_only_template
                and after.existing_handovers == after.template_handovers
            )
        return Comparison(
            snapshot=self._snapshot(),
            regeneration_alone=regeneration,
            after_ai_review=after,
            reviewer_edits=ReviewerEdits(existing=len(self.edited)),
            template_enough=equal,
        )

    def _snapshot(self) -> SnapshotView:
        return SnapshotView(version=self.key[0], open_notes=list(self.key[1]))

    def state(self) -> State:
        versions = self.timeline.versions
        script = self.case.script
        template = self.template_texts()
        return State(
            case_id=self.case.id,
            mode=self.envelope.mode,
            fixture_version=self.envelope.fixture_version,
            epoch=self.envelope.epoch,
            applied=self.applied,
            clock=self.clock,
            situation_number=self.fx.situation.situation_number,
            next_step=script[self.step] if self.step < len(script) else None,
            ingests=self.ingests,
            versions=list(versions),
            current=self.version.meta.version,
            diff=diff(versions[-2], versions[-1]) if len(versions) > 1 else None,
            related=[r.situation_number for r in self.sources.related],
            notes=[
                NoteView(
                    id=n.id,
                    received_at=n.received_at,
                    effective_from=n.effective_from,
                    open=n.id not in self.closed,
                    closed_by=self.closed.get(n.id),
                    conflicts=[c for c in self.sources.conflicts if c.note == n.id],
                )
                for n in self.timeline.notes
            ],
            decisions=self.decisions,
            snapshot=self._snapshot(),
            drafts=[self._draft_view(d) for d in self.revisions],
            template=[
                TemplateView(
                    id=d,
                    text=template[d],
                    rules=self.rule_check(d, template[d]),
                    review=self.template_review(d),
                    proposal=self._proposal_view("template", d, None),
                )
                for d in self.revisions
            ],
            checks=[
                CheckView(
                    seq=record.seq,
                    target=record.report.target,
                    language=record.report.language,
                    mode=record.report.mode,
                    run=record.report.run,
                    failure=record.report.failure,
                    label=TEST_FIXTURE if record.report.run == TEST_FIXTURE else None,
                    current=record.key == self.key,
                    rejected=record.rejected,
                )
                for record in self.checks
            ],
            publications=self.publications,
            gate_tests=self.gate_results,
            comparison=self.comparison(),
        )


def replay(fx: Fixtures, envelope: Envelope) -> Session:
    """Replay the log, or raise `Rejected` for the first disallowed event."""
    session = Session(fx, fx.cases.case(envelope.case_id), envelope)
    for event in envelope.events:
        session.apply(event)
    return session
