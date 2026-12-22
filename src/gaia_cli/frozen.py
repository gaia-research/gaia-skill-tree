"""The one definition of a *frozen* named skill.

Founder ruling 2026-10-30 (EPIC #2189, ``CAMPAIGN.md`` r4-frozen-def): a skill
is frozen when it was frozen itself, or when it belongs to a frozen suite
("suites whose upstream is frozen — gaia dev freeze any node").

A skill is **self-frozen** when any of these hold:

- ``frozen: true`` or a ``frozenAt`` stamp in its frontmatter;
- it carries an ``upstream_deprecated`` timeline event (what ``gaia dev freeze``
  writes) **and** it is not an active suite capstone. A suite capstone that only
  logged a component removal (``gaia dev build``) has the same event with
  "(not frozen)" in its details and keeps ``installable`` unset, so it is not
  frozen. A capstone frozen with ``gaia dev freeze`` gets ``installable: false``.

A skill is **frozen** when it is self-frozen, or when a frozen suite contains it
(it is listed in a frozen capstone's ``suiteComponents``, or its ``suiteRef``
names a frozen capstone), applied transitively through nested suites.

Frozen skills keep their **locked** Trust Magnitude and grade: the values cached
in their frontmatter (``trustMagnitude`` / ``overallTrustGrade``) when they were
frozen. Nothing writes to a frozen file afterwards, so the cache is the lock.
Every batch tool that skips frozen skills must call :func:`frozenIds` or
:func:`isFrozen` rather than restating this rule.
"""

from __future__ import annotations

import math
from typing import Iterable, Mapping, Optional


_VALID_GRADES = frozenset({"S", "A", "B", "C", "ungraded"})


def hasUpstreamDeprecated(meta: dict) -> bool:
    """Whether a timeline records the upstream deprecation lifecycle event."""
    timeline = meta.get("timeline")
    if not isinstance(timeline, list):
        return False
    return any(isinstance(e, dict) and e.get("action") == "upstream_deprecated" for e in timeline)


def isSelfFrozen(meta: dict) -> bool:
    """True when ``meta`` was frozen itself (see module docstring)."""
    if not isinstance(meta, dict):
        return False
    if meta.get("frozen") is True or meta.get("frozenAt"):
        return True
    if not hasUpstreamDeprecated(meta):
        return False
    activeCapstone = bool(meta.get("suiteComponents")) and meta.get("installable") is not False
    return not activeCapstone


def frozenIds(
    metas: Iterable[dict], *, extraComponents: Optional[Mapping[str, Iterable[str]]] = None,
) -> set[str]:
    """Resolve frozen closure; optional manifest edges never change self-freeze detection."""
    byId: dict[str, dict] = {}
    for meta in metas:
        if isinstance(meta, dict) and meta.get("id"):
            byId[meta["id"]] = meta
    frozen = {sid for sid, meta in byId.items() if isSelfFrozen(meta)}
    extra = {sid: tuple(components) for sid, components in (extraComponents or {}).items()}

    def edges(sid: str) -> tuple:
        stored = byId[sid].get("suiteComponents") or () if sid in byId else ()
        return (*stored, *extra.get(sid, ()))

    def reached(start: str) -> set[str]:
        # Walk stored and manifest edges, passing through ids with no named record.
        seen: set[str] = set()
        stack = list(edges(start))
        while stack:
            component = stack.pop()
            if not isinstance(component, str) or component in seen or component == start:
                continue
            seen.add(component)
            if component not in byId:
                stack.extend(edges(component))
        return seen

    changed = True
    while changed:
        changed = False
        for sid, meta in byId.items():
            if sid in frozen:
                continue
            if meta.get("suiteRef") in frozen:
                frozen.add(sid)
                changed = True
        for sid in list(frozen):
            for component in reached(sid):
                if component in byId and component not in frozen:
                    frozen.add(component)
                    changed = True
    return frozen


class FrozenCustodyError(ValueError):
    """A suite manifest cannot be read, so which skills are frozen cannot be proven."""

    fix = (
        "Restore the file from git (`git restore <path>`) or repair its JSON, then rerun. "
        "A suite manifest may be the only record that a member is frozen."
    )


def manifestCustodyEdges(registryPath) -> dict[str, set[str]]:
    """Parent-to-child edges the suite manifests under ``registry/suites/`` declare.

    A manifest owner (its path, ``id`` and ``capstone``) holds every id it lists:
    standalones, components, nested fusions and their members; a nested fusion
    holds its members. These edges let frozen custody reach a member that only a
    manifest names (no ``suiteComponents`` or ``suiteRef`` on a named record yet).
    Edges only ever add frozen ids, so a manifest that cannot be read, or whose
    ``id``, ``capstone`` or membership is malformed, raises :class:`FrozenCustodyError`: dropping its edges
    would report a frozen member as unfrozen.
    """
    import json
    from pathlib import Path

    from gaia_cli.registry import registry_dir

    def ids(value) -> set[str]:
        if value is None:
            return set()
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError("membership is not a list of skill ids")
        return set(value)

    edges: dict[str, set[str]] = {}
    suitesDir = Path(registry_dir(registryPath)) / "suites"
    if not suitesDir.is_dir():
        return edges
    unreadable = []
    for manifest in sorted(suitesDir.rglob("*.json")):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("manifest is not a JSON object")
            owners = {manifest.relative_to(suitesDir).with_suffix("").as_posix()}
            declared = [data.get("id"), *([data["capstone"]] if "capstone" in data else [])]
            if not all(isinstance(value, str) and value for value in declared):
                raise ValueError("id or capstone is not a skill id")
            owners |= set(declared)
            listed = ids(data.get("standalones")) | ids(data.get("components"))
            groups = data.get("suites", [])
            if not isinstance(groups, list) or not all(isinstance(group, dict) for group in groups):
                raise ValueError("suites is not a list of objects")
            for group in groups:
                members = ids(group.get("members"))
                listed |= members
                fusion = group.get("fusion")
                if isinstance(fusion, str):
                    listed.add(fusion)
                    edges.setdefault(fusion, set()).update(members)
                elif fusion is not None:
                    raise ValueError("fusion is not a skill id")
        except (OSError, ValueError) as error:
            unreadable.append(f"{manifest} ({type(error).__name__})")
            continue
        for owner in owners:
            edges.setdefault(owner, set()).update(listed - {owner})
    if unreadable:
        raise FrozenCustodyError(
            f"Frozen custody cannot be checked: {len(unreadable)} suite manifest(s) "
            f"could not be read: {'; '.join(unreadable)}."
        )
    return edges


def registryFrozenIds(metas: Iterable[dict], registryPath=None) -> set[str]:
    """:func:`frozenIds` with the registry's manifest custody edges (S1-F2).

    The one frozen set for every consumer that reads a registry: mutation
    preflights (including ``gaia dev freeze``), Origin derivation, the scoring
    projections, ``trust_appraise`` and the TM consistency gate. With no
    ``registryPath`` it is exactly :func:`frozenIds`. Manifest edges only add
    custody, so the result is always a superset of ``frozenIds(metas)``.
    """
    edges = manifestCustodyEdges(registryPath) if registryPath is not None else None
    return frozenIds(metas, extraComponents=edges)


def isFrozen(meta: dict, allMetas: Optional[Iterable[dict]] = None) -> bool:
    """True when ``meta`` is frozen. Pass ``allMetas`` to resolve suite inheritance."""
    if isSelfFrozen(meta):
        return True
    if allMetas is None:
        return False
    return meta.get("id") in frozenIds(list(allMetas) + [meta])


def frozenLock(meta: dict) -> Optional[tuple[float, str]]:
    """Return a valid locked ``(trustMagnitude, grade)``, else ``None``.

    Frozen records never fall back to live computation. A lock must contain a
    finite numeric TM >= 0 (not a bool or a string) and one canonical Overall Trust Grade. Call
    :func:`requireFrozenLocks` at a read or write boundary to fail closed with
    the affected ids rather than silently changing historical standing.
    """
    tm = meta.get("trustMagnitude")
    grade = meta.get("overallTrustGrade")
    # A lock is a real number: bool (float(True) == 1.0), strings and other types
    # are malformed, never coerced into a standing.
    if isinstance(tm, bool) or not isinstance(tm, (int, float)) or grade not in _VALID_GRADES:
        return None
    value = float(tm)
    # The schema's trustMagnitude minimum is 0: a negative lock is malformed.
    return (value, grade) if math.isfinite(value) and value >= 0 else None


def missingFrozenLocks(metas: Iterable[dict], frozen: Optional[set[str]] = None) -> list[str]:
    """Return frozen ids lacking a valid historical TM/grade lock."""
    values = [meta for meta in metas if isinstance(meta, dict) and meta.get("id")]
    frozen_ids = frozen if frozen is not None else frozenIds(values)
    return sorted(
        meta["id"] for meta in values
        if meta.get("id") in frozen_ids and frozenLock(meta) is None
    )


def requireFrozenLocks(metas: Iterable[dict], frozen: Optional[set[str]] = None) -> None:
    """Fail closed when a frozen record has no valid historical lock."""
    missing = missingFrozenLocks(metas, frozen)
    if missing:
        raise ValueError(
            "Frozen skill(s) lack a valid trustMagnitude/overallTrustGrade lock: "
            + ", ".join(missing)
            + ". Preserve their bytes and repair through an explicitly authorized historical-lock workflow."
        )
