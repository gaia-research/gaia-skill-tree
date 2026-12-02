"""Origin and frozen custody read suite manifests like the index does.

S1-F1: the Origin path must keep ``MergedSkillMap.suiteManifests`` so a record
with a repository lineage, no ``suiteRef`` and membership only through a suite
manifest sits under the same 49.9 suite-component cap as in the named index.

S1-F2: every frozen-set consumer (mutation preflight, Origin, scoring) loads the
manifest custody edges through ``gaia_cli.frozen.registryFrozenIds``; the set
only ever grows compared with the plain ``frozenIds``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gaia_cli import trustMagnitude as tm  # noqa: E402
from gaia_cli.frozen import frozenIds, manifestCustodyEdges, registryFrozenIds  # noqa: E402
from gaia_cli.origin import contenderPool, holdsBucketOrigin, registryOrigins  # noqa: E402
from gaia_cli.registryMaps import MergedSkillMap  # noqa: E402
from gaia_cli.suiteMembership import suiteManifests  # noqa: E402

LINEAGE = {
    "repo": "acme/kit",
    "predecessors": [{"repo": "acme/old-kit", "reachableAt": "2026-11-29", "reachabilityRef": "receipt"}],
    "approvalRef": "HOLD-037",
    "declaredAt": "2026-12-01",
}


def stars(url, count):
    return {"source": url, "type": "github-stars-own", "stars": count, "date": "2026-11-29"}


def repoOwn(url):
    return {"source": url, "type": "repo-own", "commits": 2888, "contributors": 136, "grade": "B"}


def named(sid, ref, evidence, **extra):
    return {"id": sid, "contributor": sid.split("/")[0], "genericSkillRef": ref, "status": "named",
            "level": "3★", "evidence": evidence, **extra}


def writeManifest(root: Path, data: dict) -> None:
    suites = root / "registry" / "suites" / data["contributor"]
    suites.mkdir(parents=True, exist_ok=True)
    (suites / (data["id"].split("/")[1] + ".json")).write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def manifestOnlyRegistry(tmp_path):
    """acme/part: lineage, no suiteRef, listed only in the acme/kit manifest."""
    writeManifest(tmp_path, {"id": "acme/kit", "capstone": "acme/kit", "contributor": "acme",
                             "standalones": ["acme/part"]})
    part = named("acme/part", "g", [stars("https://github.com/acme/kit/stargazers", 64000),
                                    repoOwn("https://github.com/acme/kit")], repositoryLineage=LINEAGE)
    kit = named("acme/kit", "h", [])
    rival = named("rival/x", "g", [stars("https://github.com/rival/x/stargazers", 2000),
                                   repoOwn("https://github.com/rival/x")])
    skillMap = MergedSkillMap({r["id"]: r for r in (part, kit, rival)})
    skillMap.suiteManifests = suiteManifests(tmp_path)  # as buildMergedSkillMap does
    return tmp_path, skillMap


def indexHolders(skillMap):
    """The named index's Origin: TM and grade from the engine over the real map."""
    from scripts.generateNamedIndex import apply_derived_origins

    buckets: dict[str, list[dict]] = {}
    for entry in skillMap.values():
        buckets.setdefault(entry["genericSkillRef"], []).append({
            "id": entry["id"], "level": entry["level"],
            "trustMagnitude": round(tm.computeTrustMagnitude(entry, skillMap), 2),
            "overallTrustGrade": tm.computeOverallTrustGradeFromSkill(entry, skillMap) or "ungraded",
        })
    return apply_derived_origins(buckets, [])


def test_registry_origins_agree_with_the_index_for_a_manifest_only_lineage_component(manifestOnlyRegistry):
    root, skillMap = manifestOnlyRegistry
    # The engine caps the manifest-only component; a plain dict copy would not.
    assert tm.computeTrustMagnitude(skillMap["acme/part"], skillMap) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)
    assert tm.computeTrustMagnitude(skillMap["acme/part"], dict(skillMap)) > 100.0

    expected = indexHolders(skillMap)
    assert expected["g"] == {"rival/x"}
    pool = contenderPool(root, skillMap)
    assert registryOrigins(pool) == expected
    # The calibrate gates go through holdsBucketOrigin with the same pool.
    assert holdsBucketOrigin(skillMap["rival/x"], pool)
    assert not holdsBucketOrigin(skillMap["acme/part"], pool)
    assert not holdsBucketOrigin(skillMap["acme/part"], skillMap)


@pytest.fixture
def frozenFusionRegistry(tmp_path):
    """m/nested is frozen; m/leaf is its member only through the m/root manifest."""
    writeManifest(tmp_path, {"id": "m/root", "capstone": "m/root", "contributor": "m",
                             "suites": [{"id": "inner", "fusion": "m/nested", "members": ["m/leaf"]}]})
    nested = named("m/nested", "g", [], frozen=True, trustMagnitude=70.0, overallTrustGrade="B")
    leaf = named("m/leaf", "h", [], trustMagnitude=10.0, overallTrustGrade="C")
    return tmp_path, [nested, leaf]


def test_manifest_edges_reach_a_member_of_a_frozen_nested_fusion(frozenFusionRegistry):
    root, metas = frozenFusionRegistry
    assert manifestCustodyEdges(root)["m/nested"] == {"m/leaf"}
    assert frozenIds(metas) == {"m/nested"}
    assert registryFrozenIds(metas, root) == {"m/nested", "m/leaf"}
    # No registry path: exactly the plain definition.
    assert registryFrozenIds(metas) == frozenIds(metas)


def test_origin_scores_a_manifest_frozen_member_with_its_lock(frozenFusionRegistry, monkeypatch):
    root, metas = frozenFusionRegistry
    monkeypatch.setattr(tm, "computeTrustMagnitude", lambda *a, **k: 99.0)
    monkeypatch.setattr(tm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "A")
    live = named("live/x", "h", [])
    skillMap = MergedSkillMap({m["id"]: m for m in [*metas, live]})
    # m/leaf competes with its lock (stored 3★, TM 10) and loses to live/x (3★, TM 99).
    assert registryOrigins(contenderPool(root, skillMap))["h"] == {"live/x"}
    # Scored live (as before the fix) m/leaf would tie live/x at 99 and share Origin.
    assert registryOrigins({**skillMap})["h"] == {"live/x", "m/leaf"}


def test_mutation_preflight_refuses_a_manifest_frozen_member(frozenFusionRegistry):
    from gaia_cli.commands.dev.helpers import DevPreflightError, namedFrozenIds, preflightNamedSkillMutable

    root, metas = frozenFusionRegistry
    namedDir = root / "registry" / "named" / "m"
    namedDir.mkdir(parents=True)
    for meta in metas:
        lines = [f"{key}: {json.dumps(value)}" for key, value in meta.items() if key != "evidence"]
        (namedDir / (meta["id"].split("/")[1] + ".md")).write_text(
            "---\n" + "\n".join(lines) + "\n---\n\nBody.\n", encoding="utf-8")
    assert namedFrozenIds(root) == {"m/nested", "m/leaf"}
    with pytest.raises(DevPreflightError):
        preflightNamedSkillMutable(root, "m/leaf")


def test_registry_frozen_set_never_shrinks_on_the_live_registry():
    from gaia_cli.frontmatter import load_yaml_simple, split_frontmatter

    metas = []
    for path in (ROOT / "registry" / "named").rglob("*.md"):
        _f, text, _b = split_frontmatter(path.read_text(encoding="utf-8"))
        meta = load_yaml_simple(text)
        if isinstance(meta, dict) and meta.get("id"):
            metas.append(meta)
    old = frozenIds(metas)
    assert old, "the registry has frozen skills"
    assert registryFrozenIds(metas, ROOT) >= old
