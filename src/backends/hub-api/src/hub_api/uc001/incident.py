"""The UC-001 incident reducer.

The browser sends the whole event log with every request, and this module
replays it in order: it rejects the first event that breaks a gate and
otherwise derives the incident. Nothing is stored on the server, and model
output changes nothing on its own: every state change needs a person's event.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from .checks import Result
from .crews import CrewList, Fallback, crew_list, fallback
from .events import (
    Envelope,
    Event,
    ExcludeDriver,
    ExcludePath,
    Mode,
    PlanReport,
    VisionReport,
)
from .fixtures import (
    BayAssignment,
    Beat,
    Case,
    Closure,
    FieldReport,
    Fixtures,
    Minute,
    RoleId,
)
from .packages import (
    BayEntry,
    BusFacts,
    Draft,
    EventPackage,
    PackageBook,
    assign_bay,
    bus_facts,
    facts,
)
from .planning import Card, Conflict, Note, PathOption, Plan, Planner

Code = Literal[
    "outOfOrder",
    "wrongMode",
    "unknownTarget",
    "wrongRole",
    "outdatedRevision",
    "alreadyDone",
    "visionLocked",
    "visionRequired",
    "closureRequired",
    "planLocked",
    "requestPending",
    "noPendingRequest",
    "invalidConstraint",
    "openDuty",
    "bundleNotAccepted",
    "planCheckFailed",
    "bundleNotSignedOff",
    "planNotRunnable",
    "finalPlanCheckFailed",
    "noReplacementBuses",
    "invalidBay",
]
CardStatus = Literal["proposed", "accepted", "rejected", "replaced", "withdrawn"]
BundleStatus = Literal["proposed", "accepted", "checked", "signedOff", "runnable"]
DISPATCHERS: tuple[RoleId, ...] = (
    "resourceDispatcher",
    "replacementBusDispatcher",
    "freightDispatcher",
)
CARD_ACTIONS = {
    "accept",
    "reject",
    "askAlternative",
    "signOff",
    "confirm",
    "approvePlan",
}


class Rejected(Exception):
    """The first event of the log that the gates don't allow."""

    def __init__(self, event: Event, code: Code) -> None:
        super().__init__(code)
        self.seq, self.kind, self.code = event.seq, event.kind, code


class CheckFailure(Result):
    code: Literal[
        "pathUsedTwice", "driverUsedTwice", "dutyCheckFailed", "openDuty", "tooLate"
    ]
    cards: list[str]
    value: str


class Reason(Result):
    preset: str | None
    note: str | None
    """Typed by the presenter; shown untranslated and never sent to a model."""


class CardView(Card):
    status: CardStatus
    reason: Reason | None = None


class BundleView(Result):
    id: str
    owner: RoleId
    cards: list[str]
    status: BundleStatus
    signed_off_at: Minute | None
    needs: list[str]
    plan_check: list[CheckFailure]


class PlanView(Result):
    status: Literal["open", "approved"]
    owners: list[RoleId]
    approvals: dict[RoleId, Minute]


class Pending(Result):
    seq: int
    kind: Literal["reject", "askAlternative"]
    target: str


class Comparison(Result):
    conflict: str
    solver_option: str | None
    agent_option: str | None
    solver_relief: str | None
    agent_relief: str | None
    differs: bool
    accepted: bool


class RuleOnly(Result):
    plan: Plan
    comparison: list[Comparison]
    reorders: int
    accepted: int


class Action(Result):
    kind: str
    role: RoleId | None
    target: str | None
    revision: int | None


class Packages(Result):
    approved: list[EventPackage]
    draft: Draft | None


class Bay(Result):
    id: str
    at: Minute
    station: str
    bay: str
    start: str
    until: str | None


class State(Result):
    case_id: str
    mode: Mode
    fixture_version: str
    beat: Beat
    clock: Minute | None
    revision: int
    vision: VisionReport | None
    fallback: Fallback | None
    crews: CrewList | None
    contacted: list[str]
    closure: Closure | None
    field_report: FieldReport | None
    conflicts: list[Conflict]
    options: list[PathOption]
    cards: list[CardView]
    bundles: list[BundleView]
    held_paths: list[str]
    confirmations: list[str]
    released_holds: list[str]
    plan: PlanView | None
    notes: list[Note]
    pending: Pending | None
    bays: list[Bay]
    packages: Packages
    rule_only: RuleOnly | None
    actions: list[Action]


def plan_check(
    cards: list[Card], accepted: Mapping[str, datetime]
) -> list[CheckFailure]:
    """Times, no path or driver used twice, and R1 to R7 for every duty.

    A card is too late when something it changes starts before the card was
    first accepted. Re-accepting an unchanged card after its bundle reopened
    keeps that first time, so a decision taken in time never turns late.
    """
    failures: list[CheckFailure] = []
    paths: dict[str, list[str]] = {}
    drivers: dict[str, list[str]] = {}
    for card in cards:
        if card.train and card.train.path:
            paths.setdefault(card.train.path, []).append(card.id)
        starts = []
        if card.train and card.train.departure:
            starts.append(card.train.departure.time)
        if card.train and card.train.extra_train:
            starts.append(card.train.extra_train.departure)
        if card.buses:
            starts += [r.trips[0].departure for r in card.buses.rotations if r.trips]
        duty = card.duty
        if duty:
            starts.append(duty.takeover)
            if duty.status == "openNoValidRelief":
                failures.append(
                    CheckFailure(code="openDuty", cards=[card.id], value=card.id)
                )
            elif duty.driver:
                drivers.setdefault(duty.driver, []).append(card.id)
                failed = [c for c, v in duty.checks.items() if v.result != "pass"]
                if failed:
                    failures.append(
                        CheckFailure(
                            code="dutyCheckFailed",
                            cards=[card.id],
                            value=",".join(failed),
                        )
                    )
        at = accepted.get(card.id)
        if at and any(start < at for start in starts):
            failures.append(
                CheckFailure(code="tooLate", cards=[card.id], value=card.id)
            )
    for code, used in (("pathUsedTwice", paths), ("driverUsedTwice", drivers)):
        for value, ids in used.items():
            if len(ids) > 1:
                failures.append(CheckFailure(code=code, cards=ids, value=value))
    return failures


@dataclass
class Incident:
    fx: Fixtures
    case: Case
    mode: Mode
    clock: datetime | None = None
    applied: int = 0
    revision: int = 0
    vision: VisionReport | None = None
    vision_locked: bool = False
    crews: CrewList | None = None
    backup: Fallback | None = None
    contacted: list[str] = field(default_factory=list)
    closure: Closure | None = None
    field_report: FieldReport | None = None
    planner: Planner | None = None
    conflicts: list[Conflict] = field(default_factory=list)
    options: list[PathOption] = field(default_factory=list)
    cards: dict[str, Card] = field(default_factory=dict)
    status: dict[str, CardStatus] = field(default_factory=dict)
    reasons: dict[str, Reason] = field(default_factory=dict)
    members: dict[str, list[str]] = field(default_factory=dict)
    owners: dict[str, RoleId] = field(default_factory=dict)
    signed: dict[str, datetime] = field(default_factory=dict)
    confirmed: list[str] = field(default_factory=list)
    released: list[str] = field(default_factory=list)
    approvals: dict[RoleId, datetime] = field(default_factory=dict)
    failures: dict[str, list[CheckFailure]] = field(default_factory=dict)
    accepted_at: dict[str, datetime] = field(default_factory=dict)
    excluded_drivers: dict[str, set[str]] = field(default_factory=dict)
    excluded_paths: dict[str, set[str]] = field(default_factory=dict)
    pending: Pending | None = None
    notes: list[Note] = field(default_factory=list)
    acted: bool = False
    bays: list[BayEntry] = field(default_factory=list)
    buses: BusFacts = field(default_factory=BusFacts)
    book: PackageBook | None = None
    rule_only: Plan | None = None
    picks: dict[str, str] = field(default_factory=dict)
    orders: dict[str, list[str]] = field(default_factory=dict)
    pick_reasons: dict[str, str] = field(default_factory=dict)

    # Derived views

    def current(self) -> list[Card]:
        return [self.cards[i] for ids in self.members.values() for i in ids]

    def bundle_of(self, card_id: str) -> str | None:
        return next((b for b, ids in self.members.items() if card_id in ids), None)

    def needs(self, bundle: str) -> list[str]:
        found = []
        for card_id in self.members[bundle]:
            train = self.cards[card_id].train
            if train and train.kind == "reroute" and train.path:
                found.append(train.path)
            if train and train.extra_train:
                found.append(train.extra_train.id)
        return found

    def bundle_status(self, bundle: str) -> BundleStatus:
        if any(self.status[i] != "accepted" for i in self.members[bundle]):
            return "proposed"
        if bundle in self.signed:
            confirmed = set(self.confirmed)
            return (
                "runnable"
                if all(n in confirmed for n in self.needs(bundle))
                else "signedOff"
            )
        return "accepted" if self.failures.get(bundle) else "checked"

    def plan_approved(self) -> bool:
        owners = set(self.owners.values())
        return bool(owners) and owners <= set(self.approvals)

    def held_paths(self) -> list[str]:
        held: list[str] = []
        for card in self.cards.values():
            train = card.train
            if not train or train.kind != "reroute" or not train.path:
                continue
            path = train.path
            if path in held or path in self.confirmed or path in self.released:
                continue
            held.append(path)
        return held

    def beat(self) -> Beat:
        if self.planner and self.plan_approved():
            return "after"
        if self.acted:
            return "approval"
        if self.planner:
            return "proposal"
        return "conflict" if self.vision else "normal"

    def unsolved(self) -> list[str]:
        """Conflicts without a runnable disposition."""
        found = []
        for conflict in self.conflicts:
            bundles = {
                self.bundle_of(c.id)
                for c in self.current()
                if c.conflict == conflict.train
            }
            if not bundles or any(
                b is None or self.bundle_status(b) != "runnable" for b in bundles
            ):
                found.append(conflict.train)
        return found

    # Replay

    def apply(self, event: Event, envelope_mode: Mode) -> None:
        code = self.gate(event, envelope_mode)
        if code:
            raise Rejected(event, code)
        self._do(event)
        self.applied += 1
        self.clock = event.at
        self._settle()

    def gate(self, event: Event, mode: Mode) -> Code | None:
        if event.seq != self.applied + 1 or (self.clock and event.at < self.clock):
            return "outOfOrder"
        if event.vision and event.vision.mode != mode:
            return "wrongMode"
        if event.plan and event.plan.mode != mode:
            return "wrongMode"
        match event.kind:
            case "visionResult":
                if event.target != self.case.alert.alert_id:
                    return "unknownTarget"
                return "visionLocked" if self.vision_locked else None
            case "markContacted":
                suggested = [
                    r.crew
                    for r in (self.crews.rows if self.crews else [])
                    if r.result == "suggested"
                ]
                if event.target not in suggested:
                    return "unknownTarget"
                if event.role != "onCallCoordinator":
                    return "wrongRole"
                return "alreadyDone" if event.target in self.contacted else None
            case "closeSegment":
                presets = self.case.presets
                if not presets or event.target != presets.closure.id:
                    return "unknownTarget"
                if event.role != presets.closure.decided_by:
                    return "wrongRole"
                return "alreadyDone" if self.closure else None
            case "enterFieldReport":
                presets = self.case.presets
                if not presets or event.target != presets.field_report.id:
                    return "unknownTarget"
                if event.role != "onCallCoordinator":
                    return "wrongRole"
                if self.field_report:
                    return "alreadyDone"
                ids = (
                    {o.id for o in self.vision.observations}
                    | {u.id for u in self.vision.cannot_see or []}
                    if self.vision
                    else set()
                )
                targets = {c.target for c in presets.field_report.confirmations}
                return None if targets <= ids else "visionRequired"
            case "planResult":
                return self._gate_plan(event, event.plan)
            case "accept" | "reject" | "askAlternative":
                return self._gate_card(event)
            case "signOff":
                return self._gate_sign_off(event)
            case "confirm":
                return self._gate_confirm(event)
            case "approvePlan":
                return self._gate_approve_plan(event)
            case "assignBay":
                return self._gate_bay(event)
            case "approvePackage":
                draft = self.book.draft if self.book else None
                if not draft or event.target != draft.package_id:
                    return "unknownTarget"
                if event.role not in draft.required:
                    return "wrongRole"
                if event.revision != draft.revision:
                    return "outdatedRevision"
                return "alreadyDone" if event.role in draft.approvals else None
        return "unknownTarget"

    def _gate_plan(self, event: Event, plan: PlanReport | None) -> Code | None:
        assert plan is not None
        if event.revision != self.revision:
            return "outdatedRevision"
        if plan.request == "initial":
            if not self.closure:
                return "closureRequired"
            return "planLocked" if self.acted else None
        if not self.pending or plan.answers != self.pending.seq:
            return "noPendingRequest"
        match plan.constraint:
            case ExcludeDriver(driver=driver):
                known = {d.id for d in self.fx.duties.drivers}
                return None if driver in known else "invalidConstraint"
            case ExcludePath(path=path):
                known = {p.id for p in self.fx.timetable.free_paths}
                return None if path in known else "invalidConstraint"
        return None

    def _gate_card(self, event: Event) -> Code | None:
        card_id = event.target or ""
        bundle = self.bundle_of(card_id)
        if bundle is None:
            return "unknownTarget"
        if event.role != self.owners[bundle]:
            return "wrongRole"
        if event.revision != self.revision:
            return "outdatedRevision"
        status = self.status[card_id]
        if status not in ("proposed", "accepted"):
            return "alreadyDone"
        if event.kind == "accept":
            if status == "accepted":
                return "alreadyDone"
            duty = self.cards[card_id].duty
            if duty and duty.status == "openNoValidRelief":
                return "openDuty"
            return None
        return "requestPending" if self.pending else None

    def _gate_sign_off(self, event: Event) -> Code | None:
        bundle = event.target or ""
        if bundle not in self.members:
            return "unknownTarget"
        if event.role != self.owners[bundle]:
            return "wrongRole"
        if event.revision != self.revision:
            return "outdatedRevision"
        status = self.bundle_status(bundle)
        if status in ("signedOff", "runnable"):
            return "alreadyDone"
        if status == "proposed":
            return "bundleNotAccepted"
        return "planCheckFailed" if status == "accepted" else None

    def _gate_confirm(self, event: Event) -> Code | None:
        bundle = next((b for b in self.members if event.target in self.needs(b)), None)
        if bundle is None:
            return "unknownTarget"
        if event.role != "trainController":
            return "wrongRole"
        if event.revision != self.revision:
            return "outdatedRevision"
        if event.target in self.confirmed:
            return "alreadyDone"
        return None if bundle in self.signed else "bundleNotSignedOff"

    def _gate_approve_plan(self, event: Event) -> Code | None:
        if not self.planner:
            return "unknownTarget"
        if event.role not in self.owners.values():
            return "wrongRole"
        if event.revision != self.revision:
            return "outdatedRevision"
        if event.role in self.approvals:
            return "alreadyDone"
        if self.unsolved() or any(
            self.bundle_status(b) != "runnable" for b in self.members
        ):
            return "planNotRunnable"
        failures = plan_check(self.current(), self.accepted_at)
        return "finalPlanCheckFailed" if failures else None

    def _gate_bay(self, event: Event) -> Code | None:
        if not any(c.buses for c in self.current()):
            return "noReplacementBuses"
        bay = self._bay(event)
        if bay is None:
            return "unknownTarget"
        if event.role != "replacementBusDispatcher":
            return "wrongRole"
        if any(b.id == bay.id for b in self.bays):
            return "alreadyDone"
        bays = {s.station: s.bays for s in self.fx.buses.stops}
        open_ = [b for b in self.bays if b.station == bay.station and b.until is None]
        if bay.bay not in bays.get(bay.station, []) or any(
            b.start >= bay.start for b in open_
        ):
            return "invalidBay"
        return None

    def _bay(self, event: Event) -> BayEntry | None:
        presets = self.case.presets
        preset: BayAssignment | None = (
            next((b for b in presets.bay_assignments if b.id == event.target), None)
            if presets
            else None
        )
        if preset:
            return BayEntry(
                preset.id,
                event.at,
                preset.station,
                preset.bay,
                preset.start,
                preset.until,
            )
        if event.bay and event.target:
            return BayEntry(
                event.target,
                event.at,
                event.bay.station,
                event.bay.bay,
                event.bay.start,
                event.bay.until,
            )
        return None

    # Effects

    def _do(self, event: Event) -> None:
        if event.kind in CARD_ACTIONS:
            self.acted = True
        target = event.target or ""
        match event.kind:
            case "visionResult":
                assert event.vision
                self.vision = event.vision
                self.crews = crew_list(self.fx, self.case, event.vision)
                self.backup = fallback(self.fx, self.case, event.vision)
            case "markContacted":
                self.contacted.append(target)
                self.vision_locked = True
            case "closeSegment":
                assert self.case.presets
                self.closure = self.case.presets.closure
                self.vision_locked = True
                self.book = PackageBook(self.fx, self.case.presets.package_prefix)
            case "enterFieldReport":
                assert self.case.presets
                self.field_report = self.case.presets.field_report
            case "planResult":
                assert event.plan
                if event.plan.request == "initial":
                    self._propose(event, event.plan)
                else:
                    self._alternative(event, event.plan)
            case "accept":
                self.status[target] = "accepted"
                self.accepted_at.setdefault(target, event.at)
                bundle = self.bundle_of(target)
                assert bundle
                if all(self.status[i] == "accepted" for i in self.members[bundle]):
                    self._check(bundle)
            case "reject":
                self.status[target] = "rejected"
                self.reasons[target] = self._reason(target, event.reason)
                self.pending = Pending(seq=event.seq, kind="reject", target=target)
                bundle = self.bundle_of(target)
                assert bundle
                self._reopen(bundle)
            case "askAlternative":
                self.pending = Pending(
                    seq=event.seq, kind="askAlternative", target=target
                )
            case "signOff":
                self.signed[target] = event.at
            case "confirm":
                self.confirmed.append(target)
            case "approvePlan":
                assert event.role
                self.approvals[event.role] = event.at
            case "assignBay":
                bay = self._bay(event)
                assert bay
                self.bays = assign_bay(self.bays, bay)
            case "approvePackage":
                assert self.book and event.role
                self.book.approve(event.role, event.at)

    def _reason(self, card_id: str, text: str | None) -> Reason:
        presets = self.case.presets.rejection_reasons if self.case.presets else []
        preset = next((r for r in presets if r.id == text), None)
        if preset:
            return Reason(preset=preset.id, note=None)
        return Reason(preset=None, note=text)

    def _propose(self, event: Event, report: PlanReport) -> None:
        assert self.closure and self.case.script
        self.planner = Planner(self.fx, self.closure, self.case.script.conflict_window)
        self.picks = {c.conflict: c.option for c in report.choices}
        self.orders = {c.conflict: list(c.relief_order) for c in report.choices}
        self.pick_reasons = {c.conflict: c.reason for c in report.choices if c.reason}
        plan = self.planner.plan(event.at, self.picks, self.orders)
        self.rule_only = self.planner.rule_only_plan(event.at)
        self.conflicts, self.options = plan.conflicts, plan.options
        self.cards = {c.id: c for c in plan.cards}
        self.status = dict.fromkeys(self.cards, "proposed")
        self.members = {b.id: list(b.cards) for b in plan.bundles}
        self.owners = {b.id: b.owner for b in plan.bundles}
        self.reasons, self.signed, self.failures = {}, {}, {}
        self.accepted_at, self.excluded_drivers, self.excluded_paths = {}, {}, {}
        self.confirmed, self.released, self.approvals = [], [], {}
        self.notes = list(plan.notes)
        self.revision += 1

    def _alternative(self, event: Event, report: PlanReport) -> None:
        assert self.planner and self.pending
        target = self.pending.target
        conflict = self.cards[target].conflict or ""
        # Constraints and rejected drivers stay excluded for the whole conflict.
        drivers = self.excluded_drivers.setdefault(conflict, set())
        paths = self.excluded_paths.setdefault(conflict, set())
        match report.constraint:
            case ExcludeDriver(driver=driver):
                drivers.add(driver)
            case ExcludePath(path=path):
                paths.add(path)
        drivers |= {
            c.duty.driver
            for c in self.cards.values()
            if c.conflict == conflict
            and self.status[c.id] == "rejected"
            and c.duty
            and c.duty.driver
        }
        current = self.current()
        alternative = self.planner.alternative(
            current,
            target,
            event.at,
            frozenset(drivers),
            frozenset(paths),
            issued=list(self.cards),
        )
        self.pending = None
        if not alternative.cards:
            self.notes.append(
                Note(conflict=conflict, code="noFurtherAlternative", value=target)
            )
            return
        bundle = self.bundle_of(target)
        assert bundle
        for card in alternative.cards:
            self.cards[card.id] = card
            self.status[card.id] = "proposed"
            ids = self.members[card.bundle]
            if card.replaces and card.replaces in ids:
                ids[ids.index(card.replaces)] = card.id
                if self.status[card.replaces] != "rejected":
                    self.status[card.replaces] = "replaced"
            else:
                ids.append(card.id)
            if card.train and card.train.path in self.released:
                self.released.remove(card.train.path)
        for card_id in alternative.withdrawn:
            self.status[card_id] = "withdrawn"
            self.members[bundle].remove(card_id)
        self._reopen(bundle)
        self.revision += 1

    def _reopen(self, bundle: str) -> None:
        """Rejecting or replacing a card withdraws its bundle's approvals."""
        for card_id in self.members[bundle]:
            if self.status[card_id] == "accepted":
                self.status[card_id] = "proposed"
        self._withdraw(bundle)
        self._refresh_failures()

    def _withdraw(self, bundle: str) -> None:
        self.signed.pop(bundle, None)
        needs = set(self.needs(bundle))
        self.confirmed = [c for c in self.confirmed if c not in needs]
        self.approvals = {}

    def _refresh_failures(self) -> None:
        """Plan-check every bundle whose cards are all accepted, together.

        Failures follow from the current bundles, so one that a reopened
        bundle caused disappears with it and the other bundle can sign off
        again.
        """
        scope = [
            b
            for b, ids in self.members.items()
            if all(self.status[i] == "accepted" for i in ids)
        ]
        cards = [self.cards[i] for b in scope for i in self.members[b]]
        self.failures = {b: [] for b in scope}
        for failure in plan_check(cards, self.accepted_at):
            for b in dict.fromkeys(self.bundle_of(i) for i in failure.cards):
                if b is not None and failure not in self.failures[b]:
                    self.failures[b].append(failure)

    def _check(self, bundle: str) -> None:
        """A bundle's last accept checks it against every accepted bundle.

        A failure withdraws the sign-offs of the other bundles it affects.
        """
        self._refresh_failures()
        for b, failures in self.failures.items():
            if b != bundle and failures and b in self.signed:
                self._withdraw(b)

    def _settle(self) -> None:
        """Release replaced holds of runnable bundles; rebuild package drafts."""
        for bundle, ids in self.members.items():
            if self.bundle_status(bundle) != "runnable":
                continue
            conflicts = {self.cards[i].conflict for i in ids}
            current_paths = {_path(self.cards[i]) for i in ids}
            for card_id, card in self.cards.items():
                path = _path(card)
                if (
                    path
                    and card.conflict in conflicts
                    and card_id not in ids
                    and path not in current_paths
                    and path not in self.released
                    and path not in self.confirmed
                ):
                    self.released.append(path)
        if self.planner and self.plan_approved():
            bus = next((b for b in self.members if b.endswith("BUS")), None)
            self.buses = bus_facts(self.fx, self.bays, bus) if bus else BusFacts()
        if self.book and self.closure:
            self.book.update(
                facts(
                    self.fx,
                    self.case,
                    self.closure,
                    self.vision,
                    self.field_report,
                    self.buses,
                )
            )

    # Output

    def actions(self) -> list[Action]:
        """Every person's action the gates allow next, for the frontend."""
        candidates: list[tuple[str, RoleId | None, str | None, int | None]] = []
        presets = self.case.presets
        for row in self.crews.rows if self.crews else []:
            candidates.append(("markContacted", "onCallCoordinator", row.crew, None))
        if presets:
            candidates.append(
                ("closeSegment", presets.closure.decided_by, presets.closure.id, None)
            )
            candidates.append(
                ("enterFieldReport", "onCallCoordinator", presets.field_report.id, None)
            )
            candidates += [
                ("assignBay", "replacementBusDispatcher", b.id, None)
                for b in presets.bay_assignments
            ]
        for bundle, ids in self.members.items():
            owner = self.owners[bundle]
            for card_id in ids:
                for kind in ("accept", "reject", "askAlternative"):
                    candidates.append((kind, owner, card_id, self.revision))
            candidates.append(("signOff", owner, bundle, self.revision))
            for need in self.needs(bundle):
                candidates.append(("confirm", "trainController", need, self.revision))
        for role in dict.fromkeys(self.owners.values()):
            candidates.append(("approvePlan", role, None, self.revision))
        draft = self.book.draft if self.book else None
        if draft:
            for role in draft.required:
                candidates.append(
                    ("approvePackage", role, draft.package_id, draft.revision)
                )
        allowed = []
        for kind, role, target, revision in candidates:
            event = Event.model_validate(
                {
                    "seq": self.applied + 1,
                    "kind": kind,
                    "at": self.clock or datetime(2000, 1, 1),
                    "role": role,
                    "target": target,
                    "revision": revision,
                }
            )
            if self.gate(event, self.mode) is None:
                allowed.append(
                    Action(kind=kind, role=role, target=target, revision=revision)
                )
        return allowed

    def comparison(self) -> RuleOnly | None:
        if not self.rule_only:
            return None
        rows = []
        for conflict in self.conflicts:
            solver = _pick(self.rule_only.cards, conflict.train)
            agent = _pick(list(self.cards.values()), conflict.train)
            differs = solver != agent
            cards = [
                c
                for c in self.cards.values()
                if c.conflict == conflict.train and c.replaces is None
            ]
            accepted = bool(cards) and all(
                self.status[c.id] == "accepted" for c in cards
            )
            rows.append(
                Comparison(
                    conflict=conflict.train,
                    solver_option=solver[0],
                    agent_option=agent[0],
                    solver_relief=solver[1],
                    agent_relief=agent[1],
                    differs=differs,
                    accepted=accepted,
                )
            )
        return RuleOnly(
            plan=self.rule_only,
            comparison=rows,
            reorders=sum(r.differs for r in rows),
            accepted=sum(r.differs and r.accepted for r in rows),
        )

    def state(self, version: str) -> State:
        book = self.book
        return State(
            case_id=self.case.id,
            mode=self.mode,
            fixture_version=version,
            beat=self.beat(),
            clock=self.clock,
            revision=self.revision,
            vision=self.vision,
            fallback=self.backup,
            crews=self.crews,
            contacted=self.contacted,
            closure=self.closure,
            field_report=self.field_report,
            conflicts=self.conflicts,
            options=self.options,
            cards=[
                CardView(
                    **card.model_dump(),
                    status=self.status[card.id],
                    reason=self.reasons.get(card.id),
                )
                for card in self.cards.values()
            ],
            bundles=[
                BundleView(
                    id=bundle,
                    owner=self.owners[bundle],
                    cards=ids,
                    status=self.bundle_status(bundle),
                    signed_off_at=self.signed.get(bundle),
                    needs=self.needs(bundle),
                    plan_check=self.failures.get(bundle, []),
                )
                for bundle, ids in self.members.items()
            ],
            held_paths=self.held_paths(),
            confirmations=self.confirmed,
            released_holds=self.released,
            plan=PlanView(
                status="approved" if self.plan_approved() else "open",
                owners=list(dict.fromkeys(self.owners.values())),
                approvals=self.approvals,
            )
            if self.planner
            else None,
            notes=self.notes,
            pending=self.pending,
            bays=[
                Bay(
                    id=b.id,
                    at=b.at,
                    station=b.station,
                    bay=b.bay,
                    start=b.start,
                    until=b.until,
                )
                for b in self.bays
            ],
            packages=Packages(
                approved=book.approved if book else [],
                draft=book.draft if book else None,
            ),
            rule_only=self.comparison(),
            actions=self.actions(),
        )


def _path(card: Card) -> str | None:
    return card.train.path if card.train else None


def _pick(cards: list[Card], conflict: str) -> tuple[str | None, str | None]:
    """The path and relief options first proposed for a conflict."""
    mine = [c for c in cards if c.conflict == conflict and c.replaces is None]
    path = next((c.option for c in mine if c.train), None)
    relief = next((c.duty.option for c in mine if c.duty and c.duty.option), None)
    return path, relief


def replay(fx: Fixtures, envelope: Envelope) -> Incident:
    """Replay the log, or raise `Rejected` for the first disallowed event."""
    incident = Incident(fx, fx.cases[envelope.case_id], envelope.mode)
    for event in envelope.events:
        incident.apply(event, envelope.mode)
    return incident
