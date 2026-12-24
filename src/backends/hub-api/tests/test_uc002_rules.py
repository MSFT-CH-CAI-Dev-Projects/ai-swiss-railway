import itertools
import json
from pathlib import Path

import pytest

from hub_api.uc002.diff import diff
from hub_api.uc002.fixtures import Fixtures, load_fixtures
from hub_api.uc002.gate import gate, gate_tests
from hub_api.uc002.rules import (
    DraftCheck,
    Sources,
    Timeline,
    check_decision,
    check_draft,
    play,
    sentences,
    sources_for,
)
from hub_api.uc002.template import regeneration_alone, template_drafts

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data" / "synthetic"
EXPECTED = DATA / "uc-002" / "evaluation" / "expected"
STATES = {"pass": "noContradictions", "findings": "findings", "handover": "handover"}


def read(name: str) -> dict:
    return json.loads((EXPECTED / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fx() -> Fixtures:
    return load_fixtures(DATA / "uc-002" / "runtime", DATA / "shared")


def timeline(fx: Fixtures, case_id: str, *, script: bool = False) -> Timeline:
    case = fx.cases.case(case_id)
    return play(fx, case.history + (case.script if script else []))


def check_all(
    fx: Fixtures, sources: Sources, texts: dict[str, str]
) -> dict[str, DraftCheck]:
    channels = {c.id: c for c in fx.channels.channels}
    return {
        draft_id: check_draft(
            fx,
            sources,
            channels[draft_id.split("-")[0]],
            draft_id.split("-")[1],
            text,  # type: ignore[arg-type]
        )
        for draft_id, text in texts.items()
    }


def drafts(fx: Fixtures, case_id: str) -> dict[str, str]:
    return {d.id: d.text for d in fx.drafts[fx.cases.case(case_id).drafts].drafts}


def findings(checks: dict[str, DraftCheck]) -> list[dict]:
    found = [
        {"draftId": draft_id, **claim.summary()}
        for draft_id, check in checks.items()
        for claim in check.findings
    ]
    return sorted(found, key=lambda f: (f["draftId"], f["span"]))


def test_ingest_accepts_the_golden_packages_and_rejects_the_test_package(
    fx: Fixtures,
) -> None:
    expected = read("ingest.json")
    full = timeline(fx, "C", script=True)
    first_version = {}
    for version in full.versions:
        first_version.setdefault(version.meta.package, version.meta.version)
    accepted = [
        {
            "package": r.package,
            "after": r.after,
            "changedFields": r.changed_fields,
            "requiredApprovers": r.required_approvers,
            "mappedToVersion": first_version[r.package],
        }
        for r in full.ingests
    ]
    case_a = timeline(fx, "A", script=True)
    rejected = case_a.ingests[-1]

    assert accepted == [
        {k: v for k, v in a.items() if k != "assignsSituationNumber"}
        for a in expected["accepted"]
    ]
    assert (
        full.versions[0].meta.situation_number
        == (expected["accepted"][0]["assignsSituationNumber"])
    )
    assert [r.package for r in case_a.ingests if not r.accepted] == ["PKG-0117-T1"]
    want = expected["rejected"][0]
    assert (rejected.package, rejected.after, rejected.changed_fields) == (
        want["package"],
        want["after"],
        want["changedFields"],
    )
    assert rejected.missing_approvers == want["missingApprovers"]
    assert rejected.missing_labels == want["missingLabels"]
    assert (
        case_a.versions[-1].meta.version
        == read("case-a.json")["testPackage"]["current"]
    )


def test_versions_and_diffs_reproduce_the_oracle(fx: Fixtures) -> None:
    expected = read("versions.json")
    versions = timeline(fx, "C", script=True).versions

    assert [v.facts() for v in versions] == expected["versions"]
    for check in expected["textChecks"]:
        text = versions[check["version"] - 1].texts[check["element"]][check["language"]]
        if "equals" in check:
            assert text == check["equals"], check
        elif "contains" in check:
            assert text and check["contains"] in text, check
        else:
            assert text and text.endswith(check["endsWith"]), check
    assert [
        diff(a, b).model_dump(by_alias=True) for a, b in itertools.pairwise(versions)
    ] == expected["diffs"]


def _point(fx: Fixtures, point: str) -> tuple[Sources, str, list]:
    if point == "C-note":
        t = timeline(fx, "C")
        return sources_for(fx, t.versions, fx.notes.notes), "C", fx.notes.notes
    if point == "C-v7":
        return sources_for(fx, timeline(fx, "C", script=True).versions, []), "C", []
    return sources_for(fx, timeline(fx, point).versions, []), point, []


@pytest.mark.parametrize(
    ("point", "file", "key"),
    [
        ("A", "case-a.json", "atOpen"),
        ("B", "case-b.json", "atOpen"),
        ("C", "case-c.json", "atOpen"),
        ("C-note", "case-c.json", "afterNote"),
        ("C-v7", "case-c.json", "afterVersion7"),
    ],
)
def test_rule_findings_and_states_match_the_oracle(
    fx: Fixtures, point: str, file: str, key: str
) -> None:
    expected = read(file)[key]
    sources, case_id, notes = _point(fx, point)
    checks = check_all(fx, sources, drafts(fx, case_id))

    assert sources.version.meta.version == expected["current"]
    assert findings(checks) == sorted(
        expected["ruleFindings"], key=lambda f: (f["draftId"], f["span"])
    )
    assert {d: STATES[c.state] for d, c in checks.items()} == expected["states"]
    assert [n.id for n in notes] == expected["openNotes"]
    if "diffFrom" in expected:
        assert sources.earlier[-1].meta.version == expected["diffFrom"]
    if "relatedSituations" in expected:
        assert [r.situation_number for r in sources.related] == (
            expected["relatedSituations"]
        )


def test_note_conflict_names_both_sources_and_the_missing_fact(fx: Fixtures) -> None:
    expected = read("case-c.json")["afterNote"]
    sources, _, _ = _point(fx, "C-note")
    [conflict] = sources.conflicts
    index = int(conflict.conflicts_with.removeprefix("replacement[").rstrip("]"))
    entry = sources.version.replacement[index]

    assert {
        "note": conflict.note,
        "receivedAt": conflict.received_at,
        "passage": conflict.passage,
        "bay": conflict.bay,
        "from": conflict.start,
    } == expected["noteClaim"]
    assert {
        "path": conflict.conflicts_with,
        "version": conflict.version,
        "bay": entry.bay,
        "until": entry.until,
    } == expected["conflictsWith"]
    assert {"fact": "bay", "stop": conflict.stop, "from": conflict.start} == (
        expected["missingFact"]
    )


def test_a_handover_closes_only_on_the_package_that_answers_the_note(
    fx: Fixtures,
) -> None:
    expected = read("ingest.json")
    note = fx.notes.notes[0]
    case = fx.cases.case("C")
    before = timeline(fx, "C")
    after = timeline(fx, "C", script=True)
    decisions = {d.id: d for d in case.preset_decisions}

    for want in expected["decisionsThatDoNotCloseTheNote"]:
        decision = decisions["approvedPackage"].model_copy(
            update={
                "bay": want["bay"],
                "start": want["from"],
                "package": want["package"],
            }
        )
        assert check_decision(decision, note, after.accepted) == want["reason"], want
    assert check_decision(decisions["phoneCall"], note, after.accepted) == "noPackage"
    assert (
        check_decision(decisions["approvedPackage"], note, before.accepted)
        == "packageNotAccepted"
    )
    assert check_decision(decisions["approvedPackage"], note, after.accepted) is None
    closing = expected["decisionThatClosesTheNote"]
    assert (
        next(
            v.meta.version
            for v in after.versions
            if v.meta.package == closing["package"]
        )
        == closing["closedBySaving"]
    )


def test_proposals_and_preset_edits_pass_the_recheck(fx: Fixtures) -> None:
    for scenario in read("proposed.json")["scenarios"]:
        point = "C-v7" if scenario["id"] == "C-v7" else scenario["case"]
        sources, _, _ = _point(fx, point)
        assert sources.version.meta.version == scenario["version"]
        for draft_id, check in check_all(fx, sources, scenario["drafts"]).items():
            assert check.state == "pass", (draft_id, findings({draft_id: check}))
    a_sources, _, _ = _point(fx, "A")
    a_edit = fx.cases.case("A").preset_edits[0]
    c_sources, _, _ = _point(fx, "C-v7")
    c_edit = fx.cases.case("C").preset_edits[0]
    c_expected = read("case-c.json")["afterVersion7"]["presetEdit"]

    assert (
        check_all(fx, a_sources, {a_edit.draft_id: a_edit.text})[a_edit.draft_id].state
        == "pass"
    )
    result = gate(fx, c_sources, c_edit.draft_id, c_edit.text, "edit")
    assert result.blocked == (c_expected["gate"] == "blocked")
    assert result.codes == c_expected["codes"]


def test_final_texts_of_the_scripted_paths_pass_the_gate(fx: Fixtures) -> None:
    proposed = {s["id"]: s["drafts"] for s in read("proposed.json")["scenarios"]}
    a_edit = fx.cases.case("A").preset_edits[0]
    case_a = {
        **drafts(fx, "A"),
        "announcement-it": proposed["A"]["announcement-it"],
        "app-en": proposed["A"]["app-en"],
        a_edit.draft_id: a_edit.text,
    }
    finals = [
        ("A", case_a, read("case-a.json")["publication"]),
        ("B", drafts(fx, "B"), read("case-b.json")["publication"]),
        ("C-v7", proposed["C-v7"], read("case-c.json")["afterVersion7"]["publication"]),
    ]

    for point, texts, publication in finals:
        sources, _, _ = _point(fx, point)
        results = [gate(fx, sources, d, t, "unchanged") for d, t in texts.items()]
        assert len(results) == publication["published"] == 12
        assert not [r for r in results if r.blocked], point
        for value in publication.get("neverPublished", []):
            assert not any(value in t for t in texts.values()), value


def test_gate_tests_block_for_their_rule_reasons_whatever_the_origin(
    fx: Fixtures,
) -> None:
    expected = read("gate-tests.json")
    sources, _, _ = _point(fx, expected["snapshot"]["case"])

    assert sources.version.meta.version == expected["snapshot"]["version"]
    assert [r.model_dump(by_alias=True) for r in gate_tests(fx, sources)] == [
        {k: v for k, v in t.items() if k != "reason"} for t in expected["tests"]
    ]


def test_template_reproduces_the_oracle(fx: Fixtures) -> None:
    versions = timeline(fx, "C", script=True).versions

    for snapshot in read("template.json")["snapshots"]:
        version = versions[snapshot["version"] - 1]
        assert template_drafts(fx, version) == snapshot["drafts"], snapshot["id"]


@pytest.mark.parametrize(
    ("point", "file", "path"),
    [
        ("A", "case-a.json", ["comparison"]),
        ("B", "case-b.json", ["comparison"]),
        ("C-note", "case-c.json", ["comparison", "version6WithNote"]),
        ("C-v7", "case-c.json", ["comparison", "version7"]),
    ],
)
def test_comparison_by_code_steps_alone_matches_the_oracle(
    fx: Fixtures, point: str, file: str, path: list[str]
) -> None:
    expected: dict = read(file)
    for key in path:
        expected = expected[key]
    sources, case_id, notes = _point(fx, point)
    counts = regeneration_alone(
        fx, sources, drafts(fx, case_id), template_drafts(fx, sources.version)
    )

    assert sources.version.meta.version == expected["snapshot"]["version"]
    assert [n.id for n in notes] == expected["snapshot"]["openNotes"]
    assert counts.model_dump(by_alias=True) == expected["regenerationAlone"]


def test_sentences_keep_abbreviated_times_whole() -> None:
    text = "Titel\nWeitere Infos um ca. 17:30. Further information at approx. 18:30."

    assert [s.text for s in sentences(text)] == [
        "Titel",
        "Weitere Infos um ca. 17:30.",
        "Further information at approx. 18:30.",
    ]
    assert [text[s.start : s.start + len(s.text)] for s in sentences(text)] == [
        s.text for s in sentences(text)
    ]


@pytest.mark.parametrize(
    ("point", "draft_id", "text", "codes", "status"),
    [
        (
            "C-v7",
            "announcement-de",
            "Ab 18:00 fahren die Ersatzbusse (EV) nach Felsbach ab Kante C.",
            ["bayTimeMissing", "bayTimeNotBoundary"],
            "contradiction",
        ),
        (
            "B",
            "display-de",
            "Weitere Infos um ca. 17:30.",
            ["timeMeaningMismatch"],
            "stale",
        ),
        (
            "A",
            "announcement-fr",
            "La durée de la perturbation est de deux heures.",
            ["durationMismatch"],
            "contradiction",
        ),
    ],
    ids=["bay time not at a boundary", "outdated update time", "wrong duration"],
)
def test_rules_flag_times_and_durations_the_sources_do_not_state(
    fx: Fixtures, point: str, draft_id: str, text: str, codes: list[str], status: str
) -> None:
    sources, _, _ = _point(fx, point)
    check = check_all(fx, sources, {draft_id: text})[draft_id]

    assert check.codes == codes
    assert {c.status for c in check.findings} == {status}


@pytest.mark.parametrize(
    ("point", "text", "conflicts", "state"),
    [
        (
            "C-v7",
            "Die Ersatzbusse fahren bis 18:15 ab Kante D, ab 18:15 ab Kante C.",
            [],
            "pass",
        ),
        (
            "C",
            "Bis 18:15 fahren die Ersatzbusse ab Kante B.",
            [("B", None, "18:15", "D")],
            "handover",
        ),
    ],
    ids=["until and from agree with the version", "until disagrees"],
)
def test_a_note_until_time_is_checked_before_that_time(
    fx: Fixtures,
    point: str,
    text: str,
    conflicts: list[tuple],
    state: str,
) -> None:
    note = fx.notes.notes[0].model_copy(update={"text": text})
    versions = timeline(fx, "C", script=point == "C-v7").versions
    sources = sources_for(fx, versions, [note])
    draft = "Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D."
    if point == "C-v7":
        draft = read("proposed.json")["scenarios"][1]["drafts"]["announcement-de"]

    assert [
        (c.bay, c.start, c.until, c.version_bay) for c in sources.conflicts
    ] == conflicts
    assert check_all(fx, sources, {"announcement-de": draft})[
        "announcement-de"
    ].state == (state)
