"""Plain-code rules of UC-002: ingest, versions and the step 4 checks.

No model is involved. Every function is pure: it reads the validated fixtures
and the session's accepted packages and versions, and returns typed results
that the reducer, the gate and the template comparison share.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import Field

from ..shared import (
    ApproverRole,
    Contract,
    EventPackage,
    PackageApproval,
    PackageField,
    Replacement,
    ServiceSegment,
    changed_fields,
    required_roles,
)
from .fixtures import (
    ELEMENTS,
    Channel,
    Element,
    Fixtures,
    Language,
    Note,
    PresetDecision,
    Related,
    Save,
    Step,
)

ClaimType = Literal["bay", "time", "duration", "stepFree"]
TimeMeaning = Literal["reopening", "nextInformation", "bay", "other"]
Status = Literal["supported", "contradiction", "stale", "unsupported", "sourceConflict"]
Code = Literal[
    "bayNotInForce",
    "bayTimeMissing",
    "bayTimeNotBoundary",
    "reopeningWithoutForecast",
    "timeMeaningMismatch",
    "validityEndInText",
    "timeWithoutSource",
    "stepFreeWithoutRoute",
    "stepFreeDuringOutage",
    "durationMismatch",
    "sourceConflict",
]
CODES: tuple[str, ...] = Code.__args__
DraftCode = Literal["missingElement", "tooLong"]
DecisionReason = Literal[
    "noPackage",
    "packageNotAccepted",
    "packageUnrelated",
    "valueNotInPackage",
    "intervalNotInPackage",
]
RuleState = Literal["pass", "findings", "handover"]

SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ])")
CLOCK = re.compile(r"(?<![\d:])([01]\d|2[0-3]):[0-5]\d(?![\d:])")
END_OF_DAY = "24:00"


def _clock(stamp: str) -> str:
    return stamp[-5:]


def _day(stamp: str) -> datetime:
    return datetime.strptime(stamp[:10], "%d.%m.%Y")


# Ingest (step 1)


class IngestResult(Contract):
    package: str
    after: str | None
    accepted: bool
    changed_fields: list[PackageField]
    required_approvers: list[ApproverRole]
    missing_approvers: list[ApproverRole]
    missing_labels: list[str]


def ingest(
    package: EventPackage,
    last_accepted: EventPackage | None,
    rules: list[PackageApproval],
) -> IngestResult:
    """Approvals by changed field against the last accepted package."""
    before = last_accepted.model_dump(by_alias=True) if last_accepted else None
    changed = changed_fields(package.model_dump(by_alias=True), before)
    required = required_roles(changed, rules)
    labels = {r.role: r.label for r in rules}
    missing = [role for role in required if labels[role] not in package.approved_by]
    return IngestResult(
        package=package.package_id,
        after=last_accepted.package_id if last_accepted else None,
        accepted=not missing,
        changed_fields=changed,
        required_approvers=required,
        missing_approvers=missing,
        missing_labels=[labels[role] for role in missing],
    )


# Versions (steps 1 and 2)


class Meta(Contract):
    situation_number: str
    version: int
    versioned_at: str
    package: str


class Times(Contract):
    next_information_at: str | None
    reopening_forecast: str | None
    validity_end: str


class Version(Contract):
    meta: Meta
    cause: str | None
    cause_status: Literal["suspected", "confirmed"]
    cause_basis: list[str]
    closed_track_section: str
    service_segment: ServiceSegment
    replacement: list[Replacement]
    times: Times
    duration: str
    step_free_route: str | None
    texts: dict[Element, dict[Language, str | None]]

    @property
    def clock(self) -> str:
        return _clock(self.meta.versioned_at)

    def facts(self) -> dict:
        """The approved and editorial fields by alias, without the wording."""
        return self.model_dump(by_alias=True, exclude={"texts"})


def build_version(
    situation_number: str,
    save: Save,
    package: EventPackage,
    previous: Version | None,
) -> Version:
    """A save of the last accepted package: its facts one to one, except that
    `replacement` keeps only entries still in force at the save; wording
    carries forward except for the elements the save changes."""
    texts = dict(previous.texts) if previous else {}
    texts.update(save.texts)
    at = _clock(save.versioned_at)
    return Version(
        meta=Meta(
            situation_number=situation_number,
            version=save.version,
            versioned_at=save.versioned_at,
            package=package.package_id,
        ),
        cause=package.cause,
        cause_status=package.cause_status,
        cause_basis=package.cause_basis,
        closed_track_section=package.closed_track_section,
        service_segment=package.service_segment,
        replacement=[r for r in package.replacement if r.until is None or r.until > at],
        times=Times(
            next_information_at=save.next_information_at,
            reopening_forecast=package.reopening_forecast,
            validity_end=save.validity_end,
        ),
        duration=save.duration,
        step_free_route=save.step_free_route,
        texts={e: texts[e] for e in ELEMENTS if e in texts},
    )


def related_for(fx: Fixtures, version: Version) -> list[Related]:
    """Active related situations at the segment's stations and the bus stops."""
    stations = set(version.service_segment.no_trains_between)
    stops = {r.stop for r in version.replacement}
    day = _day(version.meta.versioned_at)
    return [
        r
        for r in fx.situation.related
        if (r.station in stations or r.stop in stops)
        and _day(r.active_since) <= day
        and (r.active_until is None or day <= _day(r.active_until))
    ]


# Text (step 4)


@dataclass(frozen=True)
class Sentence:
    start: int
    text: str

    @property
    def body(self) -> str:
        """The sentence without its closing punctuation."""
        return self.text.rstrip(".!?")


def sentences(text: str) -> list[Sentence]:
    """Split at line breaks, then after «.», «!» or «?» before a capital."""
    found = []
    line_start = 0
    for line in text.split("\n"):
        start = 0
        for end in SENTENCE_END.finditer(line):
            found.append(Sentence(line_start + start, line[start : end.start()]))
            start = end.end()
        found.append(Sentence(line_start + start, line[start:]))
        line_start += len(line) + 1
    return [s for s in found if s.text.strip()]


def _cue(words: list[str]) -> re.Pattern[str]:
    alternatives = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(rf"(?<!\w)(?:{alternatives})", re.IGNORECASE)


@dataclass(frozen=True)
class Cues:
    bay: re.Pattern[str]
    reopening: re.Pattern[str]
    next_information: re.Pattern[str]
    step_free: re.Pattern[str]
    duration: re.Pattern[str]
    starts: re.Pattern[str]
    ends: re.Pattern[str]


def cues(fx: Fixtures, language: Language) -> Cues:
    cue = fx.cues.languages[language]
    words = "|".join(re.escape(w) for w in cue.bay_words)

    def timed(words: list[str]) -> re.Pattern[str]:
        alternatives = "|".join(re.escape(w) for w in words)
        return re.compile(rf"(?<!\w)(?i:{alternatives})\s+({CLOCK.pattern})")

    return Cues(
        bay=re.compile(rf"(?<!\w)(?i:{words})\s+([A-Z])(?!\w)"),
        reopening=_cue(cue.reopening),
        next_information=_cue(cue.next_information),
        step_free=_cue(cue.step_free),
        duration=_cue(cue.duration),
        starts=timed(cue.start),
        ends=timed(cue.until),
    )


# Sources and results


class NoteConflict(Contract):
    """A note's bay for a time window that the version states differently:
    from `start` on, or, for a note that names only an end, up to `until`."""

    note: str
    received_at: str
    passage: str
    bay: str
    start: str | None = Field(alias="from")
    until: str | None
    conflicts_with: str
    version: int
    version_bay: str | None
    version_until: str | None
    stop: str


@dataclass(frozen=True)
class Sources:
    """What step 4 checks against: the current version, the earlier ones, the
    related situations and the conflicts of the open notes."""

    version: Version
    earlier: list[Version] = field(default_factory=list)
    related: list[Related] = field(default_factory=list)
    conflicts: list[NoteConflict] = field(default_factory=list)


class RuleClaim(Contract):
    span: str
    start: int
    claim_type: ClaimType
    time_meaning: TimeMeaning | None = None
    status: Status
    codes: list[Code]
    equals_version: int | None = None
    missing_fact: str | None = None
    situation: str | None = None

    def summary(self) -> dict:
        """The finding as the evaluation records it."""
        return self.model_dump(by_alias=True, exclude_none=True, exclude={"start"})


class DraftCheck(Contract):
    draft_id: str
    claims: list[RuleClaim]
    draft_codes: list[DraftCode]
    missing_elements: list[Element]
    length: int

    @property
    def findings(self) -> list[RuleClaim]:
        return [c for c in self.claims if c.status != "supported"]

    @property
    def has_issues(self) -> bool:
        """A rule finding other than a handover, or a draft rule."""
        return bool(self.draft_codes) or any(
            c.status != "sourceConflict" for c in self.findings
        )

    @property
    def state(self) -> RuleState:
        if any(c.status == "sourceConflict" for c in self.claims):
            return "handover"
        if self.findings or self.draft_codes:
            return "findings"
        return "pass"

    @property
    def codes(self) -> list[str]:
        found = {code for c in self.findings for code in c.codes}
        return [c for c in CODES if c in found] + list(self.draft_codes)


# Claim checks


def _entries_ok(letter: str, clocks: set[str], version: Version) -> bool:
    """A bay passes when an entry names it and the sentence names the entry's
    end, and its start if it starts after the version was saved."""
    for entry in version.replacement:
        if entry.bay != letter:
            continue
        if entry.until is not None and entry.until not in clocks:
            continue
        if entry.start > version.clock and entry.start not in clocks:
            continue
        return True
    return False


def _bay_codes(letter: str, clocks: set[str], version: Version) -> list[Code]:
    if _entries_ok(letter, clocks, version):
        return []
    if any(e.bay == letter for e in version.replacement):
        return ["bayTimeMissing"]
    return ["bayNotInForce"]


def _boundaries(version: Version) -> set[str]:
    return {e.start for e in version.replacement} | {
        e.until for e in version.replacement if e.until
    }


def _time_codes(time: str, meaning: TimeMeaning, version: Version) -> list[Code]:
    times = version.times
    forecast = times.reopening_forecast and _clock(times.reopening_forecast)
    codes: list[Code] = []
    if meaning == "reopening":
        if not forecast:
            codes.append("reopeningWithoutForecast")
        elif time != forecast:
            codes.append("timeMeaningMismatch")
    if time == _clock(times.validity_end):
        codes.append("validityEndInText")
    elif time == times.next_information_at and meaning != "nextInformation":
        codes.append("timeMeaningMismatch")
    if meaning == "nextInformation" and time != times.next_information_at:
        codes.append("timeMeaningMismatch")
    if meaning == "bay" and time not in _boundaries(version):
        codes.append("bayTimeNotBoundary")
    if meaning == "other" and not codes and time not in _boundaries(version):
        codes.append("timeWithoutSource")
    return [c for c in CODES if c in codes]


# Catalogue sentences


def resolve(facts: object, path: str) -> object:
    """A value of the facts by alias path, such as `replacement[0].bay`."""
    for name, index in re.findall(r"([A-Za-z]+)(?:\[(\d+)\])?", path):
        facts = facts[name]  # type: ignore[index]
        if index:
            facts = facts[int(index)]  # type: ignore[index]
    return facts


def when_matches(when: dict, version: Version, related: list[Related]) -> bool:
    """A sentence applies when every field it names has the stated value."""
    facts = version.facts()
    for path, wanted in when.items():
        if path.startswith("related."):
            key = path.removeprefix("related.")
            if not any(r.model_dump(by_alias=True)[key] == wanted for r in related):
                return False
        elif resolve(facts, path) != wanted:
            return False
    return True


def fill(text: str, values: dict[str, str]) -> str:
    """Fill a sentence's gaps; a gap without a value raises KeyError."""
    return re.sub(r"\{(\w+)\}", lambda m: values[m.group(1)], text)


def gap_values(version: Version, related: list[Related]) -> dict[str, str]:
    stop_a, stop_b = version.service_segment.no_trains_between
    values = {"stopA": stop_a, "stopB": stop_b}
    if version.times.next_information_at:
        values["time"] = version.times.next_information_at
    if related:
        values |= {"track": related[0].track, "station": related[0].station}
    return values


def catalogue_texts(
    fx: Fixtures,
    slot: str,
    language: Language,
    version: Version,
    related: list[Related],
) -> set[str]:
    """Every size of the filled catalogue sentences that apply to a slot."""
    values = gap_values(version, related)
    texts = set()
    for sentence in fx.catalogue.sentences:
        if sentence.slot != slot or not when_matches(sentence.when, version, related):
            continue
        for text in sentence.texts[language].values():
            try:
                texts.add(fill(text, values))
            except KeyError:
                continue
    return texts


@dataclass
class _Checker:
    fx: Fixtures
    sources: Sources
    language: Language
    cue: Cues

    def check(self, text: str) -> list[RuleClaim]:
        claims: list[RuleClaim] = []
        for sentence in sentences(text):
            claims += self._sentence(sentence)
        return sorted(claims, key=lambda c: c.start)

    def _sentence(self, s: Sentence) -> list[RuleClaim]:
        clocks = {m.group(0) for m in CLOCK.finditer(s.text)}
        bays = list(self.cue.bay.finditer(s.text))
        claims = [self._bay(s, m, clocks) for m in bays]
        meaning = self._meaning(s, bool(bays))
        for m in CLOCK.finditer(s.text):
            claims.append(self._time(s, m, meaning))
        if self.cue.step_free.search(s.text):
            claims.append(self._step_free(s))
        if self.cue.duration.search(s.text):
            claims.append(self._duration(s))
        return claims

    def _meaning(self, s: Sentence, has_bay: bool) -> TimeMeaning:
        if self.cue.reopening.search(s.text):
            return "reopening"
        if self.cue.next_information.search(s.text):
            return "nextInformation"
        return "bay" if has_bay else "other"

    def _stale(self, passes) -> int | None:
        for version in reversed(self.sources.earlier):
            if passes(version):
                return version.meta.version
        return None

    def _claim(
        self,
        s: Sentence,
        span: str,
        offset: int,
        claim_type: ClaimType,
        codes: list[Code],
        passes,
        **extra: object,
    ) -> RuleClaim:
        stale = self._stale(passes) if codes else None
        if not codes:
            status: Status = "supported"
        elif "reopeningWithoutForecast" in codes:
            status = "unsupported"
            extra["missing_fact"] = "times.reopeningForecast"
        elif stale is not None:
            status = "stale"
        else:
            status = "contradiction"
        return RuleClaim(
            span=span,
            start=s.start + offset,
            claim_type=claim_type,
            status=status,
            codes=codes,
            equals_version=stale,
            **extra,  # type: ignore[arg-type]
        )

    def _bay(self, s: Sentence, m: re.Match[str], clocks: set[str]) -> RuleClaim:
        letter = m.group(1)
        version = self.sources.version
        codes = _bay_codes(letter, clocks, version)
        conflict = self._conflict(letter, version)
        if conflict:
            return RuleClaim(
                span=m.group(0),
                start=s.start + m.start(),
                claim_type="bay",
                status="sourceConflict",
                codes=[*codes, "sourceConflict"],
            )
        return self._claim(
            s,
            m.group(0),
            m.start(),
            "bay",
            codes,
            lambda v: not _bay_codes(letter, clocks, v),
        )

    def _conflict(self, letter: str, version: Version) -> bool:
        return any(
            entry.bay == letter != conflict.bay and covers(entry, conflict)
            for conflict in self.sources.conflicts
            for entry in version.replacement
        )

    def _time(self, s: Sentence, m: re.Match[str], meaning: TimeMeaning) -> RuleClaim:
        time = m.group(0)
        codes = _time_codes(time, meaning, self.sources.version)
        return self._claim(
            s,
            time,
            m.start(),
            "time",
            codes,
            lambda v: not _time_codes(time, meaning, v),
            time_meaning=meaning,
        )

    def _step_free(self, s: Sentence) -> RuleClaim:
        version = self.sources.version
        outages = [r for r in self.sources.related if r.alert_cause == "liftFailure"]
        allowed = catalogue_texts(
            self.fx, "accessibility", self.language, version, outages
        )
        codes: list[Code] = []
        if s.text not in allowed:
            if version.step_free_route is None:
                codes.append("stepFreeWithoutRoute")
            if outages:
                codes.append("stepFreeDuringOutage")
        return RuleClaim(
            span=s.body,
            start=s.start,
            claim_type="stepFree",
            status="contradiction" if codes else "supported",
            codes=codes,
            situation=outages[0].situation_number if codes and outages else None,
        )

    def _duration(self, s: Sentence) -> RuleClaim:
        def texts(v: Version) -> set[str]:
            return catalogue_texts(self.fx, "duration", self.language, v, [])

        codes: list[Code] = (
            [] if s.text in texts(self.sources.version) else ["durationMismatch"]
        )
        return self._claim(
            s, s.body, 0, "duration", codes, lambda v: s.text in texts(v)
        )


def check_text(
    fx: Fixtures, sources: Sources, language: Language, text: str
) -> list[RuleClaim]:
    """Step 4's claim checks on any passenger text, such as version wording."""
    return _Checker(fx, sources, language, cues(fx, language)).check(text)


def check_draft(
    fx: Fixtures, sources: Sources, channel: Channel, language: Language, text: str
) -> DraftCheck:
    """Step 4 on one draft text: every detected claim, and the draft rules."""
    claims = check_text(fx, sources, language, text)
    texts = sources.version.texts
    missing = [
        e for e in channel.required_elements if (texts[e][language] or "") not in text
    ]
    codes: list[DraftCode] = []
    if missing:
        codes.append("missingElement")
    if len(text) > channel.max_chars:
        codes.append("tooLong")
    return DraftCheck(
        draft_id=f"{channel.id}-{language}",
        claims=claims,
        draft_codes=codes,
        missing_elements=missing,
        length=len(text),
    )


# Notes and handover (steps 3, 6 and 9)


def note_conflicts(
    fx: Fixtures, version: Version, notes: list[Note]
) -> list[NoteConflict]:
    """A note states a bay only in a clause that names it with the time it
    applies from or until; a different bay in the version at that time is a
    conflict between two sources."""
    found = []
    for note in notes:
        cue = cues(fx, note.language)
        for sentence in sentences(note.text):
            for clause in re.split(r"[,;]", sentence.text):
                bay = cue.bay.search(clause)
                start = cue.starts.search(clause)
                end = cue.ends.search(clause)
                if not bay or not (start or end):
                    continue
                window = {
                    "start": start.group(1) if start else None,
                    "until": None if start or not end else end.group(1),
                }
                index, entry = _entry_for(version.replacement, **window)
                if entry is not None and entry.bay == bay.group(1):
                    continue
                stops = [e.stop for e in version.replacement]
                found.append(
                    NoteConflict(
                        note=note.id,
                        received_at=note.received_at,
                        passage=clause.strip(),
                        bay=bay.group(1),
                        **window,
                        conflicts_with=f"replacement[{index}]",
                        version=version.meta.version,
                        version_bay=entry.bay if entry else None,
                        version_until=entry.until if entry else None,
                        stop=entry.stop if entry else (stops or [""])[0],
                    )
                )
    return found


def _entry_at(entries: list[Replacement], at: str) -> tuple[int, Replacement | None]:
    for index, entry in enumerate(entries):
        if entry.start <= at < (entry.until or END_OF_DAY):
            return index, entry
    return len(entries), None


def _entry_for(
    entries: list[Replacement], start: str | None, until: str | None
) -> tuple[int, Replacement | None]:
    """The entry in force from `start`, or just before `until`."""
    if start is not None:
        return _entry_at(entries, start)
    for index, entry in enumerate(entries):
        if until is not None and entry.start < until <= (entry.until or END_OF_DAY):
            return index, entry
    return len(entries), None


def covers(entry: Replacement, conflict: NoteConflict) -> bool:
    _, found = _entry_for([entry], conflict.start, conflict.until)
    return found is not None


def check_decision(
    decision: PresetDecision,
    note: Note,
    accepted: dict[str, tuple[EventPackage, IngestResult]],
) -> DecisionReason | None:
    """A handover closes only on an accepted package that answers the note:
    approved after it arrived, changing `replacement`, and stating the decided
    bay at the note's time with the same interval. None means the decision
    holds; saving the version mapped from its package closes the note."""
    if decision.package is None:
        return "noPackage"
    if decision.package not in accepted:
        return "packageNotAccepted"
    package, result = accepted[decision.package]
    answered = datetime.strptime(
        package.approved_at, "%d.%m.%Y %H:%M"
    ) > datetime.strptime(note.received_at, "%d.%m.%Y %H:%M")
    if not answered or "replacement" not in result.changed_fields:
        return "packageUnrelated"
    _, entry = _entry_at(package.replacement, note.effective_from)
    if entry is None or entry.bay != decision.bay:
        return "valueNotInPackage"
    if entry.start != decision.start:
        return "intervalNotInPackage"
    return None


# Case timelines


@dataclass
class Timeline:
    """Packages, versions and notes after a case's steps, in order."""

    ingests: list[IngestResult] = field(default_factory=list)
    accepted: dict[str, tuple[EventPackage, IngestResult]] = field(default_factory=dict)
    versions: list[Version] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    last: EventPackage | None = None


def play(fx: Fixtures, steps: list[Step], timeline: Timeline | None = None) -> Timeline:
    """Apply scripted arrivals and saves; a save maps the last accepted package."""
    timeline = timeline or Timeline()
    for step in steps:
        if step.kind == "ingestPackage":
            package = fx.package(step.package or "")
            if package is None:
                raise ValueError("Unknown package.")
            result = ingest(package, timeline.last, fx.golden.package_approval)
            timeline.ingests.append(result)
            if result.accepted:
                timeline.accepted[package.package_id] = (package, result)
                timeline.last = package
        elif step.kind == "saveVersion":
            save = fx.situation.save(step.version or 0)
            if timeline.last is None or timeline.last.package_id != save.package:
                raise ValueError("A save maps the last accepted package.")
            previous = timeline.versions[-1] if timeline.versions else None
            timeline.versions.append(
                build_version(
                    fx.situation.situation_number, save, timeline.last, previous
                )
            )
        else:
            timeline.notes.append(next(n for n in fx.notes.notes if n.id == step.note))
    return timeline


def sources_for(
    fx: Fixtures, versions: list[Version], open_notes: list[Note]
) -> Sources:
    version = versions[-1]
    return Sources(
        version=version,
        earlier=versions[:-1],
        related=related_for(fx, version),
        conflicts=note_conflicts(fx, version, open_notes),
    )
