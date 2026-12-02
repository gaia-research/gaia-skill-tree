"""Old named-skill ids that now resolve to a current record (review N1/N2, HOLD-037/HOLD-049).

`gaia dev rename` logs a `rename` event on the renamed record ("Renamed named skill from <old>
to <new>", or "Renamed from <old> to <new>" for older events). Each event names an id the
record was once known by. The alias map points every such id at the record that carries the
event, i.e. at its current id, so a chain of renames (a -> b -> c) maps both a and b to c.

Records that are frozen, or that hold history under an old id (challenge reviews, published
links), are never edited: readers join through this map instead.

An old id is dropped from the map when it is a live id or when two records claim it
(ambiguous). A live id that is also a rename source is *reused*: a later, unrelated record took
it. Records filed under a reused id (challenge reviews) may concern either record, so readers
attach them to neither (`reusedIds`). The map is derived only from canonical timelines, so it is
deterministic and never set by hand.
"""
from __future__ import annotations

import re
from typing import Iterable, Mapping

IDTOKEN = r"[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9][A-Za-z0-9_-]*"
RENAMEDETAILS = re.compile(r"^Renamed (?:named skill )?from (" + IDTOKEN + r") to (" + IDTOKEN + r")(?![A-Za-z0-9_/-])")


def renamedFrom(event: Mapping) -> str | None:
    """The old id a `rename` timeline event names, or None."""
    if not isinstance(event, Mapping) or event.get("action") != "rename":
        return None
    match = RENAMEDETAILS.match(str(event.get("details") or ""))
    return match.group(1) if match else None


def buildAliases(entries: Iterable[Mapping]) -> dict[str, str]:
    """`{oldId: currentId}` from the rename events on named records. Sorted, deterministic."""
    records = [entry for entry in entries if isinstance(entry, Mapping) and isinstance(entry.get("id"), str)]
    live = {entry["id"] for entry in records}
    claims: dict[str, set[str]] = {}
    for entry in records:
        for event in entry.get("timeline") or []:
            old = renamedFrom(event)
            if old and old != entry["id"]:
                claims.setdefault(old, set()).add(entry["id"])
    return {old: next(iter(owners)) for old, owners in sorted(claims.items())
            if old not in live and len(owners) == 1}


def reusedIds(entries: Iterable[Mapping]) -> list[str]:
    """Live ids that another record's rename events name as its former id. Sorted."""
    records = [entry for entry in entries if isinstance(entry, Mapping) and isinstance(entry.get("id"), str)]
    live = {entry["id"] for entry in records}
    reused = set()
    for entry in records:
        for event in entry.get("timeline") or []:
            old = renamedFrom(event)
            if old and old != entry["id"] and old in live:
                reused.add(old)
    return sorted(reused)


def resolveId(skillId: str, aliases: Mapping[str, str]) -> str:
    """The current id for `skillId` (itself when it is not an alias)."""
    return aliases.get(skillId, skillId)
