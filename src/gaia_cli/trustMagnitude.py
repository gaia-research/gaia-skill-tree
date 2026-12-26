"""G7 Trust Magnitude — per-evidence artifact scores, skill aggregate, apex gate.

Implements the G7 Trust Taxonomy RFC (founder/handovers/G7_TRUST_TAXONOMY_RFC.md)
plus the 2026-06-17 amendments (G7_HANDOVER_DELTA_2026-06-17.md):

- Ten evidence-type magnitude formulas with weights, caps, freshness, and
  per-type plateaus (RFC §2).
- Trust Magnitude aggregate: TM = sum(artifact_score_i) x set_bonus (RFC §3).
- Overall Trust Grade with diversity gate (RFC §4).
- Six-active-predicate apex gate (delta §B). Two predicates feature-flagged OFF
  return None (cross-org verifier, system-wide cap).
- Anti-auto-mint (RFC §10.14): only fusion-recipe rows are auto-derivable; every
  other evidence type must be physically present in the skill's evidence array.
- Rank-floor sanity rule support (RFC §4.3): exposed via promotion._passes_rank_floor.

All public symbols use camelCase / PascalCase per workspace rule (no underscores
in NEW symbols). Schema fields read defensively so the module functions before
I1's schema fields land in registry/named/ markdown frontmatter.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import math
from typing import Any, Optional


from gaia_cli import structuralGraph
from gaia_cli.benchmarkCatalog import benchmarkFinalMagnitude, isBenchmarkScoringEligible
from gaia_cli.evidence import EVIDENCE_TYPE_ALIASES, canonicalSourceUrl, inherited_evidence

# ---------------------------------------------------------------------------
# Constants - RFC §2 master table
# ---------------------------------------------------------------------------

# Grade thresholds for Overall Trust Grade (RFC §4)
GRADE_S_FLOOR = 250.0
GRADE_A_FLOOR = 100.0
GRADE_B_FLOOR = 50.0
GRADE_C_FLOOR = 20.0

# Per-type weights (RFC §2.1)
# fusion-recipe is fixed at 0.0: Yggdrasil III treats it as structural
# provenance, not Trust Magnitude — structure is reported separately as the
# informational Fusion Score and never feeds this sum (the evidenceType ==
# "fusion-recipe" short-circuits below are defence in depth on top of this).
TYPE_WEIGHTS = {
    "fusion-recipe": 0.0,
    "github-stars-own": 1.0,
    "proxy-containment": 1.0,
    "verifier-attestation": 1.5,
    "benchmark-result": 1.4,
    "arxiv": 1.0,
    "peer-review": 1.2,
    "repo-own": 0.6,
    "self-attestation": 0.5,
    "social-signal": 1.0,
    "npm-downloads": 0.9,
    "engagement": 0.7,
}

# Per-type magnitude caps (RFC §2.1; social-signal is hard-capped per §10.7)
# Yggdrasil III recalibration (#1705): github-stars-own capped at 175.0 (below
# the 250.0 Grade S floor), ensuring adoption alone cannot satisfy Grade S.
TYPE_CAPS = {
    "github-stars-own": 175.0,
    "proxy-containment": 160.0,
    "benchmark-result": 100.0,
    "arxiv": 100.0,
    "repo-own": 60.0,
    "self-attestation": 10.0,
    "social-signal": 80.0,
    "npm-downloads": 150.0,
    "engagement": 60.0,
}

# Self-producible types that cannot anchor S alone (RFC §4 diversity gate).
# Kept public for callers that use the broader self-production distinction;
# Yggdrasil III's S gate is narrower (see INDEPENDENT_S_WITNESS_TYPES).
SELF_PRODUCIBLE_TYPES = frozenset({"fusion-recipe", "self-attestation", "repo-own"})

# Yggdrasil III: fusion is structural provenance, never Trust Magnitude.
# S additionally needs a positive, eligible independent witness from this set.
INDEPENDENT_S_WITNESS_TYPES = frozenset({
    "benchmark-result", "verifier-attestation", "peer-review",
})

# A suite component may inherit repository evidence from its suite root, but
# that shared repository baseline cannot by itself promote every component.
# Founder ruling 2026-11-08 (RFC #2148, #2283 F2): the cap sits just below the
# inclusive Grade B floor (50.0), so the inherited baseline alone grades C (2★
# ceiling). A component needs at least one more scoring row of its own to reach
# Grade B and become eligible for 3★.
SUITE_COMPONENT_REPOSITORY_CAP = 49.9

# Apex predicate thresholds (delta §B)
APEX_AGRADED_ORIGINS_MIN = 5
APEX_TENURE_DAYS_MIN = 180

# Feature flags - when False, the predicate returns None (skipped, not failed).
ENABLE_CROSS_ORG_VERIFIER = False
ENABLE_SYSTEM_WIDE_CAP = False


# ---------------------------------------------------------------------------
# v2 inheritance contract (RATIFIED 2026-06-18, workflow wf_7cbe217f-006)
# ---------------------------------------------------------------------------
# Per-evidence-type partition between layers + inherit multipliers.
# Layers: "named" (sits on a named skill markdown) or "generic"
# (sits on a generic taxonomy node and is inheritable by named children).
#
# allowedLayers["named"] only -> "pinned-named" types: validation must reject
#   these rows when attached to a generic node.
# allowedLayers ["generic", "named"] -> "flexible" types: row may sit on a
#   named or a generic node. inheritMultiplier is applied ONLY when a flexible
#   row is inherited (sits on the generic, contributing to a named child's
#   TM); attached at the named layer itself, the multiplier is 1.0.

EVIDENCE_TYPE_LAYER_CONTRACT: dict = {
    # Pinned-named (cannot be inherited at all)
    'fusion-recipe':         {'allowedLayers': ['named'], 'inheritMultiplier': None},
    'github-stars-own':      {'allowedLayers': ['named'], 'inheritMultiplier': None},
    'repo-own':              {'allowedLayers': ['named'], 'inheritMultiplier': None},
    'self-attestation':      {'allowedLayers': ['named'], 'inheritMultiplier': None},
    'verifier-attestation':  {'allowedLayers': ['named'], 'inheritMultiplier': None},
    'npm-downloads':         {'allowedLayers': ['named'], 'inheritMultiplier': None},
    # Flexible (inheritable from generic with discount)
    'arxiv':                 {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.70},
    'peer-review':           {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.30},
    'social-signal':         {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.35},
    'proxy-containment':     {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.25},
    'benchmark-result':      {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.15},
    'engagement':            {'allowedLayers': ['generic', 'named'], 'inheritMultiplier': 0.25},
}


def _ownLayerOf(skill: dict) -> str:
    """Return the skill's own layer ("named" if it has genericSkillRef, else "generic")."""
    return 'named' if skill.get('genericSkillRef') else 'generic'


def _rowLayerOf(row: dict, fallback: str = 'generic') -> str:
    """Read a row's layer field; legacy rows without it fall back per the source skill."""
    layer = row.get('layer')
    if layer in ('named', 'generic'):
        return layer
    return fallback


def _inheritMultiplierFor(row: dict, skill: dict) -> float:
    """Return the inherit multiplier for a row contributing to *skill*'s TM.

    Returns 1.0 unless:
    - The row's layer differs from the skill's own layer (i.e. it's inherited).
    - The row's evidence type is in the flexible partition with a numeric
      inheritMultiplier (the five non-pinned types).

    Pinned-named types (verifier-attestation, fusion-recipe, github-stars-own,
    repo-own, self-attestation) never trigger inheritance because the schema
    validator rejects them on generic nodes; if one slips through, this
    function returns 1.0 (caller inherits the row at face value rather than
    silently zeroing it).
    """
    rowLayer = _rowLayerOf(row)
    ownLayer = _ownLayerOf(skill)
    if rowLayer == ownLayer:
        return 1.0
    rowType = _typeOf(row)
    if rowType is None:
        return 1.0
    contract = EVIDENCE_TYPE_LAYER_CONTRACT.get(rowType)
    if contract is None:
        return 1.0
    mult = contract.get('inheritMultiplier')
    if mult is None:
        return 1.0
    return float(mult)


def _finalRowScore(
    row: dict,
    skill: dict,
    genericSkillMap: Optional[dict],
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
) -> Optional[float]:
    """Return the row contribution after eligibility and layer multipliers."""
    baseScore = computeArtifactScoreOrNone(
        row, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
        benchmarkCatalog=benchmarkCatalog,
    )
    if baseScore is None:
        return None
    return baseScore * _inheritMultiplierFor(row, skill)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _grade(row: dict) -> Optional[str]:
    """Return effective grade letter for an evidence row (S/A/B/C) or None."""
    g = row.get("grade")
    if g in ("S", "A", "B", "C"):
        return g
    cls = row.get("class")
    if cls in ("S", "A", "B", "C"):
        return cls
    return None


def _gradeIndex(g: Optional[str]) -> int:
    """0=S best, 3=C, 4=ungraded."""
    if g == "S":
        return 0
    if g == "A":
        return 1
    if g == "B":
        return 2
    if g == "C":
        return 3
    return 4


def _parseIso(value: Any) -> Optional[datetime.datetime]:
    """Parse ISO 8601 string into a UTC-aware datetime, or None."""
    if not value:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(raw)
    except ValueError:
        # Try date-only (YYYY-MM-DD)
        try:
            dt = datetime.datetime.strptime(raw[:10], "%Y-%m-%d")
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def _utcNow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _canonicalUrl(url: Optional[str]) -> Optional[str]:
    """Normalize a URL for same-source dedup (RFC §5.2).

    Delegates to ``gaia_cli.evidence.canonicalSourceUrl`` so the merge and the
    scoring-time dedup share one normalization.
    """
    return canonicalSourceUrl(url)


TYPE_ALIASES: dict = EVIDENCE_TYPE_ALIASES


def _typeOf(row: dict) -> Optional[str]:
    """Resolve evidence row type, normalizing legacy aliases (e.g. 'repo' -> 'repo-own')."""
    t = row.get("type")
    if not t:
        return None
    effectiveType = TYPE_ALIASES.get(t, t)
    return effectiveType


def _githubRepositoryFromRow(row: dict) -> Optional[str]:
    """Return the lower-case owner/repo for a GitHub evidence source, if any."""
    source = row.get("source") or row.get("url") or row.get("sourceUrl")
    canonical = _canonicalUrl(source)
    if canonical is None:
        return None
    for prefix in ("https://github.com/", "http://github.com/"):
        if canonical.startswith(prefix):
            parts = canonical[len(prefix):].split("/")
            if len(parts) >= 2 and parts[0] and parts[1]:
                return f"{parts[0]}/{parts[1]}"
    return None


# Evidence types whose rows from different repositories in one declared
# lineage collapse into one source (founder ratification 2026-12-01, HOLD-037).
LINEAGE_SOURCE_TYPES = frozenset({"github-stars-own"})


def lineageRepositories(skill: Optional[dict]) -> frozenset:
    """Lower-case owner/repo identities in the skill's declared repository lineage.

    Founder ratification 2026-12-01 (HOLD-037, RFC #2567, lineage rule only): a
    declared rename or successor whose public archive is still reachable counts
    as ONE source with the archive (higher row kept), and the 49.9 TM
    suite-component cap applies across the lineage. ``repositoryLineage`` is
    written only by ``gaia dev lineage``, which requires the approval reference
    and the reachability receipt; the engine makes no network call and has no
    star threshold. Records without a declaration (or without a predecessor)
    get an empty set and score exactly as before.
    """
    lineage = (skill or {}).get("repositoryLineage")
    if not isinstance(lineage, dict):
        return frozenset()
    predecessors = lineage.get("predecessors")
    if not isinstance(predecessors, list):
        return frozenset()
    names = [lineage.get("repo")] + [
        entry.get("repo") for entry in predecessors if isinstance(entry, dict)
    ]
    repos = {name.strip().lower() for name in names if isinstance(name, str) and name.strip()}
    if len(repos) < 2:
        return frozenset()
    return frozenset(repos)


def sourceKey(row: dict, lineageRepos: frozenset = frozenset()) -> Optional[tuple[str, str]]:
    """Same-source key: ``(type, canonical URL)``, or the lineage identity.

    A ``github-stars-own`` row from any repository of the declared lineage keys
    on the lineage as a whole, so the archive and its successor are one source.
    Every other row keeps the ``(type, canonical URL)`` key. ``None`` when the
    row has no usable URL.
    """
    url = (
        _canonicalUrl(row.get("source"))
        or _canonicalUrl(row.get("url"))
        or _canonicalUrl(row.get("sourceUrl"))
    )
    if url is None:
        return None
    rowType = _typeOf(row) or ""
    if lineageRepos and rowType in LINEAGE_SOURCE_TYPES:
        repo = _githubRepositoryFromRow(row)
        if repo and repo.lower() in lineageRepos:
            return (rowType, "repository-lineage")
    return (rowType, url)


CANONICAL_ROOT_SUITES: dict[str, str] = {
    "garrytan/garrytan": "garrytan/gstack",
    "garrytan/gstack": "garrytan/gstack",
    "mattpocock/engineering": "mattpocock/skills",
    "mattpocock/productivity": "mattpocock/skills",
    "mattpocock/personal": "mattpocock/skills",
    "mattpocock/misc": "mattpocock/skills",
    "mattpocock/skills": "mattpocock/skills",
    "ruvnet/agentdb": "ruvnet/ruflo",
    "ruvnet/flow-nexus": "ruvnet/ruflo",
    "ruvnet/github-suite": "ruvnet/ruflo",
    "ruvnet/ruflo-v3": "ruvnet/ruflo",
    "ruvnet/dual-mode": "ruvnet/ruflo",
    "ruvnet/reasoningbank": "ruvnet/ruflo",
    "ruvnet/ruflo": "ruvnet/ruflo",
    "addy-osmani/agent-skills": "addyosmani/agent-skills",
    "firecrawl/firecrawl-skills": "firecrawl/firecrawl",
}


def componentSuiteRef(skill: dict, skillMap: Optional[dict] = None) -> Optional[str]:
    """The capstone whose suite-component cap applies to ``skill``, or None.

    - A ``suiteRef`` naming another record is the capstone, as before.
    - A ``suiteRef`` equal to the skill's own id is self-reference, not
      membership: a capstone is never capped as its own component (#2601 L5).
    - A record with a declared repository lineage but no ``suiteRef`` is a
      component when the union membership that ``gaia dev lineage`` writes to
      (``gaia_cli.suiteMembership``: the capstone's ``suiteComponents``, its
      suite manifest and ``suiteRef`` references) names it, so a one-sided
      member cannot escape the cap (#2601 L4). ``skillMap`` is the merged
      skill map; manifests come from its ``suiteManifests`` attribute.

    Records without a lineage keep the plain ``suiteRef`` rule unchanged.
    """
    skillId = (skill or {}).get("id")
    suiteRef = (skill or {}).get("suiteRef")
    if isinstance(suiteRef, str) and suiteRef and suiteRef != skillId:
        return suiteRef
    if not lineageRepositories(skill) or not isinstance(skillId, str) or not skillMap:
        return None
    from gaia_cli.suiteMembership import suiteCapstonesOf

    capstones = suiteCapstonesOf(
        skillId, skillMap, getattr(skillMap, "suiteManifests", None), record=skill,
    )
    return capstones[0] if capstones else None


def _isSuiteRootRepositoryEvidence(row: dict, skill: dict, suiteRef: Optional[str] = None) -> bool:
    """Whether a component row is shared own-repository evidence from suiteRef.

    Sub-suites and intermediate categories cannot evade the 49.9 TM component
    cap: if a row is from the suite repository or if the repository owner
    matches the suiteRef owner (or canonical root suite), it is properly capped.
    A component's own specific repository evidence (matching skill.id) remains
    uncapped. ``suiteRef`` is the capstone from :func:`componentSuiteRef`;
    when omitted it is resolved from the record alone.
    """
    if suiteRef is None:
        suiteRef = componentSuiteRef(skill)
    if not isinstance(suiteRef, str) or "/" not in suiteRef:
        return False
    if _typeOf(row) not in {"github-stars-own", "repo-own"}:
        return False
    rowRepo = _githubRepositoryFromRow(row)
    if not rowRepo:
        return False
    rowRepo = rowRepo.strip().lower()
    # A declared repository lineage is one suite root: archive and successor
    # rows stay under the shared cap after a rename (HOLD-037, 2026-12-01).
    # Checked before the own-repository exemption, so a component whose id
    # happens to equal a lineage repository cannot escape the cap.
    if rowRepo in lineageRepositories(skill):
        return True
    skillId = (skill.get("id") or "").strip().lower()
    if skillId and rowRepo == skillId:
        return False

    suiteRefLower = suiteRef.strip().lower()
    if rowRepo == suiteRefLower:
        return True

    # Check canonical root suite resolution (e.g. garrytan/garrytan -> garrytan/gstack)
    canonicalRoot = CANONICAL_ROOT_SUITES.get(suiteRefLower, suiteRefLower)
    if rowRepo == canonicalRoot:
        return True

    # Check repository owner against suiteRef owner or canonical root suite owner,
    # normalizing hyphenation / punctuation (e.g. addy-osmani vs addyosmani).
    rowOwner = rowRepo.split("/")[0]
    suiteOwner = suiteRefLower.split("/")[0]
    rootOwner = canonicalRoot.split("/")[0]

    normRowOwner = rowOwner.replace("-", "").replace("_", "")
    normSuiteOwner = suiteOwner.replace("-", "").replace("_", "")
    normRootOwner = rootOwner.replace("-", "").replace("_", "")

    if normRowOwner in (normSuiteOwner, normRootOwner):
        return True

    return False


def _freshnessFactor(
    row: dict,
    evidenceType: str,
    evaluationAtUTC: Optional[datetime.datetime] = None,
) -> float:
    """Compute freshness multiplier in [0, 1] (RFC §3 Freshness multipliers).

    Returns 1.0 if row has no `lastVerified` or the type doesn't decay.
    """
    decayPerYear = {
        "benchmark-result": 0.5,
        "social-signal": 0.5,
        "peer-review": 0.125,  # 25% per 2 years = 12.5%/year linear
    }
    rate = decayPerYear.get(evidenceType, 0.0)
    if rate == 0.0:
        return 1.0
    last = _parseIso(row.get("lastVerified"))
    if last is None:
        return 1.0
    now = evaluationAtUTC or _utcNow()
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    ageYears = (now.astimezone(datetime.timezone.utc) - last).days / 365.25
    factor = 1.0 - rate * ageYears
    return max(0.0, factor)


# ---------------------------------------------------------------------------
# Per-type raw magnitude (RFC §2)
# ---------------------------------------------------------------------------


def _fusionRecipeMagnitude(origins: int) -> float:
    """RFC §2.2: m = 20*origins for origins ≤ 10; 200 + 20*sqrt(origins-10) past 10.

    Sqrt-softening past 10 prevents pathological large fusions from
    dominating the aggregate. Only graded ≥C origins count (see _gradedOriginCount).
    Weight 1.5.
    """
    if origins <= 0:
        return 0.0
    if origins <= 10:
        return 20.0 * origins
    return 200.0 + 20.0 * math.sqrt(origins - 10)


def _gradedOriginCount(origins: list, genericSkillMap: Optional[dict]) -> int:
    """Count fusion-recipe origins that are graded >= C (RFC §3.5).

    Skips origins whose role == 'variant' (delta §C-2).

    Args:
        origins: list of origin entries; either bare strings or dicts with id/role.
        genericSkillMap: {id: skill_dict} to look up grade and role.
    """
    if not origins:
        return 0
    seen = set()
    count = 0
    for entry in origins:
        if isinstance(entry, dict):
            originId = entry.get("id") or entry.get("skillId")
            inlineRole = entry.get("role")
            inlineGrade = entry.get("grade") or entry.get("overallGrade")
        else:
            originId = entry
            inlineRole = None
            inlineGrade = None
        if not originId or originId in seen:
            continue
        seen.add(originId)
        # If we have a registry map, resolve role and grade. Otherwise use
        # inline hints; fall back to assuming graded (so a bare-id list
        # without context still counts).
        if genericSkillMap is not None:
            node = genericSkillMap.get(originId) or {}
        else:
            node = {}
        # role='variant' contributes 0 (delta §C-2)
        role = inlineRole or node.get("role")
        if role == "variant":
            continue
        # Graded >= C check
        nodeGrade = inlineGrade
        if nodeGrade is None:
            nodeGrade = _highestGradeFromEvidence(node.get("evidence") or [])
        if nodeGrade is None:
            nodeGrade = node.get("overallGrade") or node.get("grade")
        if nodeGrade in ("S", "A", "B", "C"):
            count += 1
        elif genericSkillMap is None and inlineGrade is None:
            # Bare id list with no map and no inline grade: assume graded.
            count += 1
    return count


def _highestGradeFromEvidence(evidence: list) -> Optional[str]:
    best: Optional[str] = None
    for row in evidence or []:
        g = _grade(row)
        if g is None:
            continue
        if best is None or _gradeIndex(g) < _gradeIndex(best):
            best = g
    return best


# ---------------------------------------------------------------------------
# Public API: computeArtifactScore
# ---------------------------------------------------------------------------


def computeArtifactScore(
    evidenceRow: dict,
    genericSkillMap: Optional[dict] = None,
) -> float:
    """Compute the per-evidence artifact score (RFC §1, §3).

    artifact_score = magnitude * type_weight * freshness * creator_mult *
                     engagement_ratio * mothership_discount

    Note: plateau and same-source dedup are applied in computeTrustMagnitude
    (they require sibling-row context). This function returns the row's raw
    pre-plateau, pre-dedup contribution.

    Returns 0.0 for rows with unknown type.
    Returns 0.0 for verifier-attestation rows with `verifierActiveRank=False`
    (null-on-derank, RFC §10.4 - surfaced as 0 at the row level; sum-time
    callers can use computeArtifactScoreOrNone for the strict null reading).
    """
    score = computeArtifactScoreOrNone(evidenceRow, genericSkillMap)
    if score is None:
        return 0.0
    return score


def computeArtifactScoreOrNone(
    evidenceRow: dict,
    genericSkillMap: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
) -> Optional[float]:
    """Same as computeArtifactScore but returns None for null-on-derank rows.

    Used by computeTrustMagnitude to exclude (not zero) deranked verifier rows
    from the sum, per RFC §10.4 / §5.6.
    """
    evidenceType = _typeOf(evidenceRow)
    if evidenceType is None:
        return 0.0

    # Yggdrasil III: fusion-recipe remains in the evidence pool for provenance
    # and structural graph predicates, but never contributes to Trust Magnitude.
    if evidenceType == "fusion-recipe":
        return 0.0

    # Sprint D W2a/W2c (#904/#1419) — benchmark-result rows are citations
    # unless the benchmark source catalog approves the benchmark and the row
    # provenance normalizes to a scoring lane. Lane aliases collapse to:
    # verified (ci-reproduced/verifier-attested) = 2x, reported (mirrored) = 1x,
    # rejected/pending/unknown/candidate/retired = 0x. Unknown or catalog-rejected
    # benchmarkIds fail closed.
    if evidenceType == "benchmark-result":
        if not isBenchmarkScoringEligible(evidenceRow, catalog=benchmarkCatalog):
            return None

    # Null-on-derank: verifier-attestation rows tied to a now-sub-4-star verifier
    # evaluate to None (excluded from the sum, NOT zero in dedup math). The
    # CLI writes `verifierActiveRank: false` on rows whose attesting verifier
    # has lost rank; legacy field name `derank: true` also honored.
    if evidenceType == "verifier-attestation":
        if evidenceRow.get("verifierActiveRank") is False:
            return None
        if evidenceRow.get("derank") is True:
            return None

    weight = TYPE_WEIGHTS.get(evidenceType, 0.0)
    if weight == 0.0:
        return 0.0

    rawMagnitude = _rawMagnitudeForType(evidenceType, evidenceRow, genericSkillMap)

    # Per-type cap (applied row-level for non-stackable types)
    cap = TYPE_CAPS.get(evidenceType)
    if cap is not None:
        rawMagnitude = min(rawMagnitude, cap)

    freshness = _freshnessFactor(evidenceRow, evidenceType, evaluationAtUTC)

    # Creator multiplier and engagement ratio for social-signal (RFC §2.11)
    creatorMult = 1.0
    engagementRatio = 1.0
    if evidenceType == "social-signal":
        creatorMult = float(evidenceRow.get("creatorMultiplier", 1.0))
        if "engagementRatio" in evidenceRow:
            # Pre-stored value — back-compat path.
            engagementRatio = float(evidenceRow["engagementRatio"])
        elif "likes" in evidenceRow or "comments" in evidenceRow:
            # Compute from raw fields when present (RFC §2.11).
            # engagement_ratio = min(1.5, (likes + comments*5) / views * 50)
            rawViews = float(evidenceRow.get("views", 0) or 0)
            if rawViews > 0:
                rawLikes = float(evidenceRow.get("likes", 0) or 0)
                rawComments = float(evidenceRow.get("comments", 0) or 0)
                engagementRatio = min(1.5, (rawLikes + rawComments * 5.0) / rawViews * 50.0)
            # If views zero/absent, fall through leaving engagementRatio=1.0.
        # If neither stored ratio nor raw fields are present, fall through to 1.0.

    return rawMagnitude * weight * freshness * creatorMult * engagementRatio


def _rawMagnitudeForType(
    evidenceType: str,
    row: dict,
    genericSkillMap: Optional[dict],
) -> float:
    """Compute pre-weight, pre-cap raw magnitude per RFC §2.1 type table."""
    if evidenceType == "fusion-recipe":
        # Origins may be (a) explicit `origins` list, (b) `gradedOriginCount`
        # number, or (c) derived from a parent skill's suiteComponents.
        origins = row.get("origins")
        if isinstance(origins, list):
            graded = _gradedOriginCount(origins, genericSkillMap)
        else:
            graded = int(row.get("gradedOriginCount", row.get("origins", 0)) or 0)
        return _fusionRecipeMagnitude(graded)

    if evidenceType == "github-stars-own":
        stars = float(row.get("stars", 0) or 0)
        # Yggdrasil III recalibration (#1705): logarithmic diminishing-returns curve
        # for repository adoption. Capped at 175 TM (below the 250 S floor), ensuring
        # stars alone cannot achieve Grade S without strong independent corroboration.
        if stars <= 10.0:
            return 0.0
        return min(175.0, 35.0 * math.log10(stars / 10.0))

    if evidenceType == "proxy-containment":
        externalStars = float(row.get("externalStars", 0) or 0)
        if externalStars < 10000:
            return 0.0
        # RFC §2.4: (external_stars/1000) × 0.8
        return (externalStars / 1000.0) * 0.8

    if evidenceType == "verifier-attestation":
        verifiers = int(row.get("verifiers", 1) or 1)
        return 30.0 * verifiers

    if evidenceType == "benchmark-result":
        return benchmarkFinalMagnitude(row)

    if evidenceType == "arxiv":
        citations = float(row.get("citations", 0) or 0)
        # RFC §2.6: citations/5
        return citations / 5.0

    if evidenceType == "peer-review":
        reviewers = int(row.get("reviewers", 1) or 1)
        return 25.0 * reviewers

    if evidenceType == "repo-own":
        commits = float(row.get("commits", 0) or 0)
        contributors = int(row.get("contributors", 0) or 0)
        return commits / 200.0 + contributors * contributors * 2.0

    if evidenceType == "self-attestation":
        return 10.0

    if evidenceType == "social-signal":
        # RFC §2.10: raw base = log10(views) × 8.
        # creator_mult and engagement_ratio are applied by the caller
        # (computeArtifactScoreOrNone / TM inspect path) so they must NOT
        # be baked in here — doing so would double-apply them.
        views = float(row.get("views", 0) or 0)
        if views < 1000:
            return 0.0
        return math.log10(views) * 8.0

    if evidenceType == "npm-downloads":
        # #1787: weekly download count from the npm registry API, logarithmic
        # diminishing returns matching the github-stars-own adoption curve.
        downloads = float(row.get("downloads", 0) or 0)
        if downloads <= 100.0:
            return 0.0
        return min(150.0, 30.0 * math.log10(downloads / 100.0))

    if evidenceType == "engagement":
        # #1787: view-less social engagement (likes + comments) for platforms
        # that don't expose a view count — distinct from social-signal, which
        # requires views. Comments weighted 3x likes (a reply signals stronger
        # engagement than a passive like), same shape as social-signal's
        # engagement_ratio weighting but standalone rather than a multiplier.
        # max(0.0, ...) on each term: the CLI pre-flight blocks negative
        # --likes/--comments, but hand-authored or ingested registry rows
        # bypass the CLI, and a negative term would otherwise let a large
        # negative `likes` cancel out `comments` into a small positive
        # `combined` that reads as legitimate engagement.
        likes = max(0.0, float(row.get("likes", 0) or 0))
        comments = max(0.0, float(row.get("comments", 0) or 0))
        combined = likes + comments * 3.0
        # `<= 1.0` (not `< 1.0`): log10(1.0) == 0.0, so a combined score of
        # exactly 1.0 (e.g. a single like) would otherwise fall through the
        # guard and silently compute a "valid" row worth exactly 0.0 instead
        # of being excluded outright.
        if combined <= 1.0:
            return 0.0
        return min(60.0, 15.0 * math.log10(combined))

    return 0.0


# ---------------------------------------------------------------------------
# Same-source dedup, plateau, social-signal same-creator dedup
# ---------------------------------------------------------------------------


def _dedupeSameSource(rows: list[dict], lineageRepos: frozenset = frozenset()) -> list[dict]:
    """Collapse evidence rows pointing at the same canonical URL into one.

    Highest pre-weight magnitude wins. Source URLs are preserved on the merged
    entry as `_collapsedSources`. ``lineageRepos`` (see ``sourceKey``) makes
    star rows from one declared repository lineage a single source.
    """
    if not rows:
        return []
    seen: dict[tuple[str, str], int] = {}
    out: list[dict] = []
    for row in rows:
        key = sourceKey(row, lineageRepos)  # dedup within type
        if key is None:
            out.append(row)
            continue
        if key in seen:
            existingIdx = seen[key]
            existing = out[existingIdx]
            if _rowComparableMagnitude(row) > _rowComparableMagnitude(existing):
                merged = dict(row)
                sources = list(existing.get("_collapsedSources") or [])
                src = existing.get("source") or existing.get("url")
                if src:
                    sources.append(src)
                merged["_collapsedSources"] = sources
                out[existingIdx] = merged
        else:
            out.append(row)
            seen[key] = len(out) - 1
    return out


def _shadowDeduplicate(rows: list[dict], scoreFn=None, lineageRepos: frozenset = frozenset()) -> list[dict]:
    """Select the highest eligible final-magnitude row per type+canonical URL.

    ``scoreFn`` is supplied by the shadow scoring pipeline so representatives
    are chosen by the same artifact magnitude that will be reported, not a
    proxy comparator. Legacy/other shadow callers retain deterministic fallback.
    """
    groups: dict[tuple[str, str], list[dict]] = {}
    unkeyed: list[dict] = []
    for row in rows:
        key = sourceKey(row, lineageRepos)
        if key is None:
            unkeyed.append(row)
        else:
            groups.setdefault(key, []).append(row)
    winners = list(unkeyed)
    for key in sorted(groups):
        choices = groups[key]
        lineageGroup = key[1] == "repository-lineage"
        def rank(row, lineageGroup=lineageGroup):
            score = scoreFn(row) if scoreFn is not None else _rowComparableMagnitude(row)
            # Stable canonical tie-break: equal scoring magnitude cannot depend
            # on evidence input order. Invalid values are never a valid winner.
            canonical = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)
            if lineageGroup:
                # A declared lineage keeps the higher star row, as legacy dedup does:
                # after eligibility, star count decides before the (possibly
                # saturated) final score (HOLD-037, 2026-12-01).
                return (score is not None, _rowComparableMagnitude(row), float(score or 0.0), canonical)
            return (score is not None, float(score or 0.0), canonical)
        winners.append(max(choices, key=rank))
    return winners


def _rowComparableMagnitude(row: dict) -> float:
    """A cheap comparator for same-source dedup tie-breaking."""
    t = _typeOf(row)
    if t == "github-stars-own":
        return float(row.get("stars", 0) or 0)
    if t == "proxy-containment":
        return float(row.get("externalStars", 0) or 0)
    if t == "verifier-attestation":
        return float(row.get("verifiers", 1) or 1)
    if t == "benchmark-result":
        return float(row.get("percentile", 0) or 0)
    if t == "arxiv":
        return float(row.get("citations", 0) or 0)
    if t == "peer-review":
        return float(row.get("reviewers", 1) or 1)
    if t == "repo-own":
        return float(row.get("commits", 0) or 0) + float(row.get("contributors", 0) or 0) * 100
    if t == "social-signal":
        return float(row.get("views", 0) or 0)
    if t == "npm-downloads":
        return float(row.get("downloads", 0) or 0)
    if t == "engagement":
        return float(row.get("likes", 0) or 0) + float(row.get("comments", 0) or 0) * 3.0
    return 0.0


_PLATEAU_FACTORS = [1.0, 0.5, 0.25]

# Per-type plateau configs: (factors_list, max_rows)
_PLATEAU_CONFIG: dict = {
    "proxy-containment":    ([1.0],                       1),
    "verifier-attestation": ([1.0, 0.85, 0.70],           5),
    "arxiv":                ([1.0, 0.5, 0.25, 0.125],     4),
    "peer-review":          ([1.0, 0.5, 0.25],            3),
    "social-signal":        ([1.0, 0.5, 0.25],            3),
    "repo-own":             ([1.0, 0.5, 0.25],            3),
    "github-stars-own":     ([1.0],                       1),
    "self-attestation":     ([1.0],                       1),
    "benchmark-result":     ([1.0],                       1),
    "fusion-recipe":        ([1.0],                       1),
    "npm-downloads":        ([1.0],                       1),
    "engagement":           ([1.0, 0.5, 0.25],            3),
}


def _creatorOf(row: dict) -> str:
    """The creator a social-signal row is grouped under, or "" when it names none.

    The plateau and ``computeTrustMagnitudeInputHash`` both read it here, so the
    hash covers exactly the value that decides the grouping.
    """
    return str(row.get("creator") or row.get("creatorId") or "")


def _applyPlateauAndCreatorDedup(
    rowsWithScores: list[tuple[dict, Optional[float]]],
) -> list[tuple[dict, Optional[float]]]:
    """Apply per-type plateau for stackable types (RFC §2.1).

    Each type in _PLATEAU_CONFIG is capped at maxRows rows; rows beyond the
    cap get score 0.0.  social-signal also deduplicates by creator within
    its plateau pass.

    Rows with score=None (null-on-derank) are passed through unchanged.
    """
    byType: dict[str, list[int]] = {}
    for idx, (row, _score) in enumerate(rowsWithScores):
        t = _typeOf(row) or ""
        byType.setdefault(t, []).append(idx)

    out: list[tuple[dict, Optional[float]]] = list(rowsWithScores)

    for t, indices in byType.items():
        cfg = _PLATEAU_CONFIG.get(t)
        if cfg is None:
            continue
        plateauFactors, maxRows = cfg

        if t == "social-signal":
            # Per-creator dedup within the plateau pass
            byCreator: dict[str, list[int]] = {}
            for i in indices:
                creator = _creatorOf(rowsWithScores[i][0]) or "_unknown"
                byCreator.setdefault(creator, []).append(i)
            for creator, creatorIndices in byCreator.items():
                scored = [(i, rowsWithScores[i][1]) for i in creatorIndices]
                scored.sort(key=lambda x: (x[1] is None, -(x[1] or 0.0)))
                for rank, (i, score) in enumerate(scored):
                    if score is None:
                        continue
                    if rank >= maxRows:
                        out[i] = (rowsWithScores[i][0], 0.0)
                    else:
                        factor = plateauFactors[rank] if rank < len(plateauFactors) else plateauFactors[-1]
                        out[i] = (rowsWithScores[i][0], score * factor)
        else:
            scored = [(i, rowsWithScores[i][1]) for i in indices]
            scored.sort(key=lambda x: (x[1] is None, -(x[1] or 0.0)))
            for rank, (i, score) in enumerate(scored):
                if score is None:
                    continue
                if rank >= maxRows:
                    out[i] = (rowsWithScores[i][0], 0.0)
                else:
                    factor = plateauFactors[rank] if rank < len(plateauFactors) else plateauFactors[-1]
                    out[i] = (rowsWithScores[i][0], score * factor)
    return out


def _applySuiteComponentRepositoryCap(
    rowsWithScores: list[tuple[dict, Optional[float]]],
    skill: dict,
    skillMap: Optional[dict] = None,
) -> list[tuple[dict, Optional[float]]]:
    """Bound shared suite-root own-repository evidence to 50 TM per component.

    A named component identifies its capstone through ``suiteRef``. Only
    github-stars-own and repo-own rows whose source is that capstone's GitHub
    repository are shared baseline evidence. Component-specific rows and rows
    from other repositories remain untouched. When the shared rows exceed the
    cap, preserve their relative final contributions for row and by-type
    reporting.
    """
    suiteRef = componentSuiteRef(skill, skillMap)
    if suiteRef is None:
        return rowsWithScores
    cappedIndices = [
        index
        for index, (row, score) in enumerate(rowsWithScores)
        if score is not None
        and score > 0.0
        and _isSuiteRootRepositoryEvidence(row, skill, suiteRef)
    ]
    sharedTotal = sum(rowsWithScores[index][1] or 0.0 for index in cappedIndices)
    if sharedTotal <= SUITE_COMPONENT_REPOSITORY_CAP:
        return rowsWithScores

    factor = SUITE_COMPONENT_REPOSITORY_CAP / sharedTotal
    out = list(rowsWithScores)
    running = 0.0
    for index in cappedIndices[:-1]:
        row, score = rowsWithScores[index]
        scaled = (score or 0.0) * factor
        out[index] = (row, scaled)
        running += scaled
    last_index = cappedIndices[-1]
    last_row, _ = rowsWithScores[last_index]
    out[last_index] = (last_row, max(0.0, SUITE_COMPONENT_REPOSITORY_CAP - running))
    return out


def _scoredEvidenceRows(
    skill: dict,
    genericSkillMap: Optional[dict],
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
    shadowCorrections: bool = False,
) -> list[tuple[dict, Optional[float]]]:
    """Resolve, score, and bound the effective evidence pool once for all TM views."""
    pool = _effectivePool(skill, genericSkillMap, shadowCorrections=shadowCorrections)
    evidence = enforceAntiAutoMint({"evidence": pool})
    lineageRepos = lineageRepositories(skill)
    if shadowCorrections:
        # Exclude ineligible rows before representative selection.
        evidence = [
            row for row in evidence
            if computeArtifactScoreOrNone(
                row, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
                benchmarkCatalog=benchmarkCatalog,
            ) is not None
        ]
        deduped = _shadowDeduplicate(
            evidence,
            scoreFn=lambda row: _finalRowScore(
                row, skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
                benchmarkCatalog=benchmarkCatalog,
            ),
            lineageRepos=lineageRepos,
        )
    else:
        deduped = _dedupeSameSource(evidence, lineageRepos)

    # Retain an auto-derived fusion row for provenance and structural reports.
    suiteComponents = skill.get("suiteComponents") or []
    hasFusionRow = any(_typeOf(row) == "fusion-recipe" for row in deduped)
    if suiteComponents and not hasFusionRow:
        deduped = list(deduped) + [{
            "type": "fusion-recipe",
            "origins": list(suiteComponents),
            "_autoDerived": True,
            "layer": _ownLayerOf(skill),
        }]

    rowsWithScores: list[tuple[dict, Optional[float]]] = []
    for row in deduped:
        score = _finalRowScore(
            row, skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
            benchmarkCatalog=benchmarkCatalog,
        )
        rowsWithScores.append((row, score))
    rowsWithScores = _applyPlateauAndCreatorDedup(rowsWithScores)
    return _applySuiteComponentRepositoryCap(rowsWithScores, skill, genericSkillMap)


# ---------------------------------------------------------------------------
# Public API: enforceAntiAutoMint
# ---------------------------------------------------------------------------


def enforceAntiAutoMint(skill: dict) -> list[dict]:
    """Return the skill's evidence list with phantom rows removed (RFC §10.14).

    A phantom row is one that would be implied by `suiteComponents` or
    `fusionRecipes` but is NOT physically present in the original evidence[].
    Only the fusion-recipe row itself is auto-derivable per §10.8.

    Returns a NEW list (does not mutate skill).
    """
    rows = list(skill.get("evidence") or [])
    cleaned: list[dict] = []
    for row in rows:
        if row.get("_phantom") is True:
            continue
        if row.get("phantom") is True:
            continue
        if row.get("autoMinted") is True and _typeOf(row) != "fusion-recipe":
            continue
        cleaned.append(row)
    return cleaned


def computeTrustMagnitudeInputHash(skill: dict) -> str:
    """Stable hash of the skill ID, TM-relevant row inputs, and suiteRef.

    Used to detect whether a skill's frozen `trustMagnitude`/`overallTrustGrade`
    frontmatter (written once by the I3 migration, see
    scripts/archive/migrateTrustMagnitude.py) is still valid, or whether the
    evidence backing it has since changed and the value must be recomputed.
    Covers every numeric payload field that drives the TM computation per row
    (commits, contributors, stars, views, percentile, citations, reviewers,
    skillCountInRepo, externalStars, verifiers), plus the creator of a
    social-signal row, which decides its plateau group. Rows without a creator
    hash exactly as they did before it was covered. Fusion origins and
    suiteComponents are structural/provenance metadata at 0 TM and are
    intentionally excluded. suiteRef is included because it determines whether
    own-repository evidence receives the bounded component baseline.
    """
    sid = skill.get("id") or ""
    rows = []
    for r in skill.get("evidence") or []:
        if not isinstance(r, dict):
            continue
        source = r.get("source") or r.get("url") or ""
        evType = r.get("type") or ""
        grade = r.get("grade") or ""
        commits = str(r.get("commits") or 0)
        contributors = str(r.get("contributors") or 0)
        stars = str(r.get("stars") or 0)
        views = str(r.get("views") or 0)
        percentile = str(r.get("percentile") or 0)
        citations = str(r.get("citations") or 0)
        reviewers = str(r.get("reviewers") or 0)
        skillCountInRepo = str(r.get("skillCountInRepo") or 0)
        externalStars = str(r.get("externalStars") or 0)
        verifiers = str(r.get("verifiers") or 0)
        # Only social-signal rows are grouped by creator, and only a named creator
        # joins the hash, so every other row keeps the hash it already has.
        creator = _creatorOf(r) if _typeOf(r) == "social-signal" else ""
        creatorPayload = f"|creator={creator}" if creator else ""
        rows.append(
            f"{source}|{evType}|{grade}"
            f"|commits={commits}|contributors={contributors}|stars={stars}"
            f"|views={views}|percentile={percentile}"
            f"|citations={citations}|reviewers={reviewers}"
            f"|skillCountInRepo={skillCountInRepo}"
            f"|externalStars={externalStars}|verifiers={verifiers}"
            f"{creatorPayload}"
        )
    rows.sort()
    suitePayload = "suiteRef=" + str(skill.get("suiteRef") or "")
    payload = sid + "::" + "||".join(rows) + "::" + suitePayload
    # A declared repository lineage changes dedup and the component cap, so it
    # joins the hash; records without one hash exactly as before.
    lineageRepos = lineageRepositories(skill)
    if lineageRepos:
        payload += "::repositoryLineage=" + ",".join(sorted(lineageRepos))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Public API: computeTrustMagnitude
# ---------------------------------------------------------------------------


def computeTrustMagnitude(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    namedSkillMap: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
    shadowCorrections: bool = False,
) -> float:
    """Compute the skill's Trust Magnitude (RFC §3, v2 inheritance contract).

    Sum of artifact_score for every evidence row in the *effective pool*,
    after:
    - effective-pool resolution: own evidence union inherited generic
      evidence (deduped by source) per `inherited_evidence`. The inherit
      multiplier (`EVIDENCE_TYPE_LAYER_CONTRACT[type].inheritMultiplier`) is
      applied at sum-time only to rows that come in via inheritance, not
      during pool resolution.
    - anti-auto-mint (RFC §10.14)
    - same-source dedup (RFC §5.2)
    - per-type plateau (proxy-containment, peer-review, social-signal)
    - null-on-derank exclusion (RFC §5.6)
    - per-type cap (already applied in computeArtifactScoreOrNone)
    - social-signal hard A-cap (sum of social-signal contributions <= 80)
    """
    del namedSkillMap  # suiteRef contains the bounded repository identity.
    rowsWithScores = _scoredEvidenceRows(
        skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
        benchmarkCatalog=benchmarkCatalog, shadowCorrections=shadowCorrections,
    )

    socialTotal = 0.0
    nonSocialTotal = 0.0
    for row, score in rowsWithScores:
        if score is None:
            continue
        if _typeOf(row) == "social-signal":
            socialTotal += score
        else:
            nonSocialTotal += score
    socialTotal = min(socialTotal, 80.0)
    return nonSocialTotal + socialTotal


def computeTrustMagnitudeByType(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    namedSkillMap: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
) -> dict:
    """Return {evidenceTypeId: contribution} so sum(values) ~= computeTrustMagnitude.

    Mirrors computeTrustMagnitude's pipeline (effective pool, anti-auto-mint,
    same-source dedup, fusion-recipe auto-derive, plateau, social-signal A-cap)
    but partitions the total by evidence type. After computing raw per-type
    totals, scales all entries proportionally so dict-sum equals the aggregate
    TM within 0.02. Each value is rounded to 2 decimals. Missing types simply
    don't appear (frontend treats absent as 0).
    """
    rowsWithScores = _scoredEvidenceRows(skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC)

    # 7: partition by type, applying social-signal A-cap proportionally.
    perType: dict[str, float] = {}
    socialTotal = 0.0
    for row, score in rowsWithScores:
        if score is None:
            continue
        t = _typeOf(row) or "unknown"
        if t == "social-signal":
            socialTotal += score
        perType[t] = perType.get(t, 0.0) + score

    # Social-signal A-cap: scale only the social-signal bucket to the cap.
    if "social-signal" in perType and socialTotal > 80.0:
        perType["social-signal"] = 80.0

    aggregate = computeTrustMagnitude(skill, genericSkillMap, namedSkillMap)
    rawSum = sum(perType.values())

    # Scale proportionally so dict-sum matches aggregate within 0.02.
    if rawSum > 0 and abs(rawSum - aggregate) > 0.02:
        factor = aggregate / rawSum
        perType = {t: v * factor for t, v in perType.items()}

    # Round to 2 decimals; drop zero buckets.
    out = {t: round(v, 2) for t, v in perType.items() if round(v, 2) != 0.0}
    return out


def _effectivePool(
    skill: dict,
    genericSkillMap: Optional[dict],
    *,
    shadowCorrections: bool = False,
) -> list[dict]:
    """Resolve the merged own + inherited evidence pool for a skill.

    Generic skills return their own evidence (no parent to inherit from).
    Named skills (those with `genericSkillRef`) walk the parent generic and
    merge in any generic-layer rows that aren't already shadowed by their own
    same-source rows. Each row carries an explicit `layer` field after this
    pass — own rows are stamped with the skill's own layer, inherited rows
    keep their generic layer.
    """
    ownLayer = _ownLayerOf(skill)
    ownRows: list[dict] = []
    for row in skill.get("evidence") or []:
        # Stamp own-layer (preserve any explicit `layer` already set).
        stamped = dict(row)
        stamped.setdefault("layer", ownLayer)
        ownRows.append(stamped)

    if ownLayer == "generic" or not skill.get("genericSkillRef"):
        return ownRows

    generic = None
    if genericSkillMap is not None:
        generic = genericSkillMap.get(skill.get("genericSkillRef"))

    if shadowCorrections:
        # Keep each row's origin explicit; do not infer it from source/URL.
        # Dedup is deferred until after eligibility checks in the scoring pass.
        out = list(ownRows)
        for row in (generic or {}).get("evidence") or []:
            # The shadow comparison must honor the canonical inheritance
            # contract: pinned-named evidence never crosses the generic layer.
            contract = EVIDENCE_TYPE_LAYER_CONTRACT.get(_typeOf(row) or "", {})
            if contract.get("inheritMultiplier") is None:
                continue
            stamped = dict(row)
            stamped["layer"] = "generic"
            out.append(stamped)
        return out

    # Production-compatible legacy merge (source-only, own-first).
    merged = inherited_evidence({"evidence": ownRows}, generic)
    out: list[dict] = []
    # merge_evidence is first-wins and returns the original row objects, so own
    # rows are identified by identity. Keying on `source` alone would mistake a
    # generic row of a different type at an own row's URL for an own row.
    ownIds = {id(r) for r in ownRows}
    for row in merged:
        if id(row) in ownIds:
            out.append(row)
            continue
        stamped = dict(row)
        stamped.setdefault("layer", "generic")
        out.append(stamped)
    return out


# ---------------------------------------------------------------------------
# Public API: computeOverallTrustGrade
# ---------------------------------------------------------------------------


def computeOverallTrustGrade(
    trustMagnitude: float,
    distinctTypes: int,
    hasNonSelfProducible: bool,
) -> str:
    """Map (TM, distinctTypes, eligibleIndependentWitness) -> grade letter.

    Returns one of "S", "A", "B", "C", "ungraded".

    The third positional parameter keeps its historic name for compatibility,
    but now represents the Yggdrasil III independent-witness predicate.

    Diversity gate:
    - S: TM >= 250 AND distinct scoring types >= 3 AND an eligible positive
      benchmark-result, verifier-attestation, or peer-review witness.
    - A: TM >= 100.
    - B: TM >= 50.
    - C: TM >= 20.
    - ungraded: TM < 20.
    """
    if trustMagnitude >= GRADE_S_FLOOR and distinctTypes >= 3 and hasNonSelfProducible:
        return "S"
    if trustMagnitude >= GRADE_A_FLOOR:
        return "A"
    if trustMagnitude >= GRADE_B_FLOOR:
        return "B"
    if trustMagnitude >= GRADE_C_FLOOR:
        return "C"
    return "ungraded"


# Ceiling on displayed stars imposed by the overall Trust grade (META 1.1 / 4.2).
# Single source of truth: the named index, the trust ledger and the leaderboard
# all project the displayed level through clampLevelToGrade.
GRADE_MAX_STARS = {"S": 6, "A": 4, "B": 3, "C": 2, "ungraded": 1}


def maxStarsForGrade(grade: Optional[str]) -> int:
    return GRADE_MAX_STARS.get(grade or "ungraded", 1)


def clampLevelToGrade(level: str, grade: Optional[str], frozen: bool = False) -> str:
    """Return the displayed level: the stored level, capped at the grade ceiling.

    Returns `level` unchanged when it is already within the ceiling. Never
    mutates registry data; callers use the result for display/projection only.

    A ``frozen`` skill (``gaia_cli.frozen``) is exempt: it publishes the level
    it was frozen at. Only its locked Trust Magnitude and grade are shown as
    recorded; the ceiling never lowers its stars (founder ruling 2026-11-03).
    """
    if frozen:
        return level
    from gaia_cli.redaction import level_num
    ceiling = maxStarsForGrade(grade)
    if level_num(level or "") > ceiling:
        return f"{ceiling}\u2605"
    return level


def computeOverallTrustGradeFromSkill(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    namedSkillMap: Optional[dict] = None,
    *,
    benchmarkCatalog: Optional[dict] = None,
) -> str:
    """Convenience: compute TM and grade together from a skill dict."""
    tm = computeTrustMagnitude(skill, genericSkillMap, namedSkillMap, benchmarkCatalog=benchmarkCatalog)
    distinctTypes = _countDistinctEvidenceTypes(skill, genericSkillMap, benchmarkCatalog=benchmarkCatalog)
    hasIndependentWitness = _hasEligibleIndependentWitness(skill, genericSkillMap, benchmarkCatalog=benchmarkCatalog)
    return computeOverallTrustGrade(tm, distinctTypes, hasIndependentWitness)


def computeRowArtifactScores(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    *,
    benchmarkCatalog: Optional[dict] = None,
) -> list:
    """Return [(row_dict, artifact_score), ...] for every on-disk evidence row.

    Applies the same effective-pool, anti-auto-mint, dedup, and plateau logic
    as computeTrustMagnitude, but returns per-row scores for grade backfill.
    Auto-derived rows (_autoDerived: True) are flagged so callers can skip them
    during write-back. Null-on-derank verifier rows are included with score=0.0.
    """
    rowsWithScores = _scoredEvidenceRows(skill, genericSkillMap, benchmarkCatalog=benchmarkCatalog)
    return [(row, score if score is not None else 0.0) for row, score in rowsWithScores]


def _countDistinctEvidenceTypes(skill: dict, genericSkillMap: Optional[dict] = None, *,
                                evaluationAtUTC: Optional[datetime.datetime] = None,
                                benchmarkCatalog: Optional[dict] = None) -> int:
    """Count positive scoring evidence types; fusion remains structural only."""
    return len({
        rowType
        for row, score in _scoredEvidenceRows(skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
                                              benchmarkCatalog=benchmarkCatalog)
        if (rowType := _typeOf(row))
        and rowType != "fusion-recipe"
        and score is not None
        and score > 0.0
    })


def _isEligibleWitnessRow(row: dict, score: Optional[float], skill: dict) -> bool:
    """Return whether an evidence row qualifies as an independent S-grade witness.

    S-grade witness requires meaningful evidence quality (#1705):
    - eligible objective `benchmark-result` (positive score)
    - valid `verifier-attestation` (positive score, active verifier)
    - `peer-review` only when its effective evidence grade is at least A
      (Grade C/B community summaries or issue threads do not unlock S).
    """
    if score is None or score <= 0.0:
        return False
    if _rowLayerOf(row) != _ownLayerOf(skill):
        return False
    rowType = _typeOf(row)
    if rowType in ("benchmark-result", "verifier-attestation"):
        return True
    if rowType == "peer-review":
        rowGrade = _grade(row)
        if rowGrade in ("S", "A") or score >= 60.0:
            return True
    return False


def _hasEligibleIndependentWitness(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
) -> bool:
    """Return whether a positive, eligible Yggdrasil III S witness is present."""
    return any(
        _isEligibleWitnessRow(row, score, skill)
        for row, score in _scoredEvidenceRows(skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
                                              benchmarkCatalog=benchmarkCatalog)
    )


# ---------------------------------------------------------------------------
# Apex gate predicates (delta §B - six active + two OFF)
# ---------------------------------------------------------------------------


def checkAGradedOriginsGte5(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    namedSkillMap: Optional[dict] = None,
) -> bool:
    """>=5 distinct A-or-S-graded origin skills, walking the fusion graph + suite components.

    Strict semantics (issue #729 founder ruling): bare evidence rows do NOT count
    by themselves. Only skill IDs reachable via:
      - Source A: fusion-recipe role='origin' rows in skill.evidence[]
      - Source B: skill.suiteComponents entries (counted as fusion structure)

    For each deduplicated origin skill ID, looks up its overallTrustGrade from
    namedSkillMap (preferred) or genericSkillMap. Returns True if >= 5 origins
    resolve to grade 'S' or 'A'.

    Conservative fallback: if both maps are None, returns False (can't verify).
    Unresolvable origin IDs are skipped (not counted).
    """
    if namedSkillMap is None and genericSkillMap is None:
        return False

    # Source A: fusion-recipe role='origin' rows (exclude role='variant')
    fusionOrigins: set[str] = set()
    for row in skill.get("evidence") or []:
        if _typeOf(row) != "fusion-recipe":
            continue
        for entry in row.get("origins") or []:
            if isinstance(entry, dict):
                originId = entry.get("id") or entry.get("skillId")
                inlineRole = entry.get("role")
            else:
                originId = entry
                inlineRole = None
            if not originId:
                continue
            # Resolve role from inline hint or genericSkillMap
            role = inlineRole
            if role is None and genericSkillMap is not None:
                role = (genericSkillMap.get(originId) or {}).get("role")
            if role == "variant":
                continue
            fusionOrigins.add(originId)

    # Source B: suiteComponents entries
    suiteOrigins: set[str] = set(skill.get("suiteComponents") or [])

    # Deduplicated union
    allOrigins = fusionOrigins | suiteOrigins

    if not allOrigins:
        return False

    # Count origins with overallTrustGrade in {S, A}
    count = 0
    for originId in allOrigins:
        grade = None
        # Prefer namedSkillMap for overallTrustGrade lookup
        if namedSkillMap is not None:
            node = namedSkillMap.get(originId)
            if node is not None:
                grade = node.get("overallTrustGrade") or node.get("overallGrade") or node.get("grade")
        # Fall back to genericSkillMap
        if grade is None and genericSkillMap is not None:
            node = genericSkillMap.get(originId)
            if node is not None:
                grade = node.get("overallTrustGrade") or node.get("overallGrade") or node.get("grade")
        # Unresolvable: skip (do not count)
        if grade is None:
            continue
        if grade in ("S", "A"):
            count += 1

    return count >= APEX_AGRADED_ORIGINS_MIN


def checkSourceTenureDaysGte180AorS(
    skill: dict,
    now: Optional[datetime.datetime] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    shadowCorrections: bool = False,
) -> bool:
    """A/S rows: max source age across A/S rows must be >= 180 days (delta §B).

    - Compute post-weight magnitude per row first to determine effective A/S.
    - For each A/S row read `sourceStartedAt` (ISO date, new from I1).
    - Take max source age across A/S rows. True if max age >= 180 days.
    - If no A/S rows exist, return False.
    - If `sourceStartedAt` absent on an A/S row, treat as age=0 days.
    """
    nowDt = evaluationAtUTC or now or _utcNow()
    evidence = enforceAntiAutoMint(skill)
    lineageRepos = lineageRepositories(skill)
    deduped = (
        _shadowDeduplicate(evidence, lineageRepos=lineageRepos)
        if shadowCorrections
        else _dedupeSameSource(evidence, lineageRepos)
    )
    aOrSAges: list[int] = []
    for row in deduped:
        g = _grade(row)
        if g not in ("S", "A"):
            continue
        startedAt = _parseIso(row.get("sourceStartedAt"))
        if startedAt is None:
            aOrSAges.append(0)
        else:
            aOrSAges.append((nowDt - startedAt).days)
    if not aOrSAges:
        return False
    return max(aOrSAges) >= APEX_TENURE_DAYS_MIN


def checkDirectNestedSuiteGte1(skill: dict, genericSkillMap: Optional[dict] = None) -> bool:
    """>=1 direct suiteComponents that itself has non-empty suiteComponents.

    Structural predicate; reads frontmatter only (no inference).
    """
    components = skill.get("suiteComponents") or []
    if not components:
        return False
    if genericSkillMap is None:
        return False
    for cid in components:
        comp = genericSkillMap.get(cid) or {}
        if comp.get("suiteComponents"):
            return True
    return False


def checkDepth2OnlyReachableGte1(
    skill: dict,
    registryState: Optional[dict] = None,
) -> bool:
    """Walks fusion graph (role='origin' edges + suiteComponents).

    Counts skills reachable at depth-2 via fusion-recipe origins or
    suiteComponents. Must be >= 1.

    `registryState` carries `genericSkillMap` and (optionally) `namedSkillMap`.
    Suite-based ultimates have no `fusion-recipe` rows; their fusion graph IS
    the `suiteComponents` array, so we walk both fusion-recipe origins AND
    suiteComponents at every depth (RFC §11.12.3, founder ruling per #746).

    A node is counted as "depth-2 reachable" if it sits two hops from `skill`
    via the union graph; nodes at depth-1 are excluded only when `skill` itself
    appears among them (cycle guard). Per Marco's #746 ruling, suite ultimates
    whose nested components also appear at depth-1 (a flat redundancy that
    suite authors typically include) still qualify on the basis of nested
    structural depth.
    """
    if registryState is None:
        return False
    genericSkillMap = registryState.get("genericSkillMap") or {}
    namedSkillMap = registryState.get("namedSkillMap") or {}
    skillId = skill.get("id") or skill.get("skillId")
    if not skillId:
        return False

    # Depth-1 set: direct fusion-recipe origins UNION suiteComponents.
    depth1 = set(
        _fusionAndSuiteOriginIds(skill, genericSkillMap, namedSkillMap)
    )
    if not depth1:
        return False

    depth2: set[str] = set()
    for d1id in depth1:
        # Look up depth-1 node in named map first (suiteComponent IDs like
        # "garrytan/garrytan" live there), then fall back to the generic map
        # for fusion-recipe origins.
        d1node = (
            namedSkillMap.get(d1id)
            or genericSkillMap.get(d1id)
            or {}
        )
        d2 = _fusionAndSuiteOriginIds(d1node, genericSkillMap, namedSkillMap)
        for d2id in d2:
            if d2id == skillId:
                continue
            depth2.add(d2id)
    return len(depth2) >= 1


def _fusionOriginIds(skill: dict, genericSkillMap: dict) -> list[str]:
    """Resolve fusion-recipe origins from a skill, role='variant' excluded.

    Suite components are excluded - only fusion-recipe rows in evidence count.

    Thin delegation to `structuralGraph.fusionRecipeOriginIds`: Yggdrasil III
    moved the composition-edge walk to a neutral owner so neither this module
    nor the Apex predicates own the graph the Fusion Score is derived from.
    Semantics are unchanged — same role resolution against the generic map,
    same order, duplicates still preserved.
    """
    return structuralGraph.fusionRecipeOriginIds(skill, genericSkillMap)


def _fusionAndSuiteOriginIds(
    skill: dict,
    genericSkillMap: dict,
    namedSkillMap: Optional[dict] = None,
) -> list[str]:
    """Union of fusion-recipe origins and suiteComponents.

    Suite-based ultimates (e.g. `garrytan/gstack`) carry no `fusion-recipe`
    evidence row; their fusion graph IS the `suiteComponents` array. Per
    RFC §11.12.3 founder ruling (#746), apex depth walks must include both.
    """
    del namedSkillMap  # reserved — suiteComponent IDs are looked up by caller
    out: list[str] = list(_fusionOriginIds(skill, genericSkillMap))
    seen = set(out)
    for cid in structuralGraph.suiteComponentIds(skill):
        if cid in seen:
            continue
        seen.add(cid)
        out.append(cid)
    return out


def checkOverallGradeS(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
    shadowCorrections: bool = False,
) -> bool:
    """Apex Overall Trust Grade must equal S (under strict-evidence reading)."""
    tmValue = computeTrustMagnitude(
        skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
        benchmarkCatalog=benchmarkCatalog, shadowCorrections=shadowCorrections,
    )
    rows = _scoredEvidenceRows(
        skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
        benchmarkCatalog=benchmarkCatalog, shadowCorrections=shadowCorrections,
    )
    positive = [(row, score) for row, score in rows if score is not None and score > 0]
    types = len({_typeOf(row) for row, _score in positive})
    witness = any(_isEligibleWitnessRow(row, score, skill) for row, score in rows)
    return computeOverallTrustGrade(tmValue, types, witness) == "S"


def checkApexPromotionPrSigned(skill: dict) -> bool:
    """The skill carries an `apexPromotionPr.signed=true` annotation.

    Reads `skill.apexGateStatus.apexPromotionPrSigned` defensively (I1 schema).
    """
    status = skill.get("apexGateStatus") or {}
    if status.get("apexPromotionPrSigned") is True:
        return True
    apexPr = skill.get("apexPromotionPr") or {}
    return bool(apexPr.get("signed"))


def checkCrossOrgVerifier(
    skill: dict,
    registryState: Optional[dict] = None,
) -> Optional[bool]:
    """Feature-flagged OFF (delta §B). Returns None until 2026-Q4 review."""
    if not ENABLE_CROSS_ORG_VERIFIER:
        return None
    del registryState
    orgs: set[str] = set()
    for row in skill.get("evidence") or []:
        if _typeOf(row) != "verifier-attestation":
            continue
        for cosigner in row.get("cosigners") or []:
            org = cosigner.get("org") if isinstance(cosigner, dict) else None
            if org:
                orgs.add(org)
    return len(orgs) >= 2


def checkSystemWideCap(registryState: Optional[dict] = None) -> Optional[bool]:
    """Feature-flagged OFF (delta §B). CI (I4) handles the hard cap."""
    if not ENABLE_SYSTEM_WIDE_CAP:
        return None
    if registryState is None:
        return None
    apexCount = registryState.get("systemWideApexCount", 0)
    return apexCount < 5


# ---------------------------------------------------------------------------
# Public API: passesSuiteApexGate
# ---------------------------------------------------------------------------


def passesSuiteApexGate(
    skill: dict,
    registryState: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
    shadowCorrections: bool = False,
) -> dict[str, Optional[bool]]:
    """Run the six active apex predicates plus the two OFF scaffolds.

    Returns a dict mapping predicate name -> True/False/None. None means the
    predicate is feature-flagged OFF (skipped, neither passing nor failing).

    The public boolean "is apex" is:
        all(v is True for v in d.values() if v is not None)
    """
    state = registryState or {}
    genericSkillMap = state.get("genericSkillMap")
    namedSkillMap = state.get("namedSkillMap")
    return {
        "aGradedOriginsGte5": checkAGradedOriginsGte5(skill, genericSkillMap, namedSkillMap),
        "sourceTenureDaysGte180AorS": checkSourceTenureDaysGte180AorS(
            skill, evaluationAtUTC=evaluationAtUTC, shadowCorrections=shadowCorrections,
        ),
        "directNestedSuiteGte1": checkDirectNestedSuiteGte1(skill, genericSkillMap),
        "depth2OnlyReachableGte1": checkDepth2OnlyReachableGte1(skill, state),
        "overallGradeS": checkOverallGradeS(
            skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
            benchmarkCatalog=benchmarkCatalog, shadowCorrections=shadowCorrections,
        ),
        "apexPromotionPrSigned": checkApexPromotionPrSigned(skill),
        "crossOrgVerifier": checkCrossOrgVerifier(skill, state),
        "systemWideCap": checkSystemWideCap(state),
    }


def isSuiteApex(passResult: dict[str, Optional[bool]]) -> bool:
    """True iff every active (non-None) predicate passes."""
    return all(v is True for v in passResult.values() if v is not None)


def checkUniqueImpossibleGate(
    skill: dict,
    registryState: Optional[dict] = None,
    *,
    evaluationAtUTC: Optional[datetime.datetime] = None,
    benchmarkCatalog: Optional[dict] = None,
    shadowCorrections: bool = False,
) -> dict[str, Optional[bool]]:
    """PROVISIONAL 6★ Unique Impossible gate (Yggdrasil II decision log Q9).

    The Unique-branch analogue of the Suite Apex gate. It is the Apex active-6
    predicate set **MINUS** ``directNestedSuiteGte1`` — a Unique skill is
    standalone, so the nested-suite structural requirement does not apply. That
    leaves five active predicates. For shape parity with
    :func:`passesSuiteApexGate`, the two feature-flagged-OFF scaffolds
    (``crossOrgVerifier``, ``systemWideCap``) are still included as ``None``.

    ◇ PROVISIONAL — formal ratification is deferred to a follow-up RFC
    (Yggdrasil III candidate, per decision log Q9). A passing result is NOT yet
    a canonical promotion authorization; treat it as advisory only.

    Returns a dict mapping predicate name -> True/False/None (None = skipped).
    The public boolean "is unique-impossible" mirrors :func:`isSuiteApex`::

        all(v is True for v in d.values() if v is not None)
    """
    state = registryState or {}
    genericSkillMap = state.get("genericSkillMap")
    namedSkillMap = state.get("namedSkillMap")
    return {
        "aGradedOriginsGte5": checkAGradedOriginsGte5(skill, genericSkillMap, namedSkillMap),
        "sourceTenureDaysGte180AorS": checkSourceTenureDaysGte180AorS(
            skill, evaluationAtUTC=evaluationAtUTC, shadowCorrections=shadowCorrections,
        ),
        # directNestedSuiteGte1 intentionally omitted — the defining difference
        # between Unique Impossible and Suite Apex (no nested-suite requirement).
        "depth2OnlyReachableGte1": checkDepth2OnlyReachableGte1(skill, state),
        "overallGradeS": checkOverallGradeS(
            skill, genericSkillMap, evaluationAtUTC=evaluationAtUTC,
            benchmarkCatalog=benchmarkCatalog, shadowCorrections=shadowCorrections,
        ),
        "apexPromotionPrSigned": checkApexPromotionPrSigned(skill),
        "crossOrgVerifier": checkCrossOrgVerifier(skill, state),
        "systemWideCap": checkSystemWideCap(state),
    }



# ---------------------------------------------------------------------------
# Public API: explainTrustMagnitude
# ---------------------------------------------------------------------------


def explainTrustMagnitude(
    skill: dict,
    genericSkillMap: Optional[dict] = None,
    namedSkillMap: Optional[dict] = None,
) -> str:
    """Return a human-readable explanation of how Trust Magnitude was computed.

    Mirrors computeTrustMagnitude step-by-step and annotates each row with
    its multiplier chain, inherit multiplier (when != 1.0), and contribution.

    Rows where inheritMultiplier != 1.0 are marked with a '^ inherited from
    <genericRef>' annotation so the caller can visually distinguish them from
    own-layer rows.

    Returns a plain-text string (no ANSI; suitable for testing and piping).
    """
    del namedSkillMap  # suiteRef contains the bounded repository identity.

    genericRef = skill.get("genericSkillRef") or ""
    rowsWithScores = _scoredEvidenceRows(skill, genericSkillMap)

    # Step 7: social cap + total
    socialTotal = 0.0
    nonSocialTotal = 0.0
    for row, score in rowsWithScores:
        if score is None:
            continue
        if _typeOf(row) == "social-signal":
            socialTotal += score
        else:
            nonSocialTotal += score
    socialCapped = min(socialTotal, 80.0)
    totalTM = nonSocialTotal + socialCapped

    # Derive grade
    distinctTypes = len({
        rowType
        for row, score in rowsWithScores
        if (rowType := _typeOf(row))
        and rowType != "fusion-recipe"
        and score is not None
        and score > 0.0
    })
    hasIndependentWitness = any(
        _isEligibleWitnessRow(row, score, skill)
        for row, score in rowsWithScores
    )
    grade = computeOverallTrustGrade(totalTM, distinctTypes, hasIndependentWitness)

    # Build the explanation string
    lines: list[str] = []
    lines.append(f"Trust Magnitude: {totalTM:.2f} (grade: {grade})")
    lines.append("")
    lines.append(f"Effective pool ({len(rowsWithScores)} rows):")

    for row, finalScore in rowsWithScores:
        rowType = _typeOf(row) or "unknown"
        source = (
            row.get("source")
            or row.get("url")
            or row.get("sourceUrl")
            or "(no source)"
        )
        lines.append(f"  {rowType}: {source}")

        if rowType == "fusion-recipe":
            lines.append("    structural provenance retained; TM contribution fixed at 0.00")
            lines.append(f"    = {(finalScore or 0.0):.2f}")
            lines.append("")
            continue

        # Recompute intermediate factors for display
        baseScore = computeArtifactScoreOrNone(row, genericSkillMap)
        if baseScore is None:
            lines.append("    null-on-derank (verifier deranked — excluded from sum)")
            lines.append("")
            continue

        weight = TYPE_WEIGHTS.get(rowType, 0.0)
        freshness = _freshnessFactor(row, rowType)

        rawMag = _rawMagnitudeForType(rowType, row, genericSkillMap)
        cap = TYPE_CAPS.get(rowType)
        if cap is not None:
            rawMag = min(rawMag, cap)

        # Creator multiplier + engagement ratio (social-signal only)
        creatorMult = 1.0
        engagementRatio = 1.0
        if rowType == "social-signal":
            creatorMult = float(row.get("creatorMultiplier", 1.0))
            if "engagementRatio" in row:
                engagementRatio = float(row["engagementRatio"])
            elif "likes" in row or "comments" in row:
                rawViews = float(row.get("views", 0) or 0)
                if rawViews > 0:
                    rawLikes = float(row.get("likes", 0) or 0)
                    rawComments = float(row.get("comments", 0) or 0)
                    engagementRatio = min(1.5, (rawLikes + rawComments * 5.0) / rawViews * 50.0)

        inheritMult = _inheritMultiplierFor(row, skill)

        # github-stars-own adoption is already calibrated in rawMag.
        factorParts = [
            f"base {rawMag:.2f}",
            f"x weight {weight}",
            f"x freshness {freshness:.2f}",
        ]
        if rowType == "social-signal":
            factorParts.append(f"x creator {creatorMult}")
            factorParts.append(f"x engagement {engagementRatio:.2f}")

        if inheritMult != 1.0:
            inheritNote = (
                f"x inheritMultiplier {inheritMult:.2f}"
                f" [^ inherited from {genericRef or 'generic'}]"
            )
            factorParts.append(inheritNote)

        # Plateau factor: reverse-engineer from finalScore vs baseScore*inheritMult
        plateauFactor = None
        prePlateau = baseScore * inheritMult
        if prePlateau > 0 and finalScore is not None:
            ratio = finalScore / prePlateau
            if abs(ratio - 1.0) > 0.001:
                plateauFactor = ratio

        lines.append("    " + " ".join(factorParts))
        if plateauFactor is not None:
            lines.append(f"    x plateau {plateauFactor:.2f}")
        if finalScore is not None:
            lines.append(f"    = {finalScore:.2f}")
        lines.append("")

    if socialTotal > 80.0:
        lines.append(f"  [social-signal A-cap applied: {socialTotal:.2f} -> 80.00]")
        lines.append("")

    capstoneRef = componentSuiteRef(skill, genericSkillMap)
    suiteRepositoryTotal = sum(
        score or 0.0
        for row, score in rowsWithScores
        if capstoneRef is not None and _isSuiteRootRepositoryEvidence(row, skill, capstoneRef)
    )
    if suiteRepositoryTotal > 0.0:
        lines.append(
            "  [suite component repository baseline: "
            f"{suiteRepositoryTotal:.2f} / {SUITE_COMPONENT_REPOSITORY_CAP:.2f} TM]"
        )
        lines.append("")

    lineageRepos = lineageRepositories(skill)
    if lineageRepos:
        lines.append(
            "  [declared repository lineage, one github-stars-own source: "
            + ", ".join(sorted(lineageRepos)) + "]"
        )
        lines.append("")

    return "\n".join(lines)

__all__ = [
    "computeArtifactScore",
    "computeArtifactScoreOrNone",
    "computeTrustMagnitude",
    "computeOverallTrustGrade",
    "computeOverallTrustGradeFromSkill",
    "explainTrustMagnitude",
    "passesSuiteApexGate",
    "isSuiteApex",
    "checkUniqueImpossibleGate",
    "enforceAntiAutoMint",
    "checkAGradedOriginsGte5",
    "checkSourceTenureDaysGte180AorS",
    "checkDirectNestedSuiteGte1",
    "checkDepth2OnlyReachableGte1",
    "checkOverallGradeS",
    "checkApexPromotionPrSigned",
    "checkCrossOrgVerifier",
    "checkSystemWideCap",
    "GRADE_S_FLOOR",
    "GRADE_A_FLOOR",
    "GRADE_B_FLOOR",
    "GRADE_C_FLOOR",
    "SELF_PRODUCIBLE_TYPES",
    "INDEPENDENT_S_WITNESS_TYPES",
    "SUITE_COMPONENT_REPOSITORY_CAP",
    "LINEAGE_SOURCE_TYPES",
    "lineageRepositories",
    "sourceKey",
    "componentSuiteRef",
]
