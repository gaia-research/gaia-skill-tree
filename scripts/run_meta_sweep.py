#!/usr/bin/env python3
"""Gaia Meta Sweep Runner — Whole-registry audit against META.md.

Runs 13 parallel/concurrent audit dimensions:
  1. star-bar           — 3★+ named skills missing links.github or non-blob
                          (suite roots: judged by their components, #2635)
  2. liveness           — concurrent URL checking for dead links (404/error)
  3. origin-attribution — public projection consistency with automatic Origin (gaia_cli.origin)
  4. unbacked-star      — level exceeds Trust Magnitude grade ceiling
  5. brand-coupled      — generic IDs containing brand/vendor names
  6. heavy-deps         — 3★+ named skills with heavyweight deps
  7. installability     — 3★+ non-suite skills with installable: false or missing install
  8. placeholder-bodies — named skills whose body is empty, or still holds the
                          `gaia dev add` template's placeholder line (#2636)
  9. testuser-timelines — testuser mock fixtures in timelines/evaluators
 10. origin-cluster     — the bucket's first entry (Origin, rank, id; META §6.1) has lower
                           Trust Magnitude than another implementation of the same generic
 11. unique-isolation   — unique branch validation
 12. grade-mismatch     — evidence row declared grade vs calculated score
 13. product-attribution — named skill body documents a specific third-party
                           tool with no credit to that tool's actual maker
                           (curated map, see scripts/check_product_attribution.py)

This runner is the deterministic Survey phase of the ``/gaia-meta-sweep`` skill
plus a well-formedness filter. It does NOT perform the skill's Appraise, Fuse,
Propose or adversarial Verify phases; every artifact it writes says so and is
labelled ``PARTIAL META AUDIT`` (issue #2701).

Produces (``--out-dir`` defaults to ``docs/meta/reports``, ``--report-slug``
defaults to ``<YYYY-MM-DD>-meta-audit``):
  - <out-dir>/<report-slug>.findings.json
  - <out-dir>/<report-slug>.html

An existing report is never overwritten unless its slug is passed explicitly.
Run ``python scripts/run_meta_sweep.py --help`` for the options.
"""

import argparse
import html
import collections
import concurrent.futures
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import yaml

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from gaia_cli.frontmatter import splitRecordFences  # noqa: E402

# Grade floors for the report table come from the engine, never literals.
from gaia_cli.trustMagnitude import (  # noqa: E402
    GRADE_A_FLOOR, GRADE_B_FLOOR, GRADE_C_FLOOR, GRADE_S_FLOOR,
)

GRADE_MISMATCH_NOT_RUN = (
    "not run: grade re-derivation needs the full evidence computation (TM, distinct "
    "scoring types, independent witness); that is Appraise work, run `gaia steward scan`"
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_product_attribution import TOOL_MAKER_MAP, evidence_text, is_attributed

GRADE_MAX_STARS = {
    "S": 6,
    "A": 4,
    "B": 3,
    "C": 2,
    "ungraded": 1,
}

# The line `gaia dev add` writes under ## Installation (commands/dev/build.py).
PLACEHOLDER_LINE = "Add installation instructions here."


def placeholderBodyFindings(named):
    """Dimension 8: bodies that are empty or still hold the template's placeholder line.

    Only a line that is the placeholder and nothing else counts, so prose that
    quotes it is not flagged. Report only: the finding is P3 and changes nothing.
    """
    found = []
    for skillId, item in named.items():
        lines = [line.strip() for line in item["body"].splitlines() if line.strip()]
        rest = [line for line in lines if line != PLACEHOLDER_LINE]
        if rest in ([], ["## Installation"]):
            reason = "Skill documentation body is an empty scaffold stub (lacks ## Overview and operational specification)"
            action = "Author concrete usage documentation and operational guidance"
        elif len(rest) < len(lines):
            reason = f"Skill documentation body still holds the template placeholder line '{PLACEHOLDER_LINE}'"
            action = "Replace the placeholder with real instructions (`gaia dev update-named <id> --installation-file <path>`)"
        else:
            continue
        found.append({
            "target": skillId,
            "priority": "P3",
            "reason": reason,
            "suggestedAction": action,
            "sources": [item["path"]],
        })
    return found


def parse_star(level_str):
    if not level_str:
        return 0
    if "★" in level_str:
        try:
            return int(level_str.split("★")[0].strip())
        except ValueError:
            return 0
    return 0

def load_registry():
    nodes = {}
    for path in glob.glob(os.path.join(REPO_ROOT, "registry", "nodes", "**", "*.json"), recursive=True):
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            nodes[d["id"]] = d

    named = {}
    for path in glob.glob(os.path.join(REPO_ROOT, "registry", "named", "**", "*.md"), recursive=True):
        with open(path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        frontmatter, body = splitRecordFences(content, path)
        if frontmatter is None:
            continue
        data = yaml.safe_load(frontmatter)
        if not isinstance(data, dict) or "id" not in data:
            continue
        named[data["id"]] = {
            "meta": data,
            "body": body.strip(),
            "path": os.path.relpath(path, REPO_ROOT),
        }
    return nodes, named

def check_liveness(urls_to_check, max_workers=20, timeout=6):
    headers = {"User-Agent": "Gaia-Meta-Sweep/1.0"}
    def probe(item):
        url, target, kind = item
        req = urllib.request.Request(url, headers=headers, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return (url, target, kind, resp.status, None)
        except urllib.error.HTTPError as e:
            if e.code in (403, 405):  # HEAD rejected, fallback GET
                try:
                    req_get = urllib.request.Request(url, headers=headers, method="GET")
                    with urllib.request.urlopen(req_get, timeout=timeout) as resp:
                        return (url, target, kind, resp.status, None)
                except urllib.error.HTTPError as e2:
                    return (url, target, kind, e2.code, str(e2.reason))
                except Exception as e2:
                    return (url, target, kind, None, str(e2))
            return (url, target, kind, e.code, str(e.reason))
        except Exception as e:
            return (url, target, kind, None, str(e))

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(probe, urls_to_check))
    return results

_FROZEN_IDS = None


def is_skill_frozen(data: dict) -> bool:
    """Frozen per the one definition in gaia_cli.frozen (self or through a frozen suite)."""
    from gaia_cli.frozen import isSelfFrozen

    if _FROZEN_IDS is not None:
        return data.get("id") in _FROZEN_IDS
    return isSelfFrozen(data)

def originClusterFindings(named, tmById=None, gradeById=None):
    """Origin-ordering review findings for multi-implementation generics (META §6.1).

    The featured implementation is DERIVED, never stored: ``registry/nodes/**``
    carries no such field and the old "none designated" check flagged every
    multi-child cluster (ADJ-180 / F73). The featured implementation of a generic
    is the first entry of its named bucket under
    ``generateNamedIndex.originFirstSortKey`` (Origin first, then rank descending,
    id), over ``status: named`` skills: its first-listed implementation.

    A cluster is only flagged when that first-listed implementation's Trust
    Magnitude is LOWER than another implementation's. A
    finding means rank outweighs a higher Trust Magnitude in the display order.
    It is a review item (rank / Origin ordering), not a missing field: never
    write an ordering field into registry/nodes (programmatic-first policy).

    ``tmById`` and ``gradeById`` map named skill id -> live Trust Magnitude and
    live Overall Trust Grade. An omitted map is recomputed with the Trust
    Magnitude engine over the merged registry map, exactly as
    ``gaia_cli.origin.contenderMerit`` does, so the published level and Origin
    eligibility here match ``origin.py`` and the named index. The stored
    ``overallTrustGrade`` cache is never read: a stale or missing cache would
    pick a different Origin. Frozen skills use their locked TM and grade. If the
    engine is unavailable no cluster is flagged.
    """
    from generateNamedIndex import originFirstSortKey
    from gaia_cli.frozen import frozenLock, registryFrozenIds, requireFrozenLocks
    from gaia_cli.origin import deriveBucketOrigins, publishedLevelNumber

    clusters = collections.defaultdict(list)
    for item in named.values():
        meta = item["meta"]
        gen = meta.get("genericSkillRef")
        if gen and meta.get("status", "named") == "named":
            clusters[gen].append((meta, item["path"]))
    clusters = {g: v for g, v in clusters.items() if len(v) >= 2}
    if not clusters:
        return []

    metas = [item["meta"] for item in named.values()]
    frozen = registryFrozenIds(metas, REPO_ROOT)
    requireFrozenLocks(metas, frozen)

    if tmById is None or gradeById is None:
        try:
            from gaia_cli.registryMaps import buildMergedSkillMap
            from gaia_cli.trustMagnitude import computeOverallTrustGradeFromSkill, computeTrustMagnitude
            merged = buildMergedSkillMap(REPO_ROOT)
            live = [meta for members in clusters.values() for meta, _ in members if meta["id"] not in frozen]
            if tmById is None:
                tmById = {
                    meta["id"]: round(float(computeTrustMagnitude(merged.get(meta["id"], meta), merged)), 2)
                    for meta in live
                }
            if gradeById is None:
                gradeById = {
                    meta["id"]: computeOverallTrustGradeFromSkill(merged.get(meta["id"], meta), merged) or "ungraded"
                    for meta in live
                }
        except Exception as exc:  # engine unavailable -> never guess an ordering
            print(f"  origin-cluster skipped: Trust Magnitude unavailable ({exc})")
            return []

    out = []
    for gen in sorted(clusters):
        members = clusters[gen]

        candidates = {}
        for meta, _path in members:
            sid = meta["id"]
            if sid in frozen:
                tm, grade = frozenLock(meta)  # validated above; do not fall back to live data
            else:
                tm, grade = tmById.get(sid, 0.0), gradeById.get(sid) or "ungraded"
            level = publishedLevelNumber(meta.get("level"), grade, frozen=sid in frozen)
            candidates[sid] = {"id": sid, "levelNumber": level, "tm": tm}
        holders = deriveBucketOrigins(candidates.values())

        def sortKey(member):
            sid = member[0]["id"]
            return originFirstSortKey({"id": sid, "level": candidates[sid]["levelNumber"], "origin": sid in holders})

        def meritTm(member):
            return candidates[member[0]["id"]]["tm"]

        lead, leadPath = min(members, key=sortKey)
        best = max(members, key=lambda m: (meritTm(m), m[0]["id"]))
        leadTm = candidates[lead["id"]]["tm"]
        bestTm = meritTm(best)
        if leadTm < bestTm:
            out.append({
                "target": gen,
                "priority": "P3",
                "reason": (
                    f"First-listed implementation '{lead['id']}' ({lead.get('level')}, TM {leadTm:.2f}) has lower Trust "
                    f"Magnitude than '{best[0]['id']}' ({best[0].get('level')}, TM {bestTm:.2f}) among "
                    f"{len(members)} implementations of '{gen}'"
                ),
                "suggestedAction": (
                    "Review rank / Origin ordering for this bucket (META §6.1). The featured implementation "
                    "is derived from Origin, rank and id; do not write an ordering field into registry/nodes."
                ),
                "sources": [leadPath, best[1]],
            })
    return out


def originProjectionFindings(projection, holders):
    """Compare public current Origin, never require legacy source-flag rewrites."""
    from collections import defaultdict

    published = defaultdict(set)
    for ref, entries in projection.get("buckets", {}).items():
        published[ref].update(entry["id"] for entry in entries if entry.get("origin"))
    for entry in projection.get("awaitingClassification", []):
        if entry.get("origin") and entry.get("genericSkillRef"):
            published[entry["genericSkillRef"]].add(entry["id"])
    return [
        {"target": ref, "priority": "P1",
         "reason": f"Public Origin holders {sorted(published[ref])} differ from automatic holders {sorted(holders.get(ref, []))}",
         "suggestedAction": "Regenerate the derived public projection; preserve historical source attribution and frozen bytes.",
         "sources": ["docs/graph/named/index.json"]}
        for ref in sorted(set(published) | set(holders))
        if published[ref] != set(holders.get(ref, []))
    ]


def filterFrozenMutationFindings(findings, protected):
    """Keep observations, never recommend changing a frozen canonical record."""
    return {
        dimension: [item for item in items
                    if dimension == "liveness" or item.get("target") not in protected]
        for dimension, items in findings.items()
    }


DEFAULT_OUT_DIR = os.path.join(REPO_ROOT, "docs", "meta", "reports")

# What this deterministic runner covers, per phase of the /gaia-meta-sweep skill.
PHASE_COVERAGE = {
    "survey": "set per run from the dimension coverage",
    "appraise": (
        "not covered: no per-skill stored-vs-computed rank delta, Origin review or "
        "evidence re-appraisal; run `gaia steward scan` (TrustCalibrationDriftSensor) "
        "for the canonical appraisal"
    ),
    "fuse": "not covered: Semantic Fusion candidates (META §6.2) are agent work in the skill",
    "propose": "not covered: new generic proposals (META §1) are agent work in the skill",
    "verify": (
        "not covered: findings passed a well-formedness filter only; no independent "
        "refutation (skill Phase 5) was run, so no precision figure is claimed"
    ),
}


def parseArgs(argv=None):
    parser = argparse.ArgumentParser(
        prog="run_meta_sweep.py",
        description=(
            "Deterministic Survey phase of /gaia-meta-sweep: run the 13 audit "
            "dimensions over the registry and write a PARTIAL META AUDIT report."
        ),
    )
    parser.add_argument(
        "--report-slug",
        default=None,
        help="report file stem under --out-dir (default: <YYYY-MM-DD>-meta-audit, UTC). "
             "Passing it explicitly is the only way to overwrite an existing report.",
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help="directory for the .findings.json and .html; a relative path is resolved "
             "against the current directory (default: <repo>/docs/meta/reports)",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="run the sweep and print the summary, but write no files",
    )
    parser.add_argument(
        "--skip-liveness",
        action="store_true",
        help="skip the network liveness dimension (recorded as skipped in the coverage block)",
    )
    return parser.parse_args(argv)


def reportPaths(outDir, slug):
    base = os.path.abspath(outDir)
    return (
        os.path.join(base, f"{slug}.findings.json"),
        os.path.join(base, f"{slug}.html"),
    )


def utcNow():
    return datetime.datetime.now(datetime.timezone.utc)


def githubLink(data: dict) -> str:
    links = data.get("links")
    return links.get("github", "") if isinstance(links, dict) else ""


def unsatisfiedSuiteComponents(skillId, named, isFrozen=lambda data: False, ancestors=()):
    """Leaf components of a suite that lack a concrete ``blob/`` link.

    A suite root needs no ``links.github`` of its own (CLAUDE.md § Curation
    Guidelines; ``_preflight_starbar_blob_link`` exempts it the same way): each
    component carries its own ``blob/branch/subpath`` link instead. Nested
    suites are expanded; a cycle or an unknown component is reported, never
    followed forever. ``ancestors`` is the expansion path, so a component shared
    by two sibling suites is not mistaken for a cycle. Frozen components are
    left alone (the sweep never recommends changing a frozen record), and each
    component is reported once even when several nested suites reach it.
    """
    path = (*ancestors, skillId)
    missing = []
    for componentId in named[skillId]["meta"].get("suiteComponents") or []:
        component = named.get(componentId)
        if component is None:
            missing.append(f"{componentId} (not a named record)")
        elif isFrozen(component["meta"]):
            continue
        elif componentId in path:
            missing.append(f"{componentId} (suite cycle)")
        elif component["meta"].get("suiteComponents"):
            missing.extend(unsatisfiedSuiteComponents(componentId, named, isFrozen, path))
        elif "blob/" not in githubLink(component["meta"]):
            missing.append(f"{componentId} (links.github {githubLink(component['meta']) or 'missing'})")
    return list(dict.fromkeys(missing))


def starBarFindings(named, isFrozen):
    """Star Bar (META §2.4): 3★+ named skills need a concrete ``blob/`` install link.

    A non-suite skill needs its own ``links.github`` blob URL. A suite root is
    satisfied by its components (Issue #2635), whether or not it carries a link.
    """
    results = []
    for skillId, item in named.items():
        data = item["meta"]
        if isFrozen(data):
            continue
        stars = parse_star(data.get("level", ""))
        if stars < 3:
            continue
        gh = githubLink(data)
        if data.get("suiteComponents"):
            missing = unsatisfiedSuiteComponents(skillId, named, isFrozen)
            if missing:
                results.append({
                    "target": skillId,
                    "priority": "P1",
                    "reason": f"{stars}★ suite root has components without a concrete blob/ link: {', '.join(missing)}",
                    "suggestedAction": "Point each component's links.github at its SKILL.md blob URL",
                    "sources": [item["path"]],
                })
        elif not gh:
            results.append({
                "target": skillId,
                "priority": "P1",
                "reason": f"{stars}★ skill has no links.github",
                "suggestedAction": "Add canonical SKILL.md blob URL or demote to 1★",
                "sources": [item["path"]],
            })
        elif "blob/" not in gh:
            results.append({
                "target": skillId,
                "priority": "P1",
                "reason": f"{stars}★ non-suite component links.github does not point to a concrete blob/ path: {gh}",
                "suggestedAction": "Update link to point to concrete SKILL.md blob URL",
                "sources": [item["path"]],
            })
    return results


def run_meta_sweep(argv=None):
    args = parseArgs(argv)
    auditMoment = utcNow().replace(microsecond=0)
    slugExplicit = args.report_slug is not None
    slug = args.report_slug if slugExplicit else f"{auditMoment.date().isoformat()}-meta-audit"
    if not slug or os.sep in slug or "/" in slug or slug.startswith("."):
        print(f"error: --report-slug must be a plain file stem, got {slug!r}", file=sys.stderr)
        return 2
    jsonPath, htmlPath = reportPaths(args.out_dir, slug)
    if not args.no_write and not slugExplicit:
        existing = [path for path in (jsonPath, htmlPath) if os.path.exists(path)]
        if existing:
            print(
                "error: refusing to overwrite an existing report: "
                + ", ".join(existing)
                + ". Pass --report-slug explicitly to overwrite it, or choose another slug.",
                file=sys.stderr,
            )
            return 2

    print("=== Gaia Meta Sweep Audit ===")
    nodes, named = load_registry()
    print(f"Loaded {len(nodes)} generic nodes and {len(named)} named skills.")
    global _FROZEN_IDS
    from gaia_cli.frozen import registryFrozenIds
    _FROZEN_IDS = registryFrozenIds((item["meta"] for item in named.values()), REPO_ROOT)

    findings = collections.defaultdict(list)

    # Each dimension is marked covered only after its block actually ran, so a
    # dimension that dies or is gated can never be reported as covered (#2701).
    dimensionsRan = set()

    # 1. Star Bar
    print("Dimension 1: Star Bar...")
    findings["star-bar"].extend(starBarFindings(named, is_skill_frozen))
    dimensionsRan.add("star-bar")
    # 2. Liveness
    print("Dimension 2: Evidence & Source Liveness...")
    url_items = set()
    for skill_id, item in named.items():
        data = item["meta"]
        gh = data.get("links", {}).get("github", "") if isinstance(data.get("links"), dict) else ""
        if gh and gh.startswith("http"):
            url_items.add((gh, skill_id, "links.github"))
        for ev in data.get("evidence", []):
            if isinstance(ev, dict) and ev.get("url") and ev["url"].startswith("http"):
                url_items.add((ev["url"], skill_id, ev.get("type", "evidence")))

    liveness_results = [] if args.skip_liveness else check_liveness(list(url_items), max_workers=25, timeout=6)
    for url, target, kind, code, err in liveness_results:
        if code in (404, 410):
            findings["liveness"].append({
                "target": target,
                "priority": "P1",
                "reason": f"Dead evidence/source URL ({kind}): HTTP {code} on {url}",
                "suggestedAction": "Repair broken upstream link or excise dead evidence row",
                "sources": [url],
            })
        elif code is None and err and ("nodename nor servname" in str(err) or "Name or service not known" in str(err)):
            findings["liveness"].append({
                "target": target,
                "priority": "P1",
                "reason": f"Unresolvable domain for {kind}: {url} ({err})",
                "suggestedAction": "Excise dead domain source",
                "sources": [url],
            })

    dimensionsRan.add("liveness")
    # 3. Origin Attribution (META §4.1)
    print("Dimension 3: Origin Attribution...")
    # Compare the public projection with the rule. Legacy source flags are
    # historical attribution, not values to repair or manual assignments.
    from gaia_cli.origin import contenderPool, registryOrigins
    from gaia_cli.registryMaps import buildMergedSkillMap
    holders = registryOrigins(contenderPool(REPO_ROOT, buildMergedSkillMap(REPO_ROOT)))
    projection_path = os.path.join(REPO_ROOT, "docs/graph/named/index.json")
    try:
        with open(projection_path, encoding="utf-8") as source:
            projection = json.load(source)
    except (OSError, ValueError) as exc:
        findings["origin-attribution"].append({
            "target": "origin-projection", "priority": "P1",
            "reason": f"Public Origin projection unavailable: {exc}",
            "suggestedAction": "Regenerate and verify the public projection; no source attribution change.",
            "sources": [projection_path],
        })
    else:
        findings["origin-attribution"].extend(originProjectionFindings(projection, holders))

    dimensionsRan.add("origin-attribution")
    # 4. Unbacked Star (Level > TM Grade)
    print("Dimension 4: Unbacked Star...")
    for skill_id, item in named.items():
        data = item["meta"]
        stars = parse_star(data.get("level", ""))
        grade = data.get("overallTrustGrade", "ungraded")
        tm = float(data.get("trustMagnitude", 0.0))
        max_stars = GRADE_MAX_STARS.get(grade, 1)
        if stars > max_stars:
            findings["unbacked-star"].append({
                "target": skill_id,
                "priority": "P1",
                "reason": f"Level {data.get('level')} exceeds TM Grade {grade} ceiling (max {max_stars}★, TM {tm:.2f})",
                "suggestedAction": f"Calibrate level down to {max_stars}★ or ingest verified independent witness evidence",
                "sources": [item["path"]],
            })

    dimensionsRan.add("unbacked-star")
    # 5. Brand-Coupled Generics (META §1, §2.4)
    print("Dimension 5: Brand Coupling...")
    brand_keywords = [
        "docker", "github", "aws", "openai", "anthropic", "figma", "react", "nextjs",
        "vue", "angular", "supabase", "postgres", "redis", "vercel", "cloudflare",
        "stripe", "slack", "discord", "notion", "linear", "firecrawl", "sentry", "datadog",
        "kubernetes", "k8s"
    ]
    for nid, node in nodes.items():
        parts = nid.split("-")
        for b in brand_keywords:
            if b in parts:
                findings["brand-coupled"].append({
                    "target": nid,
                    "priority": "P2",
                    "reason": f"Generic skill node '{nid}' is brand-coupled to vendor/product '{b}'",
                    "suggestedAction": f"Rename to vendor-neutral abstract capability (META §1)",
                    "sources": [f"registry/nodes/{node.get('type', 'generic')}/{nid}.json"],
                })
                break

    dimensionsRan.add("brand-coupled")
    # 6. Heavy Dependencies / Niche Integrations
    print("Dimension 6: Heavy Dependencies...")
    for skill_id, item in named.items():
        data = item["meta"]
        desc = (data.get("description", "") + " " + item["body"]).lower()
        stars = parse_star(data.get("level", ""))
        if stars >= 3 and any(w in desc for w in ["heavyweight", "requires root", "proprietary hardware", "cuda-only"]):
            findings["heavy-deps"].append({
                "target": skill_id,
                "priority": "P3",
                "reason": f"3★+ skill mentions heavyweight or restrictive environment requirements",
                "suggestedAction": "Verify sandbox compatibility and note environment constraints in prerequisites",
                "sources": [item["path"]],
            })

    dimensionsRan.add("heavy-deps")
    # 7. Installability (META §2.4)
    print("Dimension 7: Installability...")
    for skill_id, item in named.items():
        data = item["meta"]
        if is_skill_frozen(data):
            continue
        stars = parse_star(data.get("level", ""))
        is_suite = bool(data.get("suiteComponents"))
        if stars >= 3 and not is_suite:
            if data.get("installable") is False:
                findings["installability"].append({
                    "target": skill_id,
                    "priority": "P1",
                    "reason": f"{stars}★ skill declared installable: false (Star Bar requires installability for individual skills)",
                    "suggestedAction": "Provide installation instructions or demote below 3★",
                    "sources": [item["path"]],
                })

    dimensionsRan.add("installability")
    # 8. Placeholder Bodies
    print("Dimension 8: Placeholder Bodies...")
    findings["placeholder-bodies"].extend(placeholderBodyFindings(named))

    dimensionsRan.add("placeholder-bodies")
    # 9. Testuser Timelines
    print("Dimension 9: Testuser Fixtures...")
    for skill_id, item in named.items():
        with open(os.path.join(REPO_ROOT, item["path"]), "r", encoding="utf-8") as f:
            raw = f.read()
        if "testuser" in raw:
            findings["testuser-timelines"].append({
                "target": skill_id,
                "priority": "P2",
                "reason": "Skill frontmatter contains testuser mock fixture in timeline or evaluator field",
                "suggestedAction": "Purge testuser and replace with canonical contributor or reviewer identity",
                "sources": [item["path"]],
            })

    dimensionsRan.add("testuser-timelines")
    # 10. Origin Clusters (META §6.1)
    print("Dimension 10: Origin Clusters...")
    for finding in originClusterFindings(named):
        findings["origin-cluster"].append(finding)

    dimensionsRan.add("origin-cluster")
    # 11. Unique Isolation (META §1.2)
    print("Dimension 11: Unique Isolation...")
    for skill_id, item in named.items():
        data = item["meta"]
        branch = data.get("branch", "")
        suite = data.get("suiteComponents", [])
        stars = parse_star(data.get("level", ""))
        if branch == "unique":
            if suite:
                findings["unique-isolation"].append({
                    "target": skill_id,
                    "priority": "P0",
                    "reason": "Unique branch skill carries suiteComponents (violates META §1.2 Unique vs Suite partition)",
                    "suggestedAction": "Reclassify branch to suite or remove suiteComponents",
                    "sources": [item["path"]],
                })
            if stars < 4:
                findings["unique-isolation"].append({
                    "target": skill_id,
                    "priority": "P1",
                    "reason": f"Unique branch skill holds rank {stars}★ < 4★ (Unique branch is restricted to 4★+ Apex/Specialist skills)",
                    "suggestedAction": "Reclassify branch to standard until 4★ promotion threshold is earned",
                    "sources": [item["path"]],
                })

    dimensionsRan.add("unique-isolation")
    # 12. Grade Mismatch. This used to import a `deriveTrustGrade` the engine
    # no longer exports, so the dimension silently never ran while the report
    # claimed it had (#2701). It is reported as not run instead.
    print(f"Dimension 12: Grade Mismatch... {GRADE_MISMATCH_NOT_RUN}")

    # 13. Product Attribution (Issue #1803)
    print("Dimension 13: Product Attribution...")
    for skill_id, spec in TOOL_MAKER_MAP.items():
        item = named.get(skill_id)
        if item is None:
            continue
        searchable = "\n".join([item["body"], evidence_text(item["meta"])])
        if not is_attributed(searchable, spec["makers"]):
            findings["product-attribution"].append({
                "target": skill_id,
                "priority": "P1",
                "reason": f"Body documents '{spec['tool']}' with no credit to its actual maker ({'/'.join(spec['makers'])}) anywhere in body or evidence",
                "suggestedAction": "Add attribution to the tool's actual maker in the skill body, or reclassify/demote per the intake bar applied in #1766",
                "sources": [item["path"]],
            })

    dimensionsRan.add("product-attribution")
    # The skill's Fuse and Propose phases are agent work. This runner used to
    # ship hardcoded example literals here and present them as findings (#2701);
    # it now reports them as not covered instead.
    semantic_fusion_candidates = []
    new_generic_proposals = []

    # Frozen records may be observed, but must never receive mutation proposals.
    findings = filterFrozenMutationFindings(findings, _FROZEN_IDS)

    # Well-formedness filter. This is NOT adversarial verification: it drops
    # malformed findings only. The skill's Phase 5 (independent refutation)
    # must run separately, so no precision figure is claimed (#2701).
    print("Well-formedness filter...")
    verified_findings = collections.defaultdict(list)
    total_flagged = 0
    total_survived = 0

    for dim, items in findings.items():
        for item in items:
            total_flagged += 1
            # Filter criteria: must have verifiable target, non-empty reason, and valid source
            if not item.get("target") or not item.get("reason"):
                continue
            verified_findings[dim].append(item)
            total_survived += 1

    print(
        f"Well-formedness filter: kept {total_survived} of {total_flagged} findings. "
        "Adversarial verification was not performed (skill Phase 5)."
    )

    dimensions = {
        dim: ("covered" if dim in dimensionsRan else "not run") for dim in (
            "star-bar", "liveness", "origin-attribution", "unbacked-star", "brand-coupled",
            "heavy-deps", "installability", "placeholder-bodies", "testuser-timelines",
            "origin-cluster", "unique-isolation", "grade-mismatch", "product-attribution",
        )
    }
    dimensions["grade-mismatch"] = GRADE_MISMATCH_NOT_RUN
    if args.skip_liveness:
        dimensions["liveness"] = "skipped (--skip-liveness)"
    coveredCount = sum(1 for text in dimensions.values() if text == "covered")
    phases = dict(PHASE_COVERAGE)
    phases["survey"] = (
        f"partial: {coveredCount} of {len(dimensions)} deterministic dimensions ran"
        if coveredCount < len(dimensions)
        else f"covered: all {len(dimensions)} deterministic dimensions ran"
    )
    report_data = {
        "auditDate": auditMoment.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reportSlug": slug,
        "generator": "scripts/run_meta_sweep.py",
        "label": "PARTIAL META AUDIT",
        "scope": "all",
        "mode": "read-only",
        "coverage": {
            "phases": phases,
            "dimensions": dimensions,
        },
        "wellFormedness": {
            "flagged": total_flagged,
            "kept": total_survived,
            "dropped": total_flagged - total_survived,
        },
        "snapshot": {
            "totalNamedSkills": len(named),
            "totalGenerics": len(nodes),
            "starDistribution": collections.Counter(item["meta"].get("level", "?") for item in named.values())
        },
        "findings": {
            dim: {
                "metaRef": get_meta_ref(dim),
                "count": len(items),
                "topPriority": get_top_priority(items),
                "items": items
            }
            for dim, items in verified_findings.items()
        },
        "semanticFusionCandidates": semantic_fusion_candidates,
        "newGenericProposals": new_generic_proposals
    }

    if args.no_write:
        print("--no-write: no files written.")
        return 0

    os.makedirs(os.path.dirname(jsonPath), exist_ok=True)
    with open(jsonPath, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    print(f"Wrote findings index to {jsonPath}")

    generate_html_report(report_data, htmlPath)
    return 0

def get_meta_ref(dim):
    refs = {
        "star-bar": "§2.4",
        "liveness": "§2.2",
        "origin-attribution": "§4.1",
        "unbacked-star": "§1.1/§2.1",
        "brand-coupled": "§1/§2.4",
        "heavy-deps": "§2.4/§3",
        "installability": "§2.4",
        "placeholder-bodies": "§4.1",
        "testuser-timelines": "§5",
        "origin-cluster": "§6.1",
        "unique-isolation": "§1.2",
        "grade-mismatch": "§2.1b/§2.1c",
        "product-attribution": "§2.4",
    }
    return refs.get(dim, "§2")

def get_top_priority(items):
    priorities = ["P0", "P1", "P2", "P3", "P4"]
    for p in priorities:
        if any(i.get("priority") == p for i in items):
            return p
    return "P4"

def gitUserName():
    try:
        result = subprocess.run(
            ["git", "config", "user.name"], cwd=REPO_ROOT,
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def floorText(floor):
    return f"{floor:.1f}" if isinstance(floor, (int, float)) else "n/a"


def generate_html_report(report_data, html_path):
    snap = report_data["snapshot"]
    auditMoment = datetime.datetime.strptime(report_data["auditDate"], "%Y-%m-%dT%H:%M:%SZ")
    monthTitle = auditMoment.strftime("%B %Y")
    dayTitle = f"{auditMoment.strftime('%B')} {auditMoment.day}, {auditMoment.year}"
    evaluator = html.escape(gitUserName())
    coverage = report_data["coverage"]
    coverageRows = "".join(
        f"<tr><td><code>{html.escape(name)}</code></td><td>{html.escape(text)}</td></tr>"
        for name, text in list(coverage["phases"].items())
        + [(f"dimension:{dim}", text) for dim, text in coverage["dimensions"].items() if text != "covered"]
    )
    wf = report_data["wellFormedness"]
    coveredCount = sum(1 for text in coverage["dimensions"].values() if text == "covered")
    unbackedCount = report_data["findings"].get("unbacked-star", {}).get("count", 0)
    brandCount = report_data["findings"].get("brand-coupled", {}).get("count", 0)
    dist = snap["starDistribution"]

    findings_html = ""
    for dim, group in report_data["findings"].items():
        items_rows = ""
        for it in group["items"][:10]: # cap display per table
            items_rows += f"""
            <tr>
              <td><code>{html.escape(str(it['target']))}</code></td>
              <td><span class="badge badge-{it['priority'].lower()}">{it['priority']}</span></td>
              <td>{html.escape(str(it['reason']))}</td>
              <td>{html.escape(str(it['suggestedAction']))}</td>
            </tr>
            """
        count_note = f" (showing 10 of {group['count']})" if group['count'] > 10 else ""
        findings_html += f"""
        <div class="dimension-block">
          <h3>Dimension: <code>{dim}</code> <small>(META {group['metaRef']} · {group['count']} findings{count_note})</small></h3>
          <table class="audit-table">
            <thead>
              <tr><th>Target</th><th>Priority</th><th>Reason</th><th>Action</th></tr>
            </thead>
            <tbody>
              {items_rows}
            </tbody>
          </table>
        </div>
        """

    fusion_html = "" if report_data["semanticFusionCandidates"] else (
        "<p><em>Not computed by this runner (Fuse phase not covered).</em></p>"
    )
    for f in report_data["semanticFusionCandidates"]:
        fusion_html += f"""
        <div class="card">
          <h4><code>{f['proposedGenericId']}</code> ({f['targetRank']}) — {f['proposedName']}</h4>
          <p><strong>Prerequisites:</strong> {', '.join(f['prerequisites'])}</p>
          <p><strong>Rationale:</strong> {f['rationale']}</p>
          <p><em>Exemplar Implementations:</em> {', '.join(f['exampleNamed'])}</p>
        </div>
        """

    new_gen_html = "" if report_data["newGenericProposals"] else (
        "<p><em>Not computed by this runner (Propose phase not covered).</em></p>"
    )
    for g in report_data["newGenericProposals"]:
        new_gen_html += f"""
        <div class="card">
          <h4><code>{g['id']}</code> — {g['name']} <small>({g['type']})</small></h4>
          <p>{g['description']}</p>
          <p><em>Reasoning:</em> {g['reasoning']}</p>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Registry Audit Report: {monthTitle} Meta Sweep (partial) — Gaia</title>
  <link rel="icon" type="image/svg+xml" href="../../assets/marks/diamond-seal.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=Bricolage+Grotesque:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
  <style>
    :root {{
      --paper-bg: #ffffff;
      --paper-text: #111111;
      --paper-muted: #666666;
      --accent: #ef4444;
      --font-serif: 'EB Garamond', Georgia, serif;
      --font-sans: 'Bricolage Grotesque', sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      background: #f4f4f2;
      color: var(--paper-text);
      font-family: var(--font-serif);
      line-height: 1.6;
      margin: 0;
      padding: 4rem 1rem;
    }}
    .paper {{
      background: var(--paper-bg);
      max-width: 860px;
      margin: 0 auto;
      padding: 5rem 6rem;
      box-shadow: 0 1px 3px rgba(0,0,0,0.05), 0 10px 40px rgba(0,0,0,0.02);
    }}
    .header {{
      border-bottom: 2px solid #111;
      padding-bottom: 2rem;
      margin-bottom: 3rem;
    }}
    h1 {{ font-family: var(--font-sans); font-size: 2.4rem; line-height: 1.2; margin: 0 0 0.5rem 0; }}
    .meta-byline {{ font-family: var(--font-sans); color: var(--paper-muted); font-size: 0.95rem; }}
    h2 {{ font-family: var(--font-sans); font-size: 1.5rem; margin-top: 2.5rem; border-bottom: 1px solid #e5e5e5; padding-bottom: 0.4rem; }}
    h3 {{ font-family: var(--font-sans); font-size: 1.15rem; margin-top: 1.8rem; }}
    p, li {{ font-size: 1.05rem; }}
    code {{ font-family: var(--font-mono); font-size: 0.9em; background: #f3f3f3; padding: 0.15em 0.3em; border-radius: 3px; }}
    .stats-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 1rem;
      margin: 2rem 0;
    }}
    .stat-card {{
      background: #fafaf9;
      border: 1px solid #e7e5e4;
      padding: 1rem;
      border-radius: 4px;
      text-align: center;
    }}
    .stat-num {{ font-family: var(--font-sans); font-size: 1.8rem; font-weight: 700; color: #111; }}
    .stat-lbl {{ font-family: var(--font-sans); font-size: 0.85rem; color: var(--paper-muted); text-transform: uppercase; }}
    .audit-table {{
      width: 100%;
      border-collapse: collapse;
      font-family: var(--font-sans);
      font-size: 0.88rem;
      margin: 1rem 0 2rem 0;
    }}
    .audit-table th, .audit-table td {{
      padding: 0.6rem 0.8rem;
      border-bottom: 1px solid #eee;
      text-align: left;
    }}
    .audit-table th {{ background: #f8f8f8; font-weight: 600; }}
    .badge {{
      display: inline-block;
      padding: 0.15em 0.4em;
      border-radius: 3px;
      font-weight: 600;
      font-size: 0.75rem;
    }}
    .badge-p0 {{ background: #fee2e2; color: #991b1b; }}
    .badge-p1 {{ background: #ffedd5; color: #9a3412; }}
    .badge-p2 {{ background: #fef9c3; color: #854d0e; }}
    .badge-p3 {{ background: #f1f5f9; color: #475569; }}
    .card {{
      background: #fafaf9;
      border-left: 3px solid #2563eb;
      padding: 1rem 1.2rem;
      margin-bottom: 1rem;
    }}
    .card h4 {{ margin: 0 0 0.5rem 0; font-family: var(--font-sans); font-size: 1rem; }}
    .card p {{ margin: 0.25rem 0; font-size: 0.95rem; }}
  </style>
</head>
<body>
  <div class="paper">
    <div class="header">
      <h1>Whole-Registry Meta Sweep Report</h1>
      <div class="meta-byline">
        <strong>Gaia Research &amp; Operations</strong> · {dayTitle} · Evaluator: <code>{evaluator}</code> · Engine: <code>scripts/run_meta_sweep.py</code> · <strong>{report_data['label']}</strong>
      </div>
    </div>

    <h2>1. Executive Summary &amp; Abstract</h2>
    <p>
      This is a <strong>{report_data['label']}</strong>: the deterministic Survey phase of the meta sweep, running {coveredCount} of {len(coverage['dimensions'])} audit dimensions across <strong>{snap['totalGenerics']} generic capabilities</strong> and <strong>{snap['totalNamedSkills']} named skills</strong> against the canonical invariants of <code>META.md</code>.
      Findings passed a well-formedness filter only ({wf['kept']} of {wf['flagged']} kept). They were not adversarially verified, and the Appraise, Fuse and Propose phases were not run; see section 7 for coverage.
    </p>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-num">{snap['totalNamedSkills']}</div>
        <div class="stat-lbl">Named Skills</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{snap['totalGenerics']}</div>
        <div class="stat-lbl">Generic Nodes</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{wf['kept']}</div>
        <div class="stat-lbl">Findings (unverified)</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{dist.get('5★', 0)} / {dist.get('4★', 0)}</div>
        <div class="stat-lbl">5★ / 4★ Skills</div>
      </div>
    </div>

    <h2>2. Current Rank Distribution</h2>
    <table class="audit-table">
      <thead><tr><th>Rank Tier</th><th>Count</th><th>Gate Ceiling</th><th>TM Requirement</th></tr></thead>
      <tbody>
        <tr><td>6★ (Apex)</td><td>{dist.get('6★', 0)}</td><td>Grade S</td><td>TM ≥ {floorText(GRADE_S_FLOOR)} + 6-Predicate Apex Gate</td></tr>
        <tr><td>5★ (Master / Suite Capstone)</td><td>{dist.get('5★', 0)}</td><td>Grade S</td><td>TM ≥ {floorText(GRADE_S_FLOOR)} (Independent witness required)</td></tr>
        <tr><td>4★ (Senior Specialist)</td><td>{dist.get('4★', 0)}</td><td>Grade A</td><td>TM ≥ {floorText(GRADE_A_FLOOR)} (Logarithmic star cap ceiling)</td></tr>
        <tr><td>3★ (Journeyman)</td><td>{dist.get('3★', 0)}</td><td>Grade B</td><td>TM ≥ {floorText(GRADE_B_FLOOR)} (Grounded multi-source evidence)</td></tr>
        <tr><td>2★ (Apprentice)</td><td>{dist.get('2★', 0)}</td><td>Grade C</td><td>TM ≥ {floorText(GRADE_C_FLOOR)} (Initial verified skill implementation)</td></tr>
        <tr><td>1★ (Awakened / Demoted)</td><td>{dist.get('1★', 0)}</td><td>Ungraded</td><td>TM &lt; {floorText(GRADE_C_FLOOR)} or Star Bar broken</td></tr>
      </tbody>
    </table>

    <h2>3. Audit Dimensions &amp; Findings</h2>
    {findings_html}

    <h2>4. Semantic Fusion Candidates (META §6.2)</h2>
    {fusion_html}

    <h2>5. Proposed Generic Capability References (META §1)</h2>
    {new_gen_html}

    <h2>6. Governance &amp; Next Actions</h2>
    <ol>
      <li><strong>Origin is automatic:</strong> the build derives each bucket's Origin from merit; regenerate the public projection without rewriting historical source attribution.</li>
      <li><strong>Unbacked ranks:</strong> {unbackedCount} <code>unbacked-star</code> finding(s); any calibration needs the canonical appraisal (<code>gaia steward scan</code>) and founder approval, not this report.</li>
      <li><strong>Brand-coupled generics:</strong> {brandCount} <code>brand-coupled</code> finding(s); renames and supersessions need L4 approval.</li>
      <li><strong>Verify before acting:</strong> every finding above still needs independent adversarial verification.</li>
    </ol>

    <h2>7. Coverage</h2>
    <p>This artifact is a <strong>{report_data['label']}</strong>. Phases and dimensions not fully covered by this runner:</p>
    <table class="audit-table">
      <thead><tr><th>Phase / dimension</th><th>Status</th></tr></thead>
      <tbody>{coverageRows}</tbody>
    </table>
  </div>
</body>
</html>
"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Wrote audit report to {html_path}")

if __name__ == "__main__":
    sys.exit(run_meta_sweep())
