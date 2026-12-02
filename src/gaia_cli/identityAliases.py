"""Old named-skill ids that now resolve to a current record (review N1/N2, HOLD-037/HOLD-049).

`gaia dev rename` logs a `rename` event on the renamed record ("Renamed named skill from <old>
to <new>", or "Renamed from <old> to <new>" for older events). A reattribution is logged as a
`rename` event "Reattributed from <old> to <new>". A few legacy renames were logged as `note`
events "Renamed from <old> to <new>"; such a note counts only when the id it renames *to* is the
record's id or one of its former ids, so a note about another record never creates an alias.
Each event names an id the record was once known by. Every match is anchored at the start of
the details, so free text cannot create an alias. The alias map points every such id at the record that carries the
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
RENAMEDETAILS = re.compile(
    r"^(?:Renamed (?:named skill )?|Reattributed )from (" + IDTOKEN + r") to (" + IDTOKEN + r")(?![A-Za-z0-9_/-])")
NOTEDETAILS = re.compile(r"^Renamed from (" + IDTOKEN + r") to (" + IDTOKEN + r")(?![A-Za-z0-9_/-])")


def renamedFrom(event: Mapping, knownIds: Iterable[str] | None = None) -> str | None:
    """The old id a `rename` timeline event names, or None.

    A legacy `note` event ("Renamed from <old> to <new>") counts only when ``knownIds`` (the
    record's id and its former ids) contains ``<new>``; without ``knownIds`` it never counts.
    """
    if not isinstance(event, Mapping):
        return None
    details = str(event.get("details") or "")
    if event.get("action") == "rename":
        match = RENAMEDETAILS.match(details)
        return match.group(1) if match else None
    if event.get("action") == "note" and knownIds is not None:
        match = NOTEDETAILS.match(details)
        if match and match.group(2) in set(knownIds):
            return match.group(1)
    return None


def formerIds(entry: Mapping) -> set[str]:
    """Every id other than its own that ``entry``'s timeline says it was once known by."""
    sid = entry.get("id")
    timeline = [event for event in entry.get("timeline") or [] if isinstance(event, Mapping)]
    former = {old for old in map(renamedFrom, timeline) if old}
    known = former | {sid}
    former |= {old for event in timeline if (old := renamedFrom(event, known))}
    former.discard(sid)
    return former


def buildAliases(entries: Iterable[Mapping]) -> dict[str, str]:
    """`{oldId: currentId}` from the rename events on named records. Sorted, deterministic."""
    records = [entry for entry in entries if isinstance(entry, Mapping) and isinstance(entry.get("id"), str)]
    live = {entry["id"] for entry in records}
    claims: dict[str, set[str]] = {}
    for entry in records:
        for old in formerIds(entry):
            claims.setdefault(old, set()).add(entry["id"])
    return {old: next(iter(owners)) for old, owners in sorted(claims.items())
            if old not in live and len(owners) == 1}


def reusedIds(entries: Iterable[Mapping]) -> list[str]:
    """Live ids that another record's rename events name as its former id. Sorted."""
    records = [entry for entry in entries if isinstance(entry, Mapping) and isinstance(entry.get("id"), str)]
    live = {entry["id"] for entry in records}
    reused = set()
    for entry in records:
        reused |= formerIds(entry) & live
    return sorted(reused)


def resolveId(skillId: str, aliases: Mapping[str, str]) -> str:
    """The current id for `skillId` (itself when it is not an alias)."""
    return aliases.get(skillId, skillId)
