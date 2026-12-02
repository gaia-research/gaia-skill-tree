"""Suite membership: the union of the three sources that name a capstone's components.

A capstone's components are named in three places, which can disagree:

- the capstone's own ``suiteComponents``;
- its suite manifest under ``registry/suites/`` (members, nested capstones and standalones);
- the records whose ``suiteRef`` points at it.

The union of all three is the membership. ``gaia dev lineage`` writes a declared
repository lineage to every member of that union, and the Trust Magnitude
engine reads the same union to decide which records sit under the 49.9 TM
suite-component cap, so the two can never disagree about who is a component
(#2601 L4). A capstone whose own ``suiteRef`` is its id refers to itself; it is
never its own component (#2601 L5).

Every function here is pure except :func:`suiteManifests`, which reads the
manifests from disk.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional


def manifestMembers(data: dict) -> set:
    """Every named id a suite manifest lists: standalones, nested suite capstones and their members."""
    members = set()
    for entry in list(data.get("standalones") or []) + list(data.get("suites") or []):
        if isinstance(entry, str):
            members.add(entry)
        elif isinstance(entry, dict):
            if isinstance(entry.get("fusion"), str):
                members.add(entry["fusion"])
            members.update(m for m in entry.get("members") or [] if isinstance(m, str))
    return members


def suiteManifests(registryPath) -> dict:
    """Map each manifest capstone to the ids its manifest lists (itself excluded)."""
    from gaia_cli.registry import registry_dir

    found = {}
    suitesDir = Path(registry_dir(registryPath), "suites")
    if not suitesDir.is_dir():
        return found
    for manifest in sorted(suitesDir.rglob("*.json")):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        capstone = data.get("capstone") or data.get("id")
        if isinstance(capstone, str):
            # Some manifests list their own capstone among standalones; that is not membership.
            found[capstone] = manifestMembers(data) - {capstone}
    return found


def suiteSources(
    capstoneId: str,
    capstoneRecord: Optional[Mapping[str, Any]],
    manifests: Mapping[str, Iterable[str]],
    records: Iterable[Mapping[str, Any]],
):
    """The three sources that name ``capstoneId``'s components, and their union.

    Returns ``(declared, manifest, referencing, union)``: the capstone's own
    ``suiteComponents``, the ids its suite manifest lists (``None`` when it has
    no manifest) and the ids of ``records`` whose ``suiteRef`` points at it. The
    capstone itself is never its own component.
    """
    declared = {
        c for c in (capstoneRecord or {}).get("suiteComponents") or [] if isinstance(c, str)
    } - {capstoneId}
    listed = manifests.get(capstoneId)
    manifest = None if listed is None else set(listed) - {capstoneId}
    referencing = {
        record.get("id") for record in records
        if isinstance(record, Mapping)
        and record.get("suiteRef") == capstoneId
        and isinstance(record.get("id"), str)
        and record.get("id") != capstoneId
    }
    union = declared | (manifest or set()) | referencing
    return declared, manifest, referencing, union


def suiteCapstonesOf(
    skillId: str,
    records: Mapping[str, Mapping[str, Any]],
    manifests: Optional[Mapping[str, Iterable[str]]] = None,
    record: Optional[Mapping[str, Any]] = None,
) -> list[str]:
    """Every capstone whose :func:`suiteSources` union includes ``skillId``, sorted.

    ``records`` maps ids to records (the merged skill map). Candidates are the
    target of the record's own ``suiteRef``, every record that declares
    ``suiteComponents`` and every manifest capstone; each is tested with the
    same union the lineage verb writes to. ``record`` is the record being
    tested when it is not (or not yet) the map's copy.
    """
    manifests = manifests or {}
    own = dict(record if record is not None else records.get(skillId) or {})
    own.setdefault("id", skillId)
    candidates = {cid for cid, record in records.items()
                  if isinstance(record, Mapping) and record.get("suiteComponents")}
    candidates |= set(manifests)
    if isinstance(own.get("suiteRef"), str):
        candidates.add(own["suiteRef"])
    candidates.discard(skillId)
    found = []
    for capstoneId in sorted(candidates):
        # Only this record can reference a capstone on its own behalf; other
        # records' suiteRef values never make this record a member.
        *_sources, union = suiteSources(capstoneId, records.get(capstoneId), manifests, [own])
        if skillId in union:
            found.append(capstoneId)
    return found
