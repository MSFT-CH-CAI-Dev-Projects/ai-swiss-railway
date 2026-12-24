import json
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from hub_api.uc002.contract import (
    CheckAnswer,
    FieldCitation,
    NoteCitation,
    ProposalAnswer,
    SituationCitation,
)
from hub_api.uc002.fixtures import CHANNELS, LANGUAGES, Fixtures, load_fixtures

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data" / "synthetic"
RUNTIME = DATA / "uc-002" / "runtime"
SHARED_ROOT = DATA / "shared"
EVALUATION = DATA / "uc-002" / "evaluation"
EXPECTED = EVALUATION / "expected"
RESPONSES = EVALUATION / "responses"
DELETE = object()


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fixtures() -> Fixtures:
    return load_fixtures(RUNTIME, SHARED_ROOT)


def test_runtime_fixtures_hold_the_worked_example(fixtures: Fixtures) -> None:
    cases = {c.id: c for c in fixtures.cases.cases}
    a_drafts = {d.id: d.text for d in fixtures.drafts["A"].drafts}
    package = fixtures.package("PKG-0117-4")

    assert {k: c.opening_version for k, c in cases.items()} == {
        "A": 4,
        "B": 5,
        "B-prime": 5,
        "C": 6,
    }
    assert len(fixtures.situation.saves) == 7
    assert "corsia B" in a_drafts["announcement-it"]
    assert "18:00" in a_drafts["app-en"]
    assert "Lift" in a_drafts["app-de"]
    assert package is not None
    assert [(r.bay, r.start, r.until) for r in package.replacement][-2:] == [
        ("D", "16:40", "18:15"),
        ("C", "18:15", None),
    ]
    assert fixtures.notes.notes[0].effective_from == "18:15"
    assert list(fixtures.fixed) == ["B-prime-fr"]


def _set(path: str, key: str, value: object) -> Callable[[Path], None]:
    """Change or delete one value in a copy; `shared/` names the shared root."""

    def change(root: Path) -> None:
        file = root / path if path.startswith("shared/") else root / "runtime" / path
        data = read(file)
        target = data
        *parents, last = key.split(".")
        for part in parents:
            target = target[int(part)] if part.isdigit() else target[part]
        index = int(last) if last.isdigit() else last
        if value is DELETE:
            del target[index]
        else:
            target[index] = value
        file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    return change


def _stray_fixed(root: Path) -> None:
    fixed = root / "runtime" / "fixed"
    shutil.copy(fixed / "B-prime-fr.json", fixed / "C-de.json")


def _missing_fixed(root: Path) -> None:
    (root / "runtime" / "fixed" / "B-prime-fr.json").unlink()


@pytest.mark.parametrize(
    "change",
    [
        _set("catalogue.json", "unexpected", True),
        _set("catalogue.json", "sentences.3.texts.it", DELETE),
        _set("catalogue.json", "gapFields.stopB", DELETE),
        _set("catalogue.json", "sentences.0.texts.fr.L", "Perturbation à {stopA}"),
        _set("channels.json", "channels.0.id", "app"),
        _set("cues.json", "languages.it", DELETE),
        _set("situation.json", "saves.2.version", 4),
        _set("situation.json", "saves.0.texts.remark", DELETE),
        _set("situation.json", "saves.6.package", "PKG-0117-9"),
        _set("notes.json", "notes.0.situation", "VTB-2027-0118"),
        _set("packages.json", "packages.0.approvedBy", ["dispatcher"]),
        _set("packages.json", "packages.0.packageId", "PKG-0117-3"),
        _set("drafts/A.json", "drafts.11", DELETE),
        _set("drafts/A.json", "drafts.0.language", "fr"),
        _set("drafts/A.json", "drafts.0.basedOn", 5),
        _set("cases.json", "cases.0.script.0.at", "16:30"),
        _set("cases.json", "cases.0.history.0.package", "PKG-0117-4"),
        _set("cases.json", "cases.1.history.7.version", 6),
        _set("cases.json", "cases.3.script.0.note", "NOTE-0117-05"),
        _set("cases.json", "cases.3.script.0.version", 7),
        _set("cases.json", "cases.0.presetEdits.0.draftId", "poster-de"),
        _set("cases.json", "cases.3.presetDecisions.1.package", "PKG-0117-9"),
        _set("cases.json", "gateTests.0.draftId", "announcement-rm"),
        _set("fixed/B-prime-fr.json", "drafts.0.draftId", "display-de"),
        _set("fixed/B-prime-fr.json", "drafts.0.claims.0.citations.0.version", 9),
        _set("fixed/B-prime-fr.json", "drafts.0.claims.0.timeMeaning", "bay"),
        _stray_fixed,
        _missing_fixed,
        _set("notes.json", "notes.0.effectiveFrom", "6:15"),
    ],
    ids=[
        "unknown field",
        "sentence lacks a language",
        "undeclared gap",
        "gaps differ per language",
        "channels out of order",
        "cues lack a language",
        "versions skip a number",
        "first version incomplete",
        "version names unknown package",
        "note of another situation",
        "package names unknown approver",
        "runtime package reuses a golden ID",
        "draft missing",
        "draft ID and language disagree",
        "draft based on a later version",
        "script before the case opens",
        "version saved before its package",
        "case skips a version",
        "unknown note arrives",
        "step names two references",
        "preset edit of unknown draft",
        "decision cites unknown package",
        "gate test of unknown draft",
        "fixed response outside its group",
        "fixed response cites unknown version",
        "meaning on a claim that is no time",
        "fixed response no case names",
        "fixed response missing",
        "clock time without leading zero",
    ],
)
def test_loader_rejects_inconsistent_fixtures(
    tmp_path: Path, change: Callable[[Path], None]
) -> None:
    shutil.copytree(RUNTIME, tmp_path / "runtime")
    shutil.copytree(SHARED_ROOT, tmp_path / "shared")
    change(tmp_path)

    with pytest.raises(ValidationError):
        load_fixtures(tmp_path / "runtime", tmp_path / "shared")


def _resolve(data: object, path: str) -> object:
    for part in re.findall(r"[a-zA-Z]+|\[\d+\]", path):
        data = data[int(part[1:-1])] if part.startswith("[") else data[part]  # type: ignore[index]
    return data


def _targets(fixtures: Fixtures) -> dict[tuple[str, str, int], dict[str, str]]:
    found = {}
    for case in fixtures.cases.cases:
        drafts = fixtures.drafts[case.drafts].drafts
        for version in range(1, len(fixtures.situation.saves) + 1):
            found[(case.id, "drafts", version)] = {d.id: d.text for d in drafts}
    for snapshot in read(EXPECTED / "template.json")["snapshots"]:
        key = (snapshot["case"], "template", snapshot["version"])
        found[key] = snapshot["drafts"]
    return found


def _group(answer: CheckAnswer | ProposalAnswer, language: str) -> None:
    ids = [d.draft_id for d in answer.drafts]
    assert len(ids) == len(set(ids))
    assert {i.rsplit("-", 1)[1] for i in ids} == {language}


def test_hand_authored_checks_cite_the_true_values(fixtures: Fixtures) -> None:
    versions = read(EXPECTED / "versions.json")["versions"]
    related = {r.situation_number: r for r in fixtures.situation.related}
    notes = {n.id: n.text for n in fixtures.notes.notes}
    targets = _targets(fixtures)

    for scenario in read(RESPONSES / "checks.json")["scenarios"]:
        texts = targets[(scenario["case"], scenario["target"], scenario["version"])]
        assert set(scenario["answers"]) == set(LANGUAGES), scenario["id"]
        for language, raw in scenario["answers"].items():
            answer = CheckAnswer.model_validate(raw)
            _group(answer, language)
            assert len(answer.drafts) == len(CHANNELS)
            fixtures.check_citations(answer)
            for draft in answer.drafts:
                for claim in draft.claims:
                    where = (scenario["id"], draft.draft_id, claim.span)
                    assert claim.span in texts[draft.draft_id], where
                    for cite in claim.citations:
                        if isinstance(cite, FieldCitation):
                            facts = versions[cite.version - 1]
                            assert cite.version <= scenario["version"], where
                            assert _resolve(facts, cite.path) == cite.value, where
                        elif isinstance(cite, SituationCitation):
                            entry = related[cite.situation].model_dump(by_alias=True)
                            assert _resolve(entry, cite.path) == cite.value, where
                        else:
                            assert isinstance(cite, NoteCitation)
                            assert cite.note in scenario["openNotes"], where
                            assert cite.passage in notes[cite.note], where


def test_case_b_prime_fixture_differs_only_in_the_broken_citation(
    fixtures: Fixtures,
) -> None:
    scenarios = read(RESPONSES / "checks.json")["scenarios"]
    honest = next(s for s in scenarios if s["id"] == "B-drafts")["answers"]["fr"]
    fixed = fixtures.fixed["B-prime-fr"].model_dump(by_alias=True)
    changed = [
        (d["draftId"], c["span"], cite)
        for d, h in zip(fixed["drafts"], honest["drafts"], strict=True)
        for c, hc in zip(d["claims"], h["claims"], strict=True)
        for cite, honest_cite in zip(c["citations"], hc["citations"], strict=True)
        if cite != honest_cite
    ]

    assert changed == [
        (
            "display-fr",
            "quai D",
            {
                "kind": "field",
                "path": "replacement[0].bay",
                "version": 5,
                "value": "C",
            },
        )
    ]


def test_hand_authored_proposals_fill_known_sentences(fixtures: Fixtures) -> None:
    sentences = {s.id: s for s in fixtures.catalogue.sentences}
    sizes = {c.id: c.size for c in fixtures.channels.channels}
    related = {
        r.situation_number: r.model_dump(by_alias=True)
        for r in fixtures.situation.related
    }

    for scenario in read(RESPONSES / "proposals.json")["scenarios"]:
        for language, raw in scenario["answers"].items():
            answer = ProposalAnswer.model_validate(raw)
            _group(answer, language)
            for draft in answer.drafts:
                size = sizes[draft.draft_id.split("-")[0]]
                for change in draft.changes:
                    if change.kind != "catalogue":
                        continue
                    sentence = sentences[change.sentence_id or ""]
                    text = sentence.texts[language][size]
                    gaps = {g.gap for g in change.gaps}
                    assert gaps == set(re.findall(r"\{(\w+)\}", text)), draft.draft_id
                    for g in change.gaps:
                        if g.situation:
                            assert _resolve(related[g.situation], g.path)


def test_evaluation_fixtures_name_only_runtime_ids(fixtures: Fixtures) -> None:
    text = "".join(
        p.read_text(encoding="utf-8") for p in sorted(EVALUATION.rglob("*.json"))
    )
    packages = {
        p.package_id for p in fixtures.golden.packages + fixtures.packages.packages
    }
    situations = {fixtures.situation.situation_number} | {
        r.situation_number for r in fixtures.situation.related
    }
    versions = read(EXPECTED / "versions.json")["versions"]

    assert set(re.findall(r"PKG-\d{4}-[0-9A-Z]+", text)) <= packages
    assert set(re.findall(r"NOTE-\d{4}-\d{2}", text)) <= {
        n.id for n in fixtures.notes.notes
    }
    assert set(re.findall(r"VTB-\d{4}-\d{4}", text)) <= situations
    assert set(re.findall(r'"((?:display|announcement|app)-[a-z]{2})"', text)) <= (
        fixtures.draft_ids
    )
    assert [(v["meta"]["version"], v["meta"]["package"]) for v in versions] == [
        (s.version, s.package) for s in fixtures.situation.saves
    ]
    assert [t["id"] for t in read(EXPECTED / "gate-tests.json")["tests"]] == [
        g.id for g in fixtures.cases.gate_tests
    ]


def _keywords(schema: object) -> set[str]:
    if isinstance(schema, list):
        return set().union(*map(_keywords, schema)) if schema else set()
    if not isinstance(schema, dict):
        return set()
    found = set()
    for key, value in schema.items():
        if key in {"properties", "$defs"}:
            found |= set().union(*map(_keywords, value.values()))
        else:
            found |= {key} | _keywords(value)
    return found


@pytest.mark.parametrize("answer", [CheckAnswer, ProposalAnswer])
def test_contract_schemas_avoid_keywords_strict_mode_rejects(answer: type) -> None:
    unsupported = {
        "pattern",
        "format",
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "multipleOf",
        "minItems",
        "maxItems",
        "uniqueItems",
        "oneOf",
        "discriminator",
    }

    assert not _keywords(answer.model_json_schema()) & unsupported


def test_builder_outputs_are_current() -> None:
    result = subprocess.run(
        [sys.executable, str(EVALUATION / "build.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
