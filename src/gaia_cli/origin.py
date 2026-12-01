"""Origin is automatic: the highest-merit named implementation in each bucket.

The rule (META §4.1, including #2527 HOLD-086), computed at build time and
never stored by hand:

1. **Eligibility.** An implementation competes in its ``genericSkillRef``
   bucket only with ``status: named`` and a published level of at least 2★.
   Awakened records and records published at 1★ or below cannot hold Origin.
   A **support skill** (``supportSkill: true``, #2527 HOLD-047) never holds
   Origin either; it keeps its stored rank and simply drops out of the pool.
2. **Merit.** Contenders are ordered by ``(published level, Trust Magnitude)``,
   both descending. The published level is the stored level capped by the
   grade ceiling (S→6★, A→4★, B→3★, C→2★, ungraded→1★), exactly as the named
   index publishes it. A frozen contender is exempt from the ceiling and
   competes at its stored level (founder, 2026-11-03: frozen skills keep their
   stars; only the computed score may move). TM is compared at the published
   stamp precision (two decimals, ``STAMP_TM_DECIMALS``, the same rounding the
   stored stamps and the public named index use), through the one shared
   :func:`meritKey`. This is the merit order META §4.1 already used ("highest-rated named skill, ties
   broken by … Trust Score") and the one ``run_meta_sweep.py`` audited.
3. **Frozen contenders** compete with their locked TM and grade
   (:mod:`gaia_cli.frozen`) and can beat live ones if otherwise eligible.
4. **Ties.** Every contender that shares the top merit key holds Origin
   (founder, 2026-10-30: "origin ties mean two are origin. Very rare edge case
   since tm is a real number."). There is no incumbent rule: a bucket has an
   Origin if and only if it has at least one eligible contender.

``origin`` in frontmatter is historical, non-authoritative attribution, never
an input to current standing. Builds derive the public projection without
rewriting it. ``gaia dev update-named --origin`` refuses manual assignment.
"""

from __future__ import annotations

from typing import Iterable, Optional

from gaia_cli.redaction import level_num

GRADE_MAX_STARS = {"S": 6, "A": 4, "B": 3, "C": 2, "ungraded": 1}


def publishedLevelNumber(level, grade: Optional[str], frozen: bool = False) -> int:
    """Stored level capped by the Trust Grade ceiling (the level the index publishes).

    A ``frozen`` skill is exempt from the ceiling and publishes its stored level,
    exactly as ``clampLevelToGrade(..., frozen=True)`` does for display.
    """
    if frozen:
        return level_num(level)
    return min(level_num(level), GRADE_MAX_STARS.get(grade or "ungraded", 1))


# Origin merit compares Trust Magnitude at the PUBLISHED STAMP precision: the two
# decimals every stored stamp and the public named index carry (the generator rounds
# the live recomputation to this before publishing). One shared rounding, applied in
# ``meritKey``, is what every Origin consumer goes through (the live derivation, the
# index generator, the ledger and the leaderboard), so a pair that tie at the stamp
# tie everywhere: 50.001 vs 50.002 is a tie, 50.00 vs 50.01 is a single winner. It
# also absorbs float noise from the 49.9 suite cap, whose scaled rows can sum to
# 49.89999999999999 for one contender and exactly 49.9 for another.
STAMP_TM_DECIMALS = 2


def meritKey(levelNumber: int, tm: float) -> tuple[int, float]:
    """Merit order: published level, then Trust Magnitude at stamp precision."""
    return (int(levelNumber), round(float(tm or 0.0), STAMP_TM_DECIMALS))


def isSupportSkill(entry) -> bool:
    """True when a record carries the support-skill mark (``supportSkill: true``)."""
    return isinstance(entry, dict) and entry.get("supportSkill") is True


def isOriginEligible(status: str, publishedLevel, supportSkill: bool = False) -> bool:
    """Only non-support named implementations at a published 2★+ can hold Origin."""
    return status == "named" and not supportSkill and level_num(publishedLevel) >= 2


def deriveBucketOrigins(contenders: Iterable[dict]) -> frozenset[str]:
    """Return every eligible id tied at the top merit key (or none if vacant).

    Each candidate provides ``id``, its published ``levelNumber``, ``tm`` and
    optionally ``status`` (defaults to ``named`` for preselected named records)
    and ``supportSkill`` (support skills never hold Origin).
    """
    pool = [c for c in contenders if c.get("id")
            and isOriginEligible(c.get("status", "named"), c.get("levelNumber"), isSupportSkill(c))]
    if not pool:
        return frozenset()
    keyed = [(meritKey(c.get("levelNumber", 0), c.get("tm", 0.0)), c["id"]) for c in pool]
    best = max(key for key, _ in keyed)
    return frozenset(sid for key, sid in keyed if key == best)


def deriveOrigins(buckets: dict[str, list[dict]]) -> dict[str, frozenset[str]]:
    """Map every bucket to its derived holders. ``buckets`` holds contender dicts."""
    return {ref: deriveBucketOrigins(entries) for ref, entries in buckets.items()}


# ---------------------------------------------------------------------------
# Registry-level derivation (CLI gates, leaderboard, audits)
# ---------------------------------------------------------------------------

def publicOriginStandings(buckets: dict, awaiting: Iterable[dict] = ()) -> dict[str, list[dict]]:
    """Publish eligible holders from a completed named index, not legacy flags.

    ``awaiting`` is accepted for existing projection callers but is ignored:
    awaiting-classification entries cannot have a public Origin standing.
    """
    result: dict[str, list[dict]] = {}
    for ref in sorted(r for r in buckets if r and r != "__unknown__"):
        for entry in sorted(buckets[ref], key=lambda e: e.get("id") or ""):
            sid = entry.get("id")
            status = entry.get("status", "named")
            if (not sid or not entry.get("origin")
                    or not isOriginEligible(status, entry.get("level"), isSupportSkill(entry))):
                continue
            holder = {"origin": True, "level": entry["level"], "status": status, "redacted": False,
                      "id": sid, "contributor": entry.get("contributor") or sid.split("/", 1)[0]}
            result.setdefault(ref, []).append(holder)
    return result


def _isContender(entry) -> bool:
    """Select named records before their published level or override is evaluated."""
    return (
        isinstance(entry, dict)
        and bool(entry.get("genericSkillRef"))
        and bool(entry.get("contributor"))
        and entry.get("status", "named") == "named"
    )


def awakenedRecords(registryPath=".") -> dict[str, dict]:
    """Awakened named-skill records, which ``buildMergedSkillMap`` leaves out.

    Keep them for frozen-suite membership and lock validation, not for Origin
    eligibility or Trust Magnitude inheritance.
    """
    from pathlib import Path

    from gaia_cli.frontmatter import load_yaml_simple, split_frontmatter
    from gaia_cli.registry import named_skills_dir

    out: dict[str, dict] = {}
    namedDir = Path(named_skills_dir(registryPath))
    if not namedDir.exists():
        return out
    for mdFile in namedDir.rglob("*.md"):
        try:
            _f, fmText, _b = split_frontmatter(mdFile.read_text(encoding="utf-8"))
            fm = load_yaml_simple(fmText)
        except (OSError, ValueError):
            continue
        if isinstance(fm, dict) and fm.get("status") == "awakened" and fm.get("id"):
            out[fm["id"]] = fm
    return out


def contenderPool(registryPath, mergedMap: dict) -> dict:
    """``mergedMap`` plus awakened records for complete frozen-state context."""
    return {**awakenedRecords(registryPath), **(mergedMap or {})}


def contenderMerit(entry: dict, mergedMap: dict, frozen: set[str], level=None) -> tuple[int, float]:
    """Return ``(published level, TM)`` for one contender, honouring the frozen lock."""
    from gaia_cli.frozen import frozenLock

    isFrozen = entry.get("id") in frozen
    lock = frozenLock(entry) if isFrozen else None
    if lock is not None:
        tm, grade = lock
    else:
        from gaia_cli.trustMagnitude import computeOverallTrustGradeFromSkill, computeTrustMagnitude

        tm = float(computeTrustMagnitude(entry, mergedMap))
        grade = computeOverallTrustGradeFromSkill(entry, mergedMap) or "ungraded"
    return publishedLevelNumber(level if level is not None else entry.get("level"), grade, frozen=isFrozen), tm


def _trustMap(pool: dict) -> dict:
    """The Trust Magnitude map: the pool without awakened records (as buildMergedSkillMap)."""
    return {k: v for k, v in (pool or {}).items() if not (isinstance(v, dict) and v.get("status") == "awakened")}


def bucketContenders(bucketRef: str, pool: dict) -> list[dict]:
    return [e for e in (pool or {}).values() if _isContender(e) and e.get("genericSkillRef") == bucketRef]


def _frozenIn(pool: dict) -> set[str]:
    from gaia_cli.frozen import frozenIds, requireFrozenLocks

    values = [
        e for e in (pool or {}).values()
        if _isContender(e) or (isinstance(e, dict) and e.get("contributor"))
    ]
    frozen = frozenIds(values)
    requireFrozenLocks(values, frozen)
    return frozen


def bucketHolders(bucketRef: str, pool: dict, overrides: Optional[dict] = None,
                  frozen: Optional[set[str]] = None) -> frozenset[str]:
    """Derive the Origin holder(s) of ``bucketRef`` from a contender pool.

    ``pool`` includes the merged registry and preferably full frozen-state
    context (:func:`contenderPool`). ``overrides`` maps an id to a hypothetical
    level without changing the candidate's classification.
    """
    overrides = overrides or {}
    frozen = _frozenIn(pool) if frozen is None else frozen
    tmMap = _trustMap(pool)
    contenders = []
    for entry in bucketContenders(bucketRef, pool):
        levelNumber, tm = contenderMerit(entry, tmMap, frozen, overrides.get(entry.get("id")))
        contenders.append({"id": entry["id"], "levelNumber": levelNumber, "tm": tm,
                           "supportSkill": isSupportSkill(entry)})
    return deriveBucketOrigins(contenders)


def holdsBucketOrigin(named: dict, pool: Optional[dict] = None, level=None) -> bool:
    """True when ``named`` is (or, at ``level``, would be) its bucket's Origin.

    With no ``pool`` the skill is judged as the only contender in its bucket.
    """
    ref = named.get("genericSkillRef")
    sid = named.get("id")
    if not ref or not sid:
        return False
    pool = dict(pool or {})
    pool[sid] = {**pool.get(sid, {}), **named}
    overrides = {sid: level} if level is not None else None
    return sid in bucketHolders(ref, pool, overrides)


def contributorHoldsOriginIn(contributor: Optional[str], nodeIds, pool: dict) -> bool:
    """True when ``contributor`` holds the derived Origin on >=1 of ``nodeIds``.

    A named id (``owner/slug``) counts when it belongs to ``contributor`` and is
    its bucket's Origin. A generic id counts when one of the bucket's Origins
    belongs to ``contributor``. Used by the Suite 5★ Ultimate gate (META §4.2).
    """
    if not contributor or not nodeIds or not pool:
        return False
    frozen = _frozenIn(pool)
    for nodeId in nodeIds:
        node = pool.get(nodeId) or {}
        if _isContender(node):
            if node.get("contributor") == contributor and nodeId in bucketHolders(node["genericSkillRef"], pool, frozen=frozen):
                return True
            continue
        if any((pool.get(h) or {}).get("contributor") == contributor for h in bucketHolders(nodeId, pool, frozen=frozen)):
            return True
    return False


def contributorComponentContenders(contributor: Optional[str], nodeIds, pool: dict) -> list[dict]:
    """The proposer's named records that :func:`contributorHoldsOriginIn` checks.

    A named id counts when it belongs to ``contributor``; a generic id
    contributes ``contributor``'s named implementations of that bucket. Support
    skills are kept in the result so a caller can explain why they never count.
    """
    if not contributor or not nodeIds or not pool:
        return []
    found: dict[str, dict] = {}
    for nodeId in nodeIds:
        node = pool.get(nodeId) or {}
        if _isContender(node):
            if node.get("contributor") == contributor:
                found[nodeId] = node
            continue
        for entry in bucketContenders(nodeId, pool):
            if entry.get("contributor") == contributor:
                found[entry["id"]] = entry
    return list(found.values())


def registryOrigins(pool: dict) -> dict[str, frozenset[str]]:
    """Derive every bucket's holder(s) from a contender pool (see :func:`contenderPool`)."""
    frozen = _frozenIn(pool)
    refs = sorted({e["genericSkillRef"] for e in (pool or {}).values() if _isContender(e)})
    return {ref: bucketHolders(ref, pool, frozen=frozen) for ref in refs}
