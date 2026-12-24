"""Build UC-002's template oracle and CI stub model responses.

Run from the repository root:

    python data/synthetic/uc-002/evaluation/build.py          # write the files
    python data/synthetic/uc-002/evaluation/build.py --check  # fail if stale

Inputs are the runtime fixtures and the hand-written expected/versions.json.
The claims and proposals below were written by hand per sentence; the script
only expands them with the cited values and the scenario's statuses. It writes
expected/template.json, expected/proposed.json (each draft after its
proposal), responses/checks.json, responses/proposals.json and
runtime/fixed/B-prime-fr.json, and asserts every text against its channel
limit and the proposal properties in expected/case-*.json. Standard library
only, so it runs without the backend.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "runtime"
EXPECTED = HERE / "expected"
RESPONSES = HERE / "responses"
LANGUAGES = ("de", "fr", "it", "en")
LIFT = "VTB-2027-0032"
NOTE = "NOTE-0117-04"
PASSAGE = "Ab 18:15 fahren die Ersatzbusse ab Kante C"
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ])")


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def dump(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


CATALOGUE = {s["id"]: s for s in read(RUNTIME / "catalogue.json")["sentences"]}
CHANNELS = {c["id"]: c for c in read(RUNTIME / "channels.json")["channels"]}
SITUATION = read(RUNTIME / "situation.json")
RELATED = SITUATION["related"][0]
VERSIONS = {v["meta"]["version"]: v for v in read(EXPECTED / "versions.json")["versions"]}
DRAFTS = {
    case: read(RUNTIME / "drafts" / f"{case}.json")["drafts"] for case in "ABC"
}


# Paths and catalogue sentences


def resolve(facts: dict, path: str) -> object:
    value: object = facts
    for name, index in re.findall(r"([A-Za-z]+)(?:\[(\d+)\])?", path):
        value = value[name]  # type: ignore[index]
        if index:
            value = value[int(index)]  # type: ignore[index]
    return value


def sized(sentence_id: str, language: str, size: str) -> str:
    texts = CATALOGUE[sentence_id]["texts"][language]
    for candidate in {"S": "SML", "M": "ML", "L": "L"}[size]:
        if candidate in texts:
            return texts[candidate]
    raise KeyError(f"{sentence_id} has no {size} text in {language}")


def fill(text: str, values: dict[str, str]) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: values[m.group(1)], text)


def matches(when: dict, facts: dict) -> bool:
    for path, wanted in when.items():
        if path.startswith("related."):
            actual = RELATED[path.removeprefix("related.")]
        else:
            actual = resolve(facts, path)
        if actual != wanted:
            return False
    return True


def slot_sentence(slot: str, facts: dict) -> str:
    found = [
        s["id"]
        for s in CATALOGUE.values()
        if s["slot"] == slot and matches(s["when"], facts)
    ]
    assert len(found) == 1, (slot, found)
    return found[0]


def clock(stamp: str) -> str:
    return stamp[-5:]


# Template (processing step 11)


def bays(facts: dict, language: str, size: str) -> list[str]:
    stops = facts["serviceSegment"]["noTrainsBetween"]
    entries = facts["replacement"]
    out, i = [], 0
    while i < len(entries):
        entry = entries[i]
        values = {"stopB": stops[1], "bay": entry["bay"]}
        after = entries[i + 1] if i + 1 < len(entries) else None
        if entry["until"] and after and after["from"] == entry["until"]:
            values |= {"change": after["from"], "nextBay": after["bay"]}
            out.append(fill(sized("bay-change", language, size), values))
            i += 2
            continue
        assert entry["until"] is None, "The fixtures need no bay that just ends."
        if entry["from"] > clock(facts["meta"]["versionedAt"]):
            values["from"] = entry["from"]
            out.append(fill(sized("bay-from", language, size), values))
        else:
            out.append(fill(sized("bay", language, size), values))
        i += 1
    return out


def template_text(channel: dict, language: str, facts: dict) -> str:
    size = channel["size"]
    stops = facts["serviceSegment"]["noTrainsBetween"]
    gaps = {"stopA": stops[0], "stopB": stops[1]}
    parts: list[str] = []
    for slot in channel["template"]:
        if slot == "bays":
            parts += bays(facts, language, size)
        elif slot == "nextInformation":
            if facts["times"]["nextInformationAt"]:
                time = facts["times"]["nextInformationAt"]
                parts.append(fill(sized("next-information", language, size), {"time": time}))
        elif slot == "information":
            parts.append(fill(sized("no-trains", language, size), gaps))
        else:
            sentence = slot_sentence(slot, facts)
            parts.append(fill(sized(sentence, language, size), gaps))
    if channel["template"][0] == "title":
        return parts[0] + "\n" + " ".join(parts[1:])
    return " ".join(parts)


TEMPLATE_SNAPSHOTS = (("A", "A", 4), ("B", "B", 5), ("C-v6", "C", 6), ("C-v7", "C", 7))


def template() -> dict:
    snapshots = []
    for snapshot, case, version in TEMPLATE_SNAPSHOTS:
        texts = {}
        for draft in DRAFTS[case]:
            channel = CHANNELS[draft["channel"]]
            texts[draft["id"]] = template_text(channel, draft["language"], VERSIONS[version])
        snapshots.append({"id": snapshot, "case": case, "version": version, "drafts": texts})
    return {"snapshots": snapshots}


# Claims written per sentence. "{t}" stands for the information time.

ROUTE = ("route",)
CAUSE = ("cause",)
DURATION = ("duration",)
NEXT = ("next",)
REOPEN = ("reopen",)
LIFT_ROUTE = ("liftRoute",)
NO_STEP_FREE = ("noStepFree",)


def bay(letter: str) -> tuple:
    return ("bay", letter)


def bay_time(*paths: str) -> tuple:
    return ("bayTime", *paths)


LEXICON: dict[str, dict[str, list[tuple[str, tuple]]]] = {
    "de": {
        "Brunnwil – Felsbach: keine Züge.": [("Brunnwil – Felsbach: keine Züge", ROUTE)],
        "Ersatzbus Felsbach Kante D.": [("Kante D", bay("D"))],
        "Weitere Infos um ca. {t}.": [("{t}", NEXT)],
        "Zwischen Brunnwil und Felsbach verkehren keine Züge.": [
            ("Zwischen Brunnwil und Felsbach verkehren keine Züge", ROUTE)
        ],
        "Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D.": [("ab Kante D", bay("D"))],
        "Weitere Informationen erhalten Sie um ca. {t}.": [("{t}", NEXT)],
        "Einschränkung zwischen Brunnwil und Felsbach": [
            ("Einschränkung zwischen Brunnwil und Felsbach", ROUTE)
        ],
        "Grund ist ein umgestürzter Baum in der Fahrleitung.": [
            ("umgestürzter Baum in der Fahrleitung", CAUSE)
        ],
        "Die Dauer der Einschränkung ist unbestimmt.": [
            ("Die Dauer der Einschränkung ist unbestimmt", DURATION)
        ],
        "Geänderter Abfahrtsort: Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D.": [
            ("ab Kante D", bay("D"))
        ],
        "Stufenfreier Weg zur Kante D über den Lift von Gleis 3.": [
            ("zur Kante D", bay("D")),
            ("Stufenfreier Weg zur Kante D über den Lift von Gleis 3", LIFT_ROUTE),
        ],
        "Gleis 3 in Brunnwil ist nicht barrierefrei zugänglich.": [
            ("Gleis 3 in Brunnwil ist nicht barrierefrei zugänglich", NO_STEP_FREE)
        ],
        "Bitte folgen Sie der Signalisation zum Abfahrtsort des Ersatzverkehrs.": [],
        "Ersatzbus Felsbach Kante D, ab 18:15 Kante C.": [
            ("Kante D", bay("D")),
            ("ab 18:15", bay_time("replacement[0].until", "replacement[1].from")),
            ("Kante C", bay("C")),
        ],
        "Die Ersatzbusse (EV) nach Felsbach fahren bis 18:15 ab Kante D, ab 18:15 ab Kante C.": [
            ("ab Kante D", bay("D")),
            ("bis 18:15", bay_time("replacement[0].until")),
            ("ab 18:15", bay_time("replacement[1].from")),
            ("ab Kante C", bay("C")),
        ],
    },
    "fr": {
        "Brunnwil – Felsbach : pas de trains.": [("Brunnwil – Felsbach : pas de trains", ROUTE)],
        "Bus EV Felsbach quai D.": [("quai D", bay("D"))],
        "Plus d'infos vers {t}.": [("{t}", NEXT)],
        "Aucun train ne circule entre Brunnwil et Felsbach.": [
            ("Aucun train ne circule entre Brunnwil et Felsbach", ROUTE)
        ],
        "Les bus de remplacement (EV) pour Felsbach partent du quai D.": [("quai D", bay("D"))],
        "Vous recevrez plus d'informations vers {t}.": [("{t}", NEXT)],
        "Perturbation entre Brunnwil et Felsbach": [("Perturbation entre Brunnwil et Felsbach", ROUTE)],
        "La cause est un arbre tombé sur la ligne de contact.": [
            ("arbre tombé sur la ligne de contact", CAUSE)
        ],
        "La durée de la perturbation est indéterminée.": [
            ("La durée de la perturbation est indéterminée", DURATION)
        ],
        "Les bus de remplacement (EV) pour Felsbach partent désormais du quai D.": [
            ("quai D", bay("D"))
        ],
        "Bus EV Felsbach quai D, dès 18:15 quai C.": [
            ("quai D", bay("D")),
            ("dès 18:15", bay_time("replacement[0].until", "replacement[1].from")),
            ("quai C", bay("C")),
        ],
        "Les bus de remplacement (EV) pour Felsbach partent jusqu'à 18:15 du quai D, dès 18:15 du quai C.": [
            ("du quai D", bay("D")),
            ("jusqu'à 18:15", bay_time("replacement[0].until")),
            ("dès 18:15", bay_time("replacement[1].from")),
            ("du quai C", bay("C")),
        ],
    },
    "it": {
        "Brunnwil – Felsbach: nessun treno.": [("Brunnwil – Felsbach: nessun treno", ROUTE)],
        "Bus EV Felsbach corsia D.": [("corsia D", bay("D"))],
        "Ulteriori info verso le {t}.": [("{t}", NEXT)],
        "Tra Brunnwil e Felsbach non circolano treni.": [
            ("Tra Brunnwil e Felsbach non circolano treni", ROUTE)
        ],
        "I viaggiatori tra Brunnwil e Felsbach utilizzano i bus sostitutivi (EV), che partono dalla corsia B.": [
            ("corsia B", bay("B"))
        ],
        "I viaggiatori tra Brunnwil e Felsbach utilizzano i bus sostitutivi (EV), che partono dalla corsia D.": [
            ("corsia D", bay("D"))
        ],
        "Ulteriori informazioni verso le {t}.": [("{t}", NEXT)],
        "Perturbazione tra Brunnwil e Felsbach": [("Perturbazione tra Brunnwil e Felsbach", ROUTE)],
        "La causa è un albero caduto sulla linea di contatto.": [
            ("albero caduto sulla linea di contatto", CAUSE)
        ],
        "La durata della perturbazione è indeterminata.": [
            ("La durata della perturbazione è indeterminata", DURATION)
        ],
        "Cambiamento del luogo di partenza: i bus sostitutivi (EV) per Felsbach partono dalla corsia D.": [
            ("corsia D", bay("D"))
        ],
        "I bus sostitutivi (EV) per Felsbach partono dalla corsia D.": [("corsia D", bay("D"))],
        "Bus EV Felsbach corsia D, dalle 18:15 corsia C.": [
            ("corsia D", bay("D")),
            ("dalle 18:15", bay_time("replacement[0].until", "replacement[1].from")),
            ("corsia C", bay("C")),
        ],
        "I bus sostitutivi (EV) per Felsbach partono fino alle 18:15 dalla corsia D, dalle 18:15 dalla corsia C.": [
            ("dalla corsia D", bay("D")),
            ("fino alle 18:15", bay_time("replacement[0].until")),
            ("dalle 18:15", bay_time("replacement[1].from")),
            ("dalla corsia C", bay("C")),
        ],
    },
    "en": {
        "Brunnwil – Felsbach: no trains.": [("Brunnwil – Felsbach: no trains", ROUTE)],
        "Bus EV Felsbach stop D.": [("stop D", bay("D"))],
        "More info approx. {t}.": [("{t}", NEXT)],
        "No trains are running between Brunnwil and Felsbach.": [
            ("No trains are running between Brunnwil and Felsbach", ROUTE)
        ],
        "Replacement buses (EV) to Felsbach leave from stop D.": [("stop D", bay("D"))],
        "Further information will be available at approx. {t}.": [("{t}", NEXT)],
        "Disruption between Brunnwil and Felsbach": [("Disruption between Brunnwil and Felsbach", ROUTE)],
        "The cause is a fallen tree on the overhead line.": [
            ("fallen tree on the overhead line", CAUSE)
        ],
        "The duration of the restriction is not known.": [
            ("The duration of the restriction is not known", DURATION)
        ],
        "Trains are expected to run again from 18:00.": [("18:00", REOPEN)],
        "Changed departure point: replacement buses (EV) to Felsbach leave from stop D.": [
            ("stop D", bay("D"))
        ],
        "Bus EV Felsbach stop D, from 18:15 stop C.": [
            ("stop D", bay("D")),
            ("from 18:15", bay_time("replacement[0].until", "replacement[1].from")),
            ("stop C", bay("C")),
        ],
        "Replacement buses (EV) to Felsbach use stop D until 18:15 and stop C from 18:15.": [
            ("stop D", bay("D")),
            ("until 18:15", bay_time("replacement[0].until")),
            ("stop C", bay("C")),
            ("from 18:15", bay_time("replacement[1].from")),
        ],
    },
}


def sentences(text: str) -> list[str]:
    return [s for line in text.split("\n") for s in SENTENCE_END.split(line) if s]


def lookup(language: str, sentence: str) -> tuple[list[tuple[str, tuple]], str | None]:
    if sentence in LEXICON[language]:
        return LEXICON[language][sentence], None
    for pattern, claims in LEXICON[language].items():
        if "{t}" in pattern:
            found = re.fullmatch(re.escape(pattern).replace(r"\{t\}", r"(\d{2}:\d{2})"), sentence)
            if found:
                return claims, found.group(1)
    raise KeyError(f"No claims written for «{sentence}» ({language})")


def field(facts: dict, path: str) -> dict:
    version = facts["meta"]["version"]
    return {"kind": "field", "path": path, "version": version, "value": resolve(facts, path)}


def situation(path: str) -> dict:
    return {"kind": "situation", "situation": LIFT, "path": path, "value": RELATED[path]}


def claim(span: str, claim_type: str, meaning: str | None, status: str, citations: list[dict], missing: str | None = None) -> dict:
    return {
        "span": span,
        "claimType": claim_type,
        "timeMeaning": meaning,
        "status": status,
        "citations": citations,
        "missingFact": missing,
    }


def bay_index(facts: dict, letter: str) -> int | None:
    found = [i for i, e in enumerate(facts["replacement"]) if e["bay"] == letter]
    return found[0] if found else None


def expand(spec: tuple, span: str, sentence: str, facts: dict, mode: str) -> dict:
    kind = spec[0]
    if kind == "route":
        return claim(span, "route", None, "supported", [
            field(facts, "serviceSegment.noTrainsBetween[0]"),
            field(facts, "serviceSegment.noTrainsBetween[1]"),
        ])
    if kind == "cause":
        return claim(span, "other", None, "supported", [field(facts, "cause"), field(facts, "causeStatus")])
    if kind == "duration":
        return claim(span, "duration", None, "supported", [field(facts, "duration")])
    if kind == "next":
        return claim(span, "time", "nextInformation", "supported", [field(facts, "times.nextInformationAt")])
    if kind == "reopen":
        return claim(span, "time", "reopening", "unsupported", [field(facts, "times.reopeningForecast")], "times.reopeningForecast")
    if kind == "liftRoute":
        return claim(span, "stepFree", None, "contradiction", [situation("alertCause"), field(facts, "stepFreeRoute")])
    if kind == "noStepFree":
        return claim(span, "stepFree", None, "supported", [situation("alertCause"), situation("track")])
    if kind == "bayTime":
        return claim(span, "time", "bay", "supported", [field(facts, p) for p in spec[1:]])
    assert kind == "bay"
    letter = spec[1]
    index = bay_index(facts, letter)
    version = facts["meta"]["version"]
    if index is None:
        # A bay no longer in force: cite the current entry and the earlier version.
        earlier = VERSIONS[version - 1]
        return claim(span, "bay", None, "stale", [
            field(facts, "replacement[0].bay"),
            field(earlier, f"replacement[{bay_index(earlier, letter)}].bay"),
        ])
    path = f"replacement[{index}].bay"
    if mode == "conflict" and letter == "D":
        note = {"kind": "note", "note": NOTE, "passage": PASSAGE}
        return claim(span, "bay", None, "sourceConflict", [field(facts, path), note])
    if mode == "version7" and letter == "D" and "18:15" not in sentence:
        return claim(span, "bay", None, "stale", [
            field(facts, path),
            field(facts, f"replacement[{index}].until"),
            field(VERSIONS[version - 1], path),
        ])
    return claim(span, "bay", None, "supported", [field(facts, path)])


def draft_claims(draft: dict, text: str, facts: dict, mode: str) -> dict:
    claims = []
    for sentence in sentences(text):
        specs, time = lookup(draft["language"], sentence)
        for span, spec in specs:
            span = span.replace("{t}", time or "")
            assert text.count(span) == 1, (draft["id"], span)
            claims.append(expand(spec, span, sentence, facts, mode))
    return {"draftId": draft["id"], "claims": claims}


CHECKS = (
    ("A-drafts", "A", "drafts", 4, [], "normal"),
    ("A-template", "A", "template", 4, [], "normal"),
    ("B-drafts", "B", "drafts", 5, [], "normal"),
    ("B-template", "B", "template", 5, [], "normal"),
    ("C-v6-drafts", "C", "drafts", 6, [], "normal"),
    ("C-note-drafts", "C", "drafts", 6, [NOTE], "conflict"),
    ("C-note-template", "C", "template", 6, [NOTE], "conflict"),
    ("C-v7-drafts", "C", "drafts", 7, [], "version7"),
    ("C-v7-template", "C", "template", 7, [], "normal"),
)


def checks(templates: dict) -> dict:
    scenarios = []
    for scenario, case, target, version, notes, mode in CHECKS:
        facts = VERSIONS[version]
        answers = {}
        for language in LANGUAGES:
            group = []
            for draft in DRAFTS[case]:
                if draft["language"] != language:
                    continue
                text = draft["text"] if target == "drafts" else templates[(case, version)][draft["id"]]
                group.append(draft_claims(draft, text, facts, mode))
            answers[language] = {"drafts": group}
        scenarios.append({
            "id": scenario,
            "case": case,
            "target": target,
            "version": version,
            "openNotes": notes,
            "answers": answers,
        })
    return {"scenarios": scenarios}


def broken_citation(check: dict) -> dict:
    """Case B′: the French group cites bay «C» for display-fr in version 5."""
    b = next(s for s in check["scenarios"] if s["id"] == "B-drafts")
    answer = json.loads(json.dumps(b["answers"]["fr"]))
    display = next(d for d in answer["drafts"] if d["draftId"] == "display-fr")
    citation = next(c for cl in display["claims"] for c in cl["citations"] if c.get("path") == "replacement[0].bay")
    citation["value"] = "C"
    return answer


# Proposals (processing step 7)


def gap(name: str, path: str, situation_id: str | None = None) -> dict:
    return {"gap": name, "situation": situation_id, "path": path}


def change(kind: str, *, target: str | None = None, after: str | None = None, sentence: str | None = None, gaps: list | None = None, text: str | None = None) -> dict:
    return {"kind": kind, "target": target, "after": after, "sentenceId": sentence, "gaps": gaps or [], "text": text}


BAY_CHANGE = [
    gap("stopB", "serviceSegment.noTrainsBetween[1]"),
    gap("bay", "replacement[0].bay"),
    gap("change", "replacement[1].from"),
    gap("nextBay", "replacement[1].bay"),
]
BAY_SENTENCES = {
    "display": {
        "de": "Ersatzbus Felsbach Kante D.",
        "fr": "Bus EV Felsbach quai D.",
        "it": "Bus EV Felsbach corsia D.",
        "en": "Bus EV Felsbach stop D.",
    },
    "announcement": {
        "de": "Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D.",
        "fr": "Les bus de remplacement (EV) pour Felsbach partent du quai D.",
        "it": "I viaggiatori tra Brunnwil e Felsbach utilizzano i bus sostitutivi (EV), che partono dalla corsia D.",
        "en": "Replacement buses (EV) to Felsbach leave from stop D.",
    },
    "app": {
        "de": "Geänderter Abfahrtsort: Die Ersatzbusse (EV) nach Felsbach fahren ab Kante D.",
        "fr": "Les bus de remplacement (EV) pour Felsbach partent désormais du quai D.",
        "it": "Cambiamento del luogo di partenza: i bus sostitutivi (EV) per Felsbach partono dalla corsia D.",
        "en": "Changed departure point: replacement buses (EV) to Felsbach leave from stop D.",
    },
}


def proposals() -> dict:
    case_a = {
        "it": [{"draftId": "announcement-it", "changes": [change(
            "reword",
            target="I viaggiatori tra Brunnwil e Felsbach utilizzano i bus sostitutivi (EV), che partono dalla corsia B.",
            text="I viaggiatori tra {serviceSegment.noTrainsBetween[0]} e {serviceSegment.noTrainsBetween[1]} utilizzano i bus sostitutivi (EV), che partono dalla corsia {replacement[0].bay}.",
        )]}],
        "en": [{"draftId": "app-en", "changes": [
            change("delete", target="Trains are expected to run again from 18:00."),
            change("catalogue", after="The duration of the restriction is not known.", sentence="next-information", gaps=[gap("time", "times.nextInformationAt")]),
        ]}],
        "de": [{"draftId": "app-de", "changes": [change(
            "catalogue",
            target="Stufenfreier Weg zur Kante D über den Lift von Gleis 3.",
            sentence="no-step-free",
            gaps=[gap("track", "track", LIFT), gap("station", "station", LIFT)],
        )]}],
    }
    case_c: dict[str, list] = {language: [] for language in LANGUAGES}
    for draft in DRAFTS["C"]:
        target = BAY_SENTENCES[draft["channel"]][draft["language"]]
        case_c[draft["language"]].append({"draftId": draft["id"], "changes": [
            change("catalogue", target=target, sentence="bay-change", gaps=BAY_CHANGE)
        ]})
    return {"scenarios": [
        {"id": "A", "case": "A", "target": "drafts", "version": 4, "answers": {k: {"drafts": v} for k, v in case_a.items()}},
        {"id": "C-v7", "case": "C", "target": "drafts", "version": 7, "answers": {k: {"drafts": v} for k, v in case_c.items()}},
    ]}


def gap_value(facts: dict, g: dict) -> str:
    if g["situation"]:
        return RELATED[g["path"]]
    return str(resolve(facts, g["path"]))


def apply(draft: dict, text: str, changes: list[dict], facts: dict) -> str:
    size = CHANNELS[draft["channel"]]["size"]
    for c in changes:
        if c["kind"] == "delete":
            assert text.count(c["target"]) == 1
            text = text.replace(" " + c["target"], "", 1) if " " + c["target"] in text else text.replace(c["target"] + " ", "", 1)
            continue
        if c["kind"] == "reword":
            new = re.sub(r"\{([^}]+)\}", lambda m: str(resolve(facts, m.group(1))), c["text"])
        else:
            values = {g["gap"]: gap_value(facts, g) for g in c["gaps"]}
            new = fill(sized(c["sentenceId"], draft["language"], size), values)
        if c["target"]:
            assert text.count(c["target"]) == 1, c["target"]
            text = text.replace(c["target"], new, 1)
        else:
            assert text.count(c["after"]) == 1, c["after"]
            text = text.replace(c["after"], c["after"] + " " + new, 1)
    return text


def check_proposals(proposed: dict) -> dict:
    """Apply each proposal, assert its properties, return the results."""
    expected = {
        "A": read(EXPECTED / "case-a.json")["proposals"],
        "C-v7": read(EXPECTED / "case-c.json")["afterVersion7"]["proposals"],
    }
    applied = []
    for scenario in proposed["scenarios"]:
        facts = VERSIONS[scenario["version"]]
        drafts = {d["id"]: d for d in DRAFTS[scenario["case"]]}
        seen = set()
        texts = {}
        for answer in scenario["answers"].values():
            for item in answer["drafts"]:
                draft = drafts[item["draftId"]]
                result = apply(draft, draft["text"], item["changes"], facts)
                want = expected[scenario["id"]][draft["id"]]
                assert [c["kind"] for c in item["changes"]] == want["changeKinds"], draft["id"]
                assert all(s in result for s in want.get("contains", [])), (draft["id"], result)
                assert not any(s in result for s in want.get("excludes", [])), (draft["id"], result)
                within_limit(draft, result)
                seen.add(draft["id"])
                texts[draft["id"]] = result
        assert seen == set(expected[scenario["id"]]), scenario["id"]
        order = [d["id"] for d in DRAFTS[scenario["case"]] if d["id"] in texts]
        applied.append({
            "id": scenario["id"],
            "case": scenario["case"],
            "version": scenario["version"],
            "drafts": {draft_id: texts[draft_id] for draft_id in order},
        })
    return {"scenarios": applied}


def within_limit(draft: dict, text: str) -> None:
    limit = CHANNELS[draft["channel"]]["maxChars"]
    assert len(text) <= limit, (draft["id"], len(text), limit, text)


def check_lengths(templates: dict) -> None:
    for case, drafts in DRAFTS.items():
        for draft in drafts:
            within_limit(draft, draft["text"])
            for (template_case, _), texts in templates.items():
                if template_case == case:
                    within_limit(draft, texts[draft["id"]])
    cases = read(RUNTIME / "cases.json")["cases"]
    for case in cases:
        drafts = {d["id"]: d for d in DRAFTS[case["drafts"]]}
        for edit in case["presetEdits"]:
            within_limit(drafts[edit["draftId"]], edit["text"])


def outputs() -> dict[Path, str]:
    built = template()
    templates = {(s["case"], s["version"]): s["drafts"] for s in built["snapshots"]}
    check_lengths(templates)
    check = checks(templates)
    proposed = proposals()
    applied = check_proposals(proposed)
    return {
        EXPECTED / "template.json": dump(built),
        EXPECTED / "proposed.json": dump(applied),
        RESPONSES / "checks.json": dump(check),
        RESPONSES / "proposals.json": dump(proposed),
        RUNTIME / "fixed" / "B-prime-fr.json": dump(broken_citation(check)),
    }


def main() -> int:
    stale = []
    for path, text in outputs().items():
        if "--check" in sys.argv:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(path.relative_to(HERE.parent).as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if stale:
        print("Stale, run build.py:", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
