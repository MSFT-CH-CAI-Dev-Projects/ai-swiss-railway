"""Step 3: the diff between two versions, metadata apart from content."""

from typing import Any

from pydantic import Field

from ..shared import Contract
from .fixtures import ELEMENTS, LANGUAGES
from .rules import Version


class FieldChange(Contract):
    path: str
    before: Any = Field(alias="from")
    after: Any = Field(alias="to")


class TextChange(Contract):
    path: str
    languages: list[str]


class VersionDiff(Contract):
    start: int = Field(alias="from")
    end: int = Field(alias="to")
    metadata: list[FieldChange]
    content: list[FieldChange | TextChange]


def _walk(path: str, before: Any, after: Any) -> list[FieldChange]:
    """Objects field by field, lists of objects entry by entry, values whole."""
    if isinstance(before, dict) and isinstance(after, dict):
        return [
            change
            for key in after
            for change in _walk(
                f"{path}.{key}" if path else key, before[key], after[key]
            )
        ]
    lists = isinstance(before, list) and isinstance(after, list)
    if lists and any(isinstance(v, dict) for v in before + after):
        changes = []
        for index in range(max(len(before), len(after))):
            old = before[index] if index < len(before) else None
            new = after[index] if index < len(after) else None
            changes += _walk(f"{path}[{index}]", old, new)
        return changes
    if before == after:
        return []
    return [FieldChange(path=path, before=before, after=after)]


def diff(before: Version, after: Version) -> VersionDiff:
    metadata = [
        FieldChange(
            path=key, before=getattr(before.meta, attr), after=getattr(after.meta, attr)
        )
        for key, attr in (
            ("version", "version"),
            ("versionedAt", "versioned_at"),
            ("package", "package"),
        )
        if getattr(before.meta, attr) != getattr(after.meta, attr)
    ]
    old, new = before.facts(), after.facts()
    del old["meta"], new["meta"]
    content: list[FieldChange | TextChange] = list(_walk("", old, new))
    for element in ELEMENTS:
        languages = [
            lang
            for lang in LANGUAGES
            if before.texts.get(element, {}).get(lang)
            != after.texts.get(element, {}).get(lang)
        ]
        if languages:
            content.append(TextChange(path=f"texts.{element}", languages=languages))
    return VersionDiff(
        start=before.meta.version,
        end=after.meta.version,
        metadata=metadata,
        content=content,
    )
