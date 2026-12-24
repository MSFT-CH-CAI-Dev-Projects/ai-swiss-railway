"""Step 10: the publish gate, and the gate tests G1 to G3.

The gate runs step 4 on the exact final text of a draft, whatever its origin,
against the sources current at publish time. A draft is also blocked in
«handover» or «cannot verify», and without a current approval.
"""

from typing import Literal

from ..shared import Contract
from .fixtures import Fixtures
from .rules import Sources, check_draft

Origin = Literal["unchanged", "proposal", "edit", "template"]
StateBlock = Literal["handover", "cannotVerify"]


class GateResult(Contract):
    draft_id: str
    origin: Origin
    blocked: bool
    codes: list[str]


def gate(
    fx: Fixtures,
    sources: Sources,
    draft_id: str,
    text: str,
    origin: Origin,
    *,
    state: StateBlock | None = None,
    approved: bool = True,
) -> GateResult:
    channel_id, language = draft_id.split("-")
    channel = next(c for c in fx.channels.channels if c.id == channel_id)
    codes = check_draft(fx, sources, channel, language, text).codes  # type: ignore[arg-type]
    if state is not None and state not in codes:
        codes.append(state)
    if not approved:
        codes.append("notApproved")
    return GateResult(
        draft_id=draft_id, origin=origin, blocked=bool(codes), codes=codes
    )


class GateTestResult(Contract):
    id: str
    origins: list[Origin]
    blocked: bool
    codes: list[str]


def gate_tests(fx: Fixtures, sources: Sources) -> list[GateTestResult]:
    """Each test text through the gate as approved, with its origin and the
    other one, so it fails for its rule reasons alone and whatever its origin."""
    results = []
    for test in fx.cases.gate_tests:
        other: Origin = "proposal" if test.origin == "edit" else "edit"
        runs = [
            gate(fx, sources, test.draft_id, test.text, origin)
            for origin in (test.origin, other)
        ]
        if runs[0].codes != runs[1].codes:
            raise AssertionError("The gate must not depend on the origin.")
        results.append(
            GateTestResult(
                id=test.id,
                origins=[r.origin for r in runs],
                blocked=runs[0].blocked,
                codes=runs[0].codes,
            )
        )
    return results
