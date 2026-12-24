"""Step 11: the fixed template and the comparison by code steps alone.

The template regenerates all 12 drafts from the current fields with catalogue
sentences. `evaluation/build.py` composes the same output for the oracle, and
a test holds the two equal.
"""

from ..shared import Contract
from .fixtures import CHANNELS, LANGUAGES, Channel, Fixtures, Language
from .gate import gate
from .rules import Sources, Version, check_draft, fill, gap_values, when_matches

SIZES = {"S": "SML", "M": "ML", "L": "L"}


def sized(fx: Fixtures, sentence_id: str, language: Language, size: str) -> str:
    """The sentence in the channel's size, or the next larger one."""
    sentence = next(s for s in fx.catalogue.sentences if s.id == sentence_id)
    texts = sentence.texts[language]
    for candidate in SIZES[size]:
        if candidate in texts:
            return texts[candidate]  # type: ignore[index]
    raise KeyError(f"{sentence_id} has no {size} text in {language}.")


def _slot_sentence(fx: Fixtures, slot: str, version: Version) -> str:
    found = [
        s.id
        for s in fx.catalogue.sentences
        if s.slot == slot and when_matches(s.when, version, [])
    ]
    if len(found) != 1:
        raise ValueError(f"Slot {slot} needs exactly one applying sentence.")
    return found[0]


def _bays(fx: Fixtures, version: Version, language: Language, size: str) -> list[str]:
    """`bay-change` when an entry ends where the next starts, `bay-from` when
    an entry starts after the version was saved, otherwise `bay`."""
    values = gap_values(version, [])
    entries = version.replacement
    out, i = [], 0
    while i < len(entries):
        entry = entries[i]
        bay = {**values, "bay": entry.bay}
        after = entries[i + 1] if i + 1 < len(entries) else None
        if entry.until and after and after.start == entry.until:
            bay |= {"change": after.start, "nextBay": after.bay}
            out.append(fill(sized(fx, "bay-change", language, size), bay))
            i += 2
            continue
        if entry.start > version.clock:
            bay["from"] = entry.start
            out.append(fill(sized(fx, "bay-from", language, size), bay))
        else:
            out.append(fill(sized(fx, "bay", language, size), bay))
        i += 1
    return out


def template_text(
    fx: Fixtures, channel: Channel, language: Language, version: Version
) -> str:
    values = gap_values(version, [])
    parts: list[str] = []
    for slot in channel.template:
        if slot == "bays":
            parts += _bays(fx, version, language, channel.size)
        elif slot == "nextInformation":
            if version.times.next_information_at:
                text = sized(fx, "next-information", language, channel.size)
                parts.append(fill(text, values))
        elif slot == "information":
            parts.append(fill(sized(fx, "no-trains", language, channel.size), values))
        else:
            sentence = _slot_sentence(fx, slot, version)
            parts.append(fill(sized(fx, sentence, language, channel.size), values))
    if channel.template[0] == "title":
        return parts[0] + "\n" + " ".join(parts[1:])
    return " ".join(parts)


def template_drafts(fx: Fixtures, version: Version) -> dict[str, str]:
    """All 12 drafts, in channel and language order."""
    channels = {c.id: c for c in fx.channels.channels}
    return {
        f"{c}-{lang}": template_text(fx, channels[c], lang, version)
        for c in CHANNELS
        for lang in LANGUAGES
    }


class RegenerationCounts(Contract):
    """Code steps 3, 4, 6 and 10 on the existing drafts and the template."""

    existing_issues: int
    template_issues: int
    avoided_by_regeneration: int
    existing_gate_blocks: int
    template_gate_blocks: int
    existing_handovers: int
    template_handovers: int


def regeneration_alone(
    fx: Fixtures,
    sources: Sources,
    existing: dict[str, str],
    template: dict[str, str],
) -> RegenerationCounts:
    """Counts per draft; the gate runs on candidate texts as if approved, so a
    draft counts as blocked only for a gate rule."""
    channels = {c.id: c for c in fx.channels.channels}

    def checks(texts: dict[str, str]) -> dict[str, tuple[bool, bool, bool]]:
        out = {}
        for draft_id, text in texts.items():
            channel, language = draft_id.split("-")
            check = check_draft(fx, sources, channels[channel], language, text)  # type: ignore[arg-type]
            result = gate(fx, sources, draft_id, text, "template")
            out[draft_id] = (
                check.has_issues,
                result.blocked,
                check.state == "handover",
            )
        return out

    old, new = checks(existing), checks(template)
    return RegenerationCounts(
        existing_issues=sum(v[0] for v in old.values()),
        template_issues=sum(v[0] for v in new.values()),
        avoided_by_regeneration=sum(old[d][0] and not new[d][0] for d in old),
        existing_gate_blocks=sum(v[1] for v in old.values()),
        template_gate_blocks=sum(v[1] for v in new.values()),
        existing_handovers=sum(v[2] for v in old.values()),
        template_handovers=sum(v[2] for v in new.values()),
    )
