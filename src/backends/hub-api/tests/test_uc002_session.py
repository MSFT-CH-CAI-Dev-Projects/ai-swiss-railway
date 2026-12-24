"""The UC-002 session reducer against the oracle in evaluation/expected.

The hand-authored model responses stand in for the claim check and the
proposals, so every rule, approval and gate row runs without a model.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from hub_api.uc002.events import Envelope
from hub_api.uc002.fixtures import Fixtures, load_fixtures
from hub_api.uc002.session import Rejected, Session, group, replay

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data" / "synthetic"
RUNTIME = DATA / "uc-002" / "runtime"
SHARED = DATA / "shared"
EVALUATION = DATA / "uc-002" / "evaluation"
LANGUAGES = ("de", "fr", "it", "en")


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


CHECKS = {
    s["id"]: s for s in _read(EVALUATION / "responses" / "checks.json")["scenarios"]
}
PROPOSALS = {
    s["id"]: s for s in _read(EVALUATION / "responses" / "proposals.json")["scenarios"]
}


def expected(name: str) -> Any:
    return _read(EVALUATION / "expected" / f"{name}.json")


@pytest.fixture(scope="module")
def fx() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED)


class Harness:
    """Builds a case's event log the way the frontend would."""

    def __init__(
        self, fx: Fixtures, case: str, mode: str = "replay", epoch: str = "tab-1"
    ) -> None:
        self.fx, self.case, self.mode, self.epoch = fx, case, mode, epoch
        self.events: list[dict] = []
        self.clock = fx.cases.case(case).opens_at

    def envelope(self) -> dict:
        return {
            "caseId": self.case,
            "mode": self.mode,
            "fixtureVersion": self.fx.cases.fixture_version,
            "epoch": self.epoch,
            "events": self.events,
        }

    def session(self) -> Session:
        return replay(self.fx, Envelope.model_validate(self.envelope()))

    def add(self, kind: str, at: str | None = None, **payload: object) -> Session:
        self.clock = at or self.clock
        self.events.append(
            {"seq": len(self.events) + 1, "kind": kind, "at": self.clock, **payload}
        )
        return self.session()

    def rejected(self, kind: str, at: str | None = None, **payload: object) -> str:
        with pytest.raises(Rejected) as raised:
            self.add(kind, at, **payload)
        self.events.pop()
        return raised.value.code

    def report(self, target: str, language: str, answer: object, **extra: Any) -> dict:
        session = self.session()
        revisions = (
            {}
            if target == "template"
            else {d: session.current(d).number for d in group(language)}
        )
        return {
            "target": target,
            "language": language,
            "snapshot": {
                "version": session.key[0],
                "openNotes": list(session.key[1]),
                "revisions": revisions,
            },
            "mode": self.mode,
            "run": "recorded-1",
            "epoch": self.epoch,
            "answer": answer,
        } | extra

    def check(self, target: str, scenario: str, at: str | None = None) -> Session:
        session = self.session()
        for language in LANGUAGES:
            answer: object = CHECKS[scenario]["answers"][language]
            extra = {}
            fixed = f"{self.case}-{language}"
            if target == "drafts" and fixed in self.fx.fixed:
                answer = self.fx.fixed[fixed].model_dump(mode="json", by_alias=True)
                extra = {"run": "testFixture"}
            report = self.report(target, language, answer, **extra)
            session = self.add("checkResult", at, check=report)
        return session

    def propose(self, scenario: str) -> Session:
        session = self.session()
        for language, answer in PROPOSALS[scenario]["answers"].items():
            report = self.report("drafts", language, answer)
            session = self.add("proposalResult", proposal=report)
        return session

    def approve(self, session: Session, *draft_ids: str) -> Session:
        drafts = [
            {"draftId": d, "revision": session.current(d).number} for d in draft_ids
        ]
        return self.add("approveDrafts", drafts=drafts)


def _rule_findings(session: Session) -> list[dict]:
    found = []
    for draft in session.state().drafts:
        for claim in draft.rules.findings:
            found.append({"draftId": draft.id, **claim.summary()})
    return sorted(found, key=lambda f: (f["draftId"], f["span"]))


def _sorted(findings: list[dict]) -> list[dict]:
    return sorted(findings, key=lambda f: (f["draftId"], f["span"]))


def _states(session: Session) -> dict[str, str]:
    return {d.id: d.review.state for d in session.state().drafts}


def _citations(finding: Any) -> list[dict]:
    """A finding's citations, reduced to the keys the oracle states."""
    out = []
    for cite in finding.citations:
        data = cite.model_dump(by_alias=True)
        keep = {"kind", "path", "version", "situation", "note", "passage"}
        out.append({k: v for k, v in data.items() if k in keep})
    return out


def _draft(session: Session, draft_id: str) -> Any:
    return next(d for d in session.state().drafts if d.id == draft_id)


def _proposals_match(session: Session, wanted: dict) -> None:
    for draft_id, want in wanted.items():
        view = _draft(session, draft_id).proposal
        assert view is not None and view.status == "pending", draft_id
        proposal = view.proposal
        assert [c.kind for c in proposal.changes] == want["changeKinds"]
        assert proposal.text is not None and proposal.recheck is not None
        assert all(s in proposal.text for s in want.get("contains", []))
        assert not any(s in proposal.text for s in want.get("excludes", []))
        assert proposal.recheck.passed is (want["recheck"] == "pass")


def _comparison(session: Session) -> dict:
    data = session.state().comparison.model_dump(mode="json", by_alias=True)
    data["templateEnough"] = data.pop("templateEnough")
    return data


# Ingest


def test_ingest_maps_the_golden_packages_and_rejects_the_test_package(
    fx: Fixtures,
) -> None:
    oracle = expected("ingest")
    harness = Harness(fx, "A")
    accepted = [i.result for i in harness.session().state().ingests]
    assert [r.package for r in accepted] == [
        p["package"] for p in oracle["accepted"][:3]
    ]
    for result, want in zip(accepted, oracle["accepted"], strict=False):
        assert result.accepted and result.changed_fields == want["changedFields"]
        assert result.required_approvers == want["requiredApprovers"]

    session = harness.add("ingestPackage", at="16:45", package="PKG-0117-T1")
    state = session.state()
    rejected = oracle["rejected"][0]
    result = state.ingests[-1].result
    assert (result.package, result.accepted) == (rejected["package"], False)
    assert result.missing_approvers == rejected["missingApprovers"]
    assert result.missing_labels == rejected["missingLabels"]
    assert state.current == expected("case-a")["testPackage"]["current"]
    assert [v.meta.version for v in state.versions] == [1, 2, 3, 4]


# Case A


def test_case_a_shows_exactly_the_three_findings_raised_by_rules_and_ai(
    fx: Fixtures,
) -> None:
    oracle = expected("case-a")["atOpen"]
    harness = Harness(fx, "A")
    session = harness.session()
    assert set(_states(session).values()) == {"unchecked"}
    assert _rule_findings(session) == _sorted(oracle["ruleFindings"])

    session = harness.check("drafts", "A-drafts")
    state = session.state()
    assert state.current == oracle["current"]
    assert state.diff is not None and state.diff.start == oracle["diffFrom"]
    assert state.related == oracle["relatedSituations"]
    assert _states(session) == oracle["states"]
    for want in oracle["aiFindings"]:
        draft = _draft(session, want["draftId"])
        [finding] = draft.review.findings
        assert finding.origin == oracle["origins"][draft.id] == "both"
        assert want["spanContains"] in draft.text[finding.start :]
        assert finding.status == want["status"]
        assert all(c in _citations(finding) for c in want["citations"])
        missing = finding.missing_fact
        assert (missing.path if missing else None) == want["missingFact"]
    paraphrase = _draft(session, oracle["unflaggedParaphrase"])
    assert paraphrase.review.state == "noContradictions"
    assert paraphrase.review.fields_checked


def test_case_a_publishes_all_12_approved_final_texts(fx: Fixtures) -> None:
    oracle = expected("case-a")
    harness = Harness(fx, "A")
    harness.check("drafts", "A-drafts")
    session = harness.propose("A")
    _proposals_match(session, oracle["proposals"])

    harness.add("ingestPackage", at="16:45", package="PKG-0117-T1")
    harness.add("acceptProposal", at="16:50", draftId="announcement-it", revision=1)
    harness.add("acceptProposal", draftId="app-en", revision=1)
    edit = fx.cases.case("A").preset_edits[0]
    session = harness.add(
        "editDraft", at="16:52", draftId=edit.draft_id, revision=1, text=edit.text
    )
    changed = ["announcement-it", "app-en", "app-de"]
    for draft_id in changed:
        draft = _draft(session, draft_id)
        assert (draft.revision, draft.review.state) == (2, "rechecked")
    assert _draft(session, "app-de").origin == "edit"

    unchanged = [d.id for d in session.state().drafts if d.id not in changed]
    assert len(unchanged) == oracle["scriptedPath"][3]["count"]
    session = harness.approve(session, *unchanged)
    session = harness.approve(session, *changed)
    session = harness.add("publish", at="16:55")

    log = session.state().publications
    publication = oracle["publication"]
    assert len(log) == publication["published"] and all(p.published for p in log)
    by_origin = {o: sum(p.origin == o for p in log) for o in publication["byOrigin"]}
    assert by_origin == publication["byOrigin"]
    for text in publication["neverPublished"]:
        assert not any(text in p.text for p in log)
    assert harness.rejected("publish") == "nothingToPublish"


def test_template_comparison_counts_match_the_oracle(fx: Fixtures) -> None:
    for case, oracle in (
        ("A", expected("case-a")["comparison"]),
        ("B", expected("case-b")["comparison"]),
    ):
        harness = Harness(fx, case)
        session = harness.session()
        assert session.state().comparison.after_ai_review is None
        drafts = "A-drafts" if case == "A" else "B-drafts"
        harness.check("drafts", drafts)
        session = harness.check("template", f"{case}-template")
        if case == "A":
            edit = fx.cases.case("A").preset_edits[0]
            for text in (edit.text, edit.text + " Danke."):
                session = harness.add(
                    "editDraft",
                    draftId=edit.draft_id,
                    revision=session.current(edit.draft_id).number,
                    text=text,
                )
        assert _comparison(session) == oracle


# Case B and B′


def test_case_b_finds_nothing_and_publishes_all_12(fx: Fixtures) -> None:
    oracle = expected("case-b")
    harness = Harness(fx, "B")
    session = harness.check("drafts", "B-drafts")
    assert _states(session) == oracle["atOpen"]["states"]
    assert all(d.proposal is None for d in session.state().drafts)
    assert all(d.bulk_approvable for d in session.state().drafts)
    session = harness.approve(session, *session.revisions)
    session = harness.add("publish")
    log = session.state().publications
    assert len(log) == oracle["publication"]["published"]
    assert all(p.published and p.origin == "unchanged" for p in log)


def test_case_b_prime_cannot_verify_the_broken_citation(fx: Fixtures) -> None:
    oracle = expected("case-b-prime")
    harness = Harness(fx, "B-prime")
    session = harness.check("drafts", "B-drafts")
    assert _states(session) == oracle["atOpen"]["states"]
    want = oracle["atOpen"]["rejectedOutput"]
    draft = _draft(session, want["draftId"])
    assert draft.review.label == want["label"]
    [rejected] = draft.review.rejected
    assert rejected.reason == want["reason"]
    assert rejected.citation is not None
    assert rejected.citation.model_dump(by_alias=True) == want["citation"]
    assert rejected.actual_value == want["actualValue"]
    assert not draft.approvable and draft.proposal is None
    assert (
        harness.rejected("approveDrafts", drafts=[{"draftId": draft.id, "revision": 1}])
        == "draftBlocked"
    )
    others = [d for d in session.revisions if d != draft.id]
    session = harness.approve(session, *others)
    session = harness.add("publish")
    assert draft.id not in {p.draft_id for p in session.state().publications}

    text = session.current(draft.id).text + " "
    session = harness.add("editDraft", draftId=draft.id, revision=1, text=text)
    edited = _draft(session, draft.id)
    assert edited.review.state == "cannotVerify"
    assert edited.review.held is not None and edited.review.label == want["label"]
    assert [r.reason for r in edited.review.rejected] == [want["reason"]]
    assert not edited.approvable
    blocked = [{"draftId": draft.id, "revision": 2}]
    assert harness.rejected("approveDrafts", drafts=blocked) == "draftBlocked"


# Case C


def _case_c_after_note(fx: Fixtures) -> Harness:
    harness = Harness(fx, "C")
    harness.check("drafts", "C-v6-drafts")
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    harness.check("drafts", "C-note-drafts")
    harness.check("template", "C-note-template")
    return harness


def test_case_c_hands_over_with_both_sources(fx: Fixtures) -> None:
    oracle = expected("case-c")
    harness = Harness(fx, "C")
    session = harness.check("drafts", "C-v6-drafts")
    assert _states(session) == oracle["atOpen"]["states"]
    session = harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    assert set(_states(session).values()) == {"unchecked"}

    session = _case_c_after_note(fx).session()
    note = oracle["afterNote"]
    state = session.state()
    assert state.snapshot.open_notes == note["openNotes"]
    assert _rule_findings(session) == _sorted(note["ruleFindings"])
    assert _states(session) == note["states"]
    assert {t.review.state for t in state.template} == {"handover"}
    [conflict] = state.notes[0].conflicts
    claim = conflict.model_dump(by_alias=True)
    assert {k: claim[k] for k in note["noteClaim"]} == note["noteClaim"]
    for draft in state.drafts:
        [finding] = draft.review.findings
        assert finding.origin == "both" and finding.status == "sourceConflict"
        assert _citations(finding) == note["aiFindingCitations"]
        [_, cited_note] = finding.citations
        assert (
            cited_note.model_dump(by_alias=True)["receivedAt"]
            == note["noteClaim"]["receivedAt"]
        )
        missing = finding.missing_fact
        assert missing is not None
        assert (
            missing.model_dump(by_alias=True, exclude_none=True) == note["missingFact"]
        )
        assert not draft.approvable
    assert _comparison(session) == oracle["comparison"]["version6WithNote"]


@pytest.mark.parametrize(
    ("bay", "start", "package", "reason"),
    [
        ("C", "18:15", None, "noPackage"),
        ("C", "18:15", "PKG-0117-3", "packageUnrelated"),
        ("D", "18:15", "PKG-0117-4", "valueNotInPackage"),
        ("C", "18:00", "PKG-0117-4", "intervalNotInPackage"),
    ],
)
def test_a_decision_without_the_answering_package_leaves_the_drafts_blocked(
    fx: Fixtures, bay: str, start: str, package: str | None, reason: str
) -> None:
    harness = _case_c_after_note(fx)
    harness.add("ingestPackage", at="18:11", package="PKG-0117-4")
    decision = {"note": "NOTE-0117-04", "bay": bay, "from": start, "package": package}
    session = harness.add("recordDecision", decision=decision)
    state = session.state()
    assert [(d.reason, d.holds) for d in state.decisions] == [(reason, False)]
    assert set(_states(session).values()) == {"handover"}
    session = harness.add("saveVersion", at="18:12", package="PKG-0117-4", base=6)
    assert session.state().notes[0].open


def test_case_c_closes_the_note_with_the_package_and_publishes_version_7(
    fx: Fixtures,
) -> None:
    oracle = expected("case-c")
    harness = _case_c_after_note(fx)
    preset = {d.id: d for d in fx.cases.case("C").preset_decisions}
    for decision in oracle["decisions"][:2]:
        chosen = preset[decision["preset"]]
        session = harness.add(
            "recordDecision",
            at="18:09",
            decision={
                "note": chosen.note,
                "bay": chosen.bay,
                "from": chosen.start,
                "package": chosen.package,
            },
        )
        assert session.state().decisions[-1].reason == decision.get(
            "reason", "noPackage"
        )
        assert set(_states(session).values()) == {"handover"}

    harness.add("ingestPackage", at="18:11", package="PKG-0117-4")
    chosen = preset["approvedPackage"]
    session = harness.add(
        "recordDecision",
        decision={
            "note": chosen.note,
            "bay": chosen.bay,
            "from": chosen.start,
            "package": chosen.package,
        },
    )
    assert session.state().decisions[-1].holds
    assert session.state().notes[0].open
    session = harness.add("saveVersion", at="18:12", package="PKG-0117-4", base=6)
    state = session.state()
    after = oracle["afterVersion7"]
    assert (state.current, state.diff.start if state.diff else None) == (
        after["current"],
        after["diffFrom"],
    )
    assert state.snapshot.open_notes == after["openNotes"]
    assert state.notes[0].closed_by == 7
    assert _rule_findings(session) == _sorted(after["ruleFindings"])

    harness.check("drafts", "C-v7-drafts")
    session = harness.check("template", "C-v7-template")
    assert _states(session) == after["states"]
    assert _comparison(session) == oracle["comparison"]["version7"]
    session = harness.propose("C-v7")
    _proposals_match(session, after["proposals"])
    for draft_id in session.revisions:
        session = harness.add(
            "acceptProposal", at="18:14", draftId=draft_id, revision=1
        )
    session = harness.approve(session, *session.revisions)
    session = harness.add("publish")
    log = session.state().publications
    assert len(log) == after["publication"]["published"]
    assert all(p.published and p.origin == "proposal" for p in log)


def test_the_gate_blocks_an_edit_that_still_gives_bay_d_without_its_end(
    fx: Fixtures,
) -> None:
    want = expected("case-c")["afterVersion7"]["presetEdit"]
    harness = Harness(fx, "C")
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    harness.add("ingestPackage", at="18:11", package="PKG-0117-4")
    decision = {
        "note": "NOTE-0117-04",
        "bay": "C",
        "from": "18:15",
        "package": "PKG-0117-4",
    }
    harness.add("recordDecision", decision=decision)
    harness.add("saveVersion", at="18:12", package="PKG-0117-4", base=6)
    edit = fx.cases.case("C").preset_edits[0]
    session = harness.add(
        "editDraft", at="18:13", draftId=edit.draft_id, revision=1, text=edit.text
    )
    draft = _draft(session, want["draftId"])
    assert draft.review.state == "findings"
    assert draft.approvable and not draft.bulk_approvable
    session = harness.approve(session, draft.id)
    session = harness.add("publish")
    [entry] = session.state().publications
    assert (entry.published, entry.codes) == (False, want["codes"])


# Gate tests


def test_gate_tests_block_for_their_reasons_whatever_the_origin(fx: Fixtures) -> None:
    oracle = expected("gate-tests")
    harness = Harness(fx, "A")
    session = harness.add("runGateTests")
    results = [r.model_dump(by_alias=True) for r in session.state().gate_tests or []]
    assert results == [
        {k: v for k, v in t.items() if k != "reason"} for t in oracle["tests"]
    ]
    assert Harness(fx, "B").rejected("runGateTests") == "noGateTests"


# Approvals


def test_approvals_bind_to_the_revision_and_the_source_snapshot(fx: Fixtures) -> None:
    harness = Harness(fx, "C")
    session = harness.check("drafts", "C-v6-drafts")
    session = harness.approve(session, "display-de", "app-fr")
    assert (
        harness.rejected(
            "approveDrafts", drafts=[{"draftId": "display-de", "revision": 1}]
        )
        == "alreadyApproved"
    )
    session = harness.add(
        "editDraft",
        draftId="app-fr",
        revision=1,
        text=session.current("app-fr").text + " Merci.",
    )
    approval = _draft(session, "app-fr").approval
    assert approval is not None and not approval.current
    assert (
        harness.rejected("approveDrafts", drafts=[{"draftId": "app-fr", "revision": 1}])
        == "outdatedRevision"
    )

    session = harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    approval = _draft(session, "display-de").approval
    assert approval is not None and not approval.current
    assert harness.rejected("publish") == "nothingToPublish"
    assert (
        harness.rejected(
            "approveDrafts", drafts=[{"draftId": "display-en", "revision": 1}]
        )
        == "draftBlocked"
    )


def test_bulk_approval_lists_only_drafts_without_findings(fx: Fixtures) -> None:
    harness = Harness(fx, "A")
    session = harness.check("drafts", "A-drafts")
    assert (
        harness.rejected(
            "approveDrafts",
            drafts=[
                {"draftId": "display-de", "revision": 1},
                {"draftId": "app-en", "revision": 1},
            ],
        )
        == "bulkWithFindings"
    )
    assert (
        harness.rejected(
            "approveDrafts",
            drafts=[
                {"draftId": "display-de", "revision": 1},
                {"draftId": "display-de", "revision": 1},
            ],
        )
        == "duplicateDraft"
    )
    session = harness.approve(session, "display-de", "display-fr")
    session = harness.add("publish")
    assert [p.draft_id for p in session.state().publications] == [
        "display-de",
        "display-fr",
    ]


# Results and the session


def test_results_must_belong_to_this_session_and_snapshot(fx: Fixtures) -> None:
    harness = Harness(fx, "C", epoch="tab-2")
    late = harness.report("drafts", "de", CHECKS["C-v6-drafts"]["answers"]["de"])
    assert harness.rejected("checkResult", check=late | {"epoch": "tab-1"}) == (
        "otherSession"
    )
    assert harness.rejected("checkResult", check=late | {"mode": "live"}) == "wrongMode"
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    assert harness.rejected("checkResult", check=late) == "outdatedResult"

    prime = Harness(fx, "B-prime")
    report = prime.report("drafts", "fr", CHECKS["B-drafts"]["answers"]["fr"])
    assert prime.rejected("checkResult", check=report) == "notTestFixture"


def test_a_failed_group_call_leaves_its_drafts_unverified(fx: Fixtures) -> None:
    harness = Harness(fx, "B")
    report = harness.report("drafts", "it", None, failure="timeout")
    session = harness.add("checkResult", check=report)
    for draft_id in group("it"):
        review = _draft(session, draft_id).review
        assert review.state == "cannotVerify"
        assert [r.reason for r in review.rejected] == ["callFailed"]

    text = session.current("app-it").text + " "
    session = harness.add("editDraft", draftId="app-it", revision=1, text=text)
    assert _draft(session, "app-it").review.state == "cannotVerify"
    answer = CHECKS["B-drafts"]["answers"]["it"]
    session = harness.add("checkResult", check=harness.report("drafts", "it", answer))
    review = _draft(session, "app-it").review
    assert review.state == "noContradictions" and review.held is None


def _mutated(scenario: str, language: str, change: Any) -> dict:
    answer = json.loads(json.dumps(CHECKS[scenario]["answers"][language]))
    change(answer)
    return answer


def _claim(answer: dict, draft_id: str, span: str) -> dict:
    draft = next(d for d in answer["drafts"] if d["draftId"] == draft_id)
    return next(c for c in draft["claims"] if c["span"] == span)


@pytest.mark.parametrize(
    ("change", "draft_id", "reason"),
    [
        (lambda a: a["drafts"].pop(0), "display-de", "draftMissing"),
        (
            lambda a: a["drafts"][0].update(claims=[]),
            "display-de",
            "noClaims",
        ),
        (
            lambda a: a["drafts"][0]["claims"].pop(),
            "display-de",
            "claimNotCovered",
        ),
        (
            lambda a: _claim(a, "display-de", "Kante D")["citations"][0].update(
                path="times.validityEnd", value="13.01.2027 23:59"
            ),
            "display-de",
            "citationNotRelevant",
        ),
        (
            lambda a: _claim(a, "display-de", "18:30").update(timeMeaning="reopening"),
            "display-de",
            "meaningMismatch",
        ),
        (
            lambda a: _claim(a, "display-de", "Kante D").update(span="Kante X"),
            "display-de",
            "spanNotFound",
        ),
    ],
)
def test_output_code_cannot_confirm_makes_the_draft_unverified(
    fx: Fixtures, change: Any, draft_id: str, reason: str
) -> None:
    harness = Harness(fx, "B")
    answer = _mutated("B-drafts", "de", change)
    session = harness.add("checkResult", check=harness.report("drafts", "de", answer))
    review = _draft(session, draft_id).review
    assert review.state == "cannotVerify"
    assert reason in {r.reason for r in review.rejected}


def test_a_note_passage_must_occur_in_the_open_note(fx: Fixtures) -> None:
    harness = Harness(fx, "C")
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")

    def change(answer: dict) -> None:
        cite = _claim(answer, "display-de", "Kante D")["citations"][1]
        cite["passage"] = "Ab 18:15 fahren die Ersatzbusse ab Kante B"

    answer = _mutated("C-note-drafts", "de", change)
    session = harness.add("checkResult", check=harness.report("drafts", "de", answer))
    reasons = {r.reason for r in _draft(session, "display-de").review.rejected}
    assert reasons == {"passageNotFound", "conflictNotFound"}


# Proposals


def test_proposals_that_break_a_rule_cannot_be_accepted(fx: Fixtures) -> None:
    harness = Harness(fx, "A")
    harness.check("drafts", "A-drafts")
    answer = json.loads(json.dumps(PROPOSALS["A"]["answers"]["it"]))
    reword = answer["drafts"][0]["changes"][0]
    reword["text"] = reword["text"].replace("{replacement[0].bay}", "D")
    session = harness.add(
        "proposalResult", proposal=harness.report("drafts", "it", answer)
    )
    proposal = _draft(session, "announcement-it").proposal
    assert proposal is not None and proposal.proposal.text is None
    assert [r.reason for r in proposal.proposal.rejected] == ["literalValue"]
    assert (
        harness.rejected("acceptProposal", draftId="announcement-it", revision=1)
        == "noProposal"
    )

    stale = {
        "kind": "catalogue",
        "target": "Trains are expected to run again from 18:00.",
        "after": None,
        "sentenceId": "next-information",
        "gaps": [{"gap": "time", "situation": None, "path": "times.nextInformationAt"}],
        "text": None,
    }
    en = {"drafts": [{"draftId": "app-en", "changes": [stale]}]}
    session = harness.add("proposalResult", proposal=harness.report("drafts", "en", en))
    rejected = _draft(session, "app-en").proposal
    assert rejected is not None
    assert [r.reason for r in rejected.proposal.rejected] == [
        "unsupportedNeedsDeletion"
    ]

    other = {"drafts": [{"draftId": "display-de", "changes": [stale]}]}
    session = harness.add(
        "proposalResult", proposal=harness.report("drafts", "de", other)
    )
    view = _draft(session, "display-de").proposal
    assert view is not None
    assert [r.reason for r in view.proposal.rejected] == ["draftNotEligible"]


def test_a_proposal_that_fails_the_recheck_cannot_be_accepted_unchanged(
    fx: Fixtures,
) -> None:
    harness = Harness(fx, "C")
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    harness.add("ingestPackage", at="18:11", package="PKG-0117-4")
    harness.add("saveVersion", at="18:12", package="PKG-0117-4", base=6)
    harness.check("drafts", "C-v7-drafts")
    unchanged = {
        "kind": "catalogue",
        "target": "Ersatzbus Felsbach Kante D.",
        "after": None,
        "sentenceId": "bay",
        "gaps": [
            {
                "gap": "stopB",
                "situation": None,
                "path": "serviceSegment.noTrainsBetween[1]",
            },
            {"gap": "bay", "situation": None, "path": "replacement[0].bay"},
        ],
        "text": None,
    }
    answer = {"drafts": [{"draftId": "display-de", "changes": [unchanged]}]}
    session = harness.add(
        "proposalResult", proposal=harness.report("drafts", "de", answer)
    )
    view = _draft(session, "display-de").proposal
    assert view is not None and view.proposal.recheck is not None
    assert view.proposal.recheck.codes == ["bayTimeMissing"]
    assert (
        harness.rejected("acceptProposal", draftId="display-de", revision=1)
        == "proposalFailsRecheck"
    )
    session = harness.add("rejectProposal", draftId="display-de", revision=1)
    assert _draft(session, "display-de").proposal.status == "rejected"  # type: ignore[union-attr]
    assert (
        harness.rejected("rejectProposal", draftId="display-de", revision=1)
        == "alreadyDecided"
    )


# Steps and versions


def test_scripted_steps_arrive_in_order_and_at_their_time(fx: Fixtures) -> None:
    harness = Harness(fx, "A")
    assert harness.rejected("publish", at="16:46") == "stepPending"
    assert harness.rejected("ingestPackage", at="16:44", package="PKG-0117-T1") == (
        "unexpectedStep"
    )
    assert harness.rejected("ingestPackage", at="16:45", package="PKG-0117-4") == (
        "unexpectedStep"
    )
    harness.events.append({"seq": 5, "kind": "runGateTests", "at": "16:41"})
    with pytest.raises(Rejected) as raised:
        harness.session()
    assert raised.value.code == "outOfOrder"
    harness.events.pop()

    c = Harness(fx, "C")
    c.add("receiveNote", at="18:08", note="NOTE-0117-04")
    assert c.rejected("saveVersion", at="18:11", package="PKG-0117-4", base=6) == (
        "unexpectedStep"
    )
    c.add("ingestPackage", at="18:11", package="PKG-0117-4")
    assert c.rejected("saveVersion", at="18:12", package="PKG-0117-4", base=5) == (
        "outdatedVersion"
    )


def test_adjusted_version_wording_cannot_change_a_fact(fx: Fixtures) -> None:
    harness = Harness(fx, "C")
    harness.add("receiveNote", at="18:08", note="NOTE-0117-04")
    harness.add("ingestPackage", at="18:11", package="PKG-0117-4")
    preset = fx.situation.save(7).texts["recommendation"]["de"] or ""
    wrong = preset.replace("ab Kante C.", "ab Kante B.")
    save = {"at": "18:12", "package": "PKG-0117-4", "base": 6}
    assert (
        harness.rejected(
            "saveVersion", **save, wording={"recommendation": {"de": wrong}}
        )
        == "wordingFindings"
    )
    with pytest.raises(ValueError):
        Envelope.model_validate(
            harness.envelope()
            | {"events": [{"seq": 3, "kind": "saveVersion", **save, "replacement": []}]}
        )

    adjusted = preset.replace(
        "Geänderter Abfahrtsort: Ab 18:15 fahren die Ersatzbusse (EV) nach Felsbach",
        "Ab 18:15 fahren sie",
    )
    assert adjusted != preset
    session = harness.add(
        "saveVersion", **save, wording={"recommendation": {"de": adjusted}}
    )
    version = session.version
    assert version.texts["recommendation"]["de"] == adjusted
    assert (
        version.texts["recommendation"]["fr"]
        == fx.situation.save(7).texts["recommendation"]["fr"]
    )
    plain = Harness(fx, "C")
    plain.add("receiveNote", at="18:08", note="NOTE-0117-04")
    plain.add("ingestPackage", at="18:11", package="PKG-0117-4")
    scripted = plain.add("saveVersion", **save).version
    assert version.facts() == scripted.facts()
