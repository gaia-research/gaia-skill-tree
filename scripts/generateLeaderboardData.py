#!/usr/bin/env python3
"""Generate Trust Ledger JSON for the public /trust/ledger/ page.

Writes ``docs/graph/ledger/data.json`` containing:

    {
      "version":   "<gaia.json version>",
      "generatedAt": "<ISO 8601 UTC>",
      "rows": [ { skillId, tm, grade, currentStars, mayStars, juneStars, g7Stars, flag, apexResults, branch }, ... ],
      "summary": { total, S, A, B, C, ungraded, floor, up }
    }

Run:
    python scripts/generateLeaderboardData.py
    python scripts/generateLeaderboardData.py --out path/to/data.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "src"))

# Reuse existing logic from inspectTrustMagnitude.
# Importing the inspector must not replace or close the caller\'s stdout.
from scripts.inspectTrustMagnitude import (  # noqa: E402
    NAMED_DIR,
    NODES_DIR,
    buildMaps,
    effectiveRank,
    loadAllNamedSkills,
)
from gaia_cli.trustMagnitude import (  # noqa: E402
    computeOverallTrustGrade,
    computeOverallTrustGradeFromSkill,
    computeTrustMagnitude,
    computeTrustMagnitudeByType,
    clampLevelToGrade,
    passesSuiteApexGate,
)
from gaia_cli.taxonomy import branchFor  # noqa: E402
from gaia_cli.redaction import is_redacted  # noqa: E402

DEFAULT_OUT = REPO_ROOT / "docs" / "graph" / "ledger" / "data.json"
GAIA_JSON = REPO_ROOT / "registry" / "gaia.json"
SKILL_TREES_DIR = REPO_ROOT / "skill-trees"

# G7 cutover — anything before this date is "May meta" (pre-G7), at/after is "June meta".
G7_CUTOVER = "2026-06-18T12:54:50Z"


def readGaiaVersion() -> str:
    try:
        gj = json.loads(GAIA_JSON.read_text(encoding="utf-8"))
        return gj.get("version") or ""
    except Exception:
        return ""


def buildMayStarsMap() -> dict[str, str]:
    """Walk every skill-tree.json and return {skillId: mayStars}.

    mayStars is the level that was current on the G7 cutover date — i.e. the
    latest levelHistory entry with achievedAt < cutover, or the unlockedAt level
    if no earlier history exists. Skills with no user-tree entry are absent from
    the map; callers should fall back to current registry stars in that case.
    """
    out: dict[str, str] = {}
    if not SKILL_TREES_DIR.exists():
        return out
    for tree in sorted(SKILL_TREES_DIR.glob("*/skill-tree.json")):
        try:
            data = json.loads(tree.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"warning: skipping unreadable skill tree {tree}: {exc}", file=sys.stderr)
            continue
        for s in data.get("unlockedSkills", []) or []:
            sid = s.get("skillId")
            if not sid:
                continue
            history = s.get("levelHistory") or []
            # Find the latest event before the G7 cutover
            beforeCutover = [h for h in history
                             if isinstance(h, dict)
                             and h.get("achievedAt", "") < G7_CUTOVER]
            if beforeCutover:
                # Use the latest entry — the "level" field of a history entry
                # is the level *attained* by that event, so it's still current
                # at the cutover instant.
                latest = max(beforeCutover, key=lambda h: h.get("achievedAt", ""))
                out[sid] = latest.get("level") or s.get("level") or ""
            elif s.get("unlockedAt", "") < G7_CUTOVER:
                # Registered before cutover with no history — current level
                # was set at register time and held through the cutover.
                out[sid] = s.get("level") or ""
            # else: registered after cutover → no May value
    return out


def buildRows() -> list[dict]:
    from publication_context import evaluation_datetime_from_env
    evaluation_at_utc = evaluation_datetime_from_env()
    mergedMap, namedSkillMap = buildMaps()
    skills = loadAllNamedSkills()
    if evaluation_at_utc is not None:
        from publication_context import project_suite_metadata
        project_suite_metadata(mergedMap, REPO_ROOT)
        project_suite_metadata(namedSkillMap, REPO_ROOT)
        project_suite_metadata({skill["id"]: skill for skill in skills}, REPO_ROOT)
    apexState = {"genericSkillMap": mergedMap, "namedSkillMap": namedSkillMap}
    # Origin is derived (gaia_cli.origin), never read from frontmatter; frozen
    # skills keep their locked TM and grade (gaia_cli.frozen).
    from gaia_cli.frozen import frozenLock, registryFrozenIds
    from gaia_cli.origin import contenderPool, registryOrigins
    holders = registryOrigins(contenderPool(REPO_ROOT, mergedMap))
    frozen = registryFrozenIds(skills, REPO_ROOT)
    mayStarsMap = buildMayStarsMap()

    rows: list[dict] = []
    for fm in skills:
        currentStars = fm.get("level") or fm.get("rank") or "?"
        if is_redacted(currentStars):
            continue

        skillId = fm.get("id") or "unknown"
        tm = computeTrustMagnitude(fm, mergedMap, evaluationAtUTC=evaluation_at_utc)
        typeBreakdown = computeTrustMagnitudeByType(fm, mergedMap, evaluationAtUTC=evaluation_at_utc)
        origin = skillId in holders.get(fm.get("genericSkillRef"), frozenset())
        locked = frozenLock(fm) if skillId in frozen else None
        if locked is not None:
            tm, grade = locked
        elif evaluation_at_utc is None:
            grade = computeOverallTrustGradeFromSkill(fm, mergedMap)
        else:
            from gaia_cli.trustMagnitude import _countDistinctEvidenceTypes, _hasEligibleIndependentWitness
            grade = computeOverallTrustGrade(
                tm, _countDistinctEvidenceTypes(fm, mergedMap, evaluationAtUTC=evaluation_at_utc),
                _hasEligibleIndependentWitness(fm, mergedMap, evaluationAtUTC=evaluation_at_utc),
            )
        g7Stars, flag = effectiveRank(grade, currentStars)
        # FD-7 (Yggdrasil IV): publish the same grade-clamped level as the named
        # index. The stored level stays in storedStars for transparency. A frozen
        # skill is exempt from the clamp and publishes its stored level.
        storedStars = currentStars
        from publication_context import rehearsal_context_from_env
        if rehearsal_context_from_env() is None:
            currentStars = clampLevelToGrade(storedStars, grade, frozen=skillId in frozen)
        if is_redacted(currentStars):
            continue
        # May meta = stars on the eve of G7 cutover (pre-ratification).
        # June meta = current stars after G7 ratification (which is what
        # `currentStars` already is).
        mayStars = mayStarsMap.get(skillId, storedStars)

        apexResults = None
        if grade == "S":
            apexResults = passesSuiteApexGate(fm, apexState, evaluationAtUTC=evaluation_at_utc)

        # Branch fork ('standard'|'suite'|'unique') — canonical read-time
        # derivation (gaia_cli.taxonomy.branchFor). Ships in the row so the
        # ledger can color Unique-branch star badges in copper/ember rather
        # than Suite gold (EPIC #1002). NEVER read from a stored type field.
        branch = branchFor(fm)

        rows.append({
            "skillId":      skillId,
            "tm":           round(tm, 2),
            "grade":        grade,
            "currentStars": currentStars,   # displayed (grade-clamped) level
            "storedStars":  storedStars,    # frontmatter level, pre-clamp
            "mayStars":     mayStars,
            "juneStars":    currentStars,
            "g7Stars":      g7Stars,        # kept for backward compat
            "flag":         flag,
            "apexResults":  apexResults,
            "typeBreakdown": typeBreakdown,
            "origin":       origin,
            "branch":       branch,
        })

    rows.sort(key=lambda r: (-r["tm"], r["skillId"]))
    return rows


def buildSummary(rows: list[dict]) -> dict:
    total = len(rows)
    counts = {g: 0 for g in ("S", "A", "B", "C", "ungraded")}
    for r in rows:
        g = r.get("grade")
        if g in counts:
            counts[g] += 1
    floors = sum(1 for r in rows if r.get("flag") == "[floor]")
    ups = sum(1 for r in rows if r.get("flag") == "[up]")
    return {
        "total":    total,
        "S":        counts["S"],
        "A":        counts["A"],
        "B":        counts["B"],
        "C":        counts["C"],
        "ungraded": counts["ungraded"],
        "floor":    floors,
        "up":       ups,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate /trust/ledger/ data.json")
    parser.add_argument("--out", metavar="PATH", default=str(DEFAULT_OUT),
                        help=f"Output path (default: {DEFAULT_OUT.relative_to(REPO_ROOT)})")
    args = parser.parse_args()

    from publication_context import evaluation_at_utc_from_env
    evaluation_at_utc = evaluation_at_utc_from_env()
    print(f"Loading skill maps from {NODES_DIR.relative_to(REPO_ROOT)} + {NAMED_DIR.relative_to(REPO_ROOT)}...")
    rows = buildRows()
    summary = buildSummary(rows)

    # Preserve the named-index snapshot\'s redacted standing for holders that
    # cannot appear as named leaderboard rows (e.g. awakened 1★ Origins).
    from gaia_cli.origin import publicOriginStandings
    named_index = json.loads((REPO_ROOT / "registry" / "named-skills.json").read_text(encoding="utf-8"))
    standings = publicOriginStandings(named_index.get("buckets", {}))
    payload = {
        "originStandings": standings,
        "version":     readGaiaVersion(),
        "generatedAt": (evaluation_at_utc or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "summary":     summary,
        "rows":        rows,
    }

    outPath = Path(args.out)
    outPath.parent.mkdir(parents=True, exist_ok=True)
    outPath.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Wrote {outPath.relative_to(REPO_ROOT) if outPath.is_relative_to(REPO_ROOT) else outPath}")
    print(f"  total={summary['total']} | S={summary['S']} A={summary['A']} B={summary['B']} C={summary['C']} ungraded={summary['ungraded']}")
    print(f"  rank-floor={summary['floor']} | implied-promotions={summary['up']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
