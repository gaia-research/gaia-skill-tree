"""Declared repository lineage in the Trust Magnitude engine (#2527 HOLD-037).

Founder ratification 2026-12-01 (RFC #2567, lineage rule only): a declared
rename/successor whose public archive is still reachable counts as ONE source
with the archive (higher row kept), and the 49.9 suite-component cap applies
across the lineage. Nothing else in the formula changes, and records without a
declaration score exactly as before.
"""

from __future__ import annotations

import copy
import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli import trustMagnitude as tm  # noqa: E402

ARCHIVE = "gsd-build/get-shit-done"
ACTIVE = "open-gsd/gsd-core"
LINEAGE = {
    "repo": ACTIVE,
    "predecessors": [{"repo": ARCHIVE, "reachableAt": "2026-11-29", "reachabilityRef": "receipt"}],
    "approvalRef": "HOLD-037",
    "declaredAt": "2026-12-01",
}
FIXED = datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)


def stars(url, count):
    return {"source": url, "type": "github-stars-own", "stars": count, "date": "2026-11-29"}


def repoOwn(url):
    return {"source": url, "type": "repo-own", "commits": 2888, "contributors": 136, "grade": "B"}


def capstone(lineage=True):
    skill = {
        "id": "open-gsd/get-shit-done",
        "evidence": [
            stars(f"https://github.com/{ARCHIVE}/stargazers", 64113),
            stars(f"https://github.com/{ACTIVE}/stargazers", 11927),
            repoOwn(f"https://github.com/{ARCHIVE}"),
        ],
    }
    if lineage:
        skill["repositoryLineage"] = copy.deepcopy(LINEAGE)
    return skill


def component(lineage=True):
    skill = {
        "id": "open-gsd/gsd-ship",
        "suiteRef": "open-gsd/get-shit-done",
        "evidence": [
            stars(f"https://github.com/{ARCHIVE}/blob/main/commands/gsd/ship.md", 64113),
            stars(f"https://github.com/{ACTIVE}/blob/next/skills/gsd-ship/SKILL.md", 11927),
            repoOwn(f"https://github.com/{ARCHIVE}"),
        ],
    }
    if lineage:
        skill["repositoryLineage"] = copy.deepcopy(LINEAGE)
    return skill


# ------------------------------------------------------------ the declaration


def test_lineage_repositories_are_empty_unless_a_predecessor_is_declared():
    assert tm.lineageRepositories({}) == frozenset()
    assert tm.lineageRepositories({"repositoryLineage": "gsd-build/get-shit-done"}) == frozenset()
    assert tm.lineageRepositories({"repositoryLineage": {"repo": ACTIVE, "predecessors": []}}) == frozenset()
    same = {"repo": ACTIVE, "predecessors": [{"repo": ACTIVE.upper()}]}
    assert tm.lineageRepositories({"repositoryLineage": same}) == frozenset()
    assert tm.lineageRepositories({"repositoryLineage": LINEAGE}) == {ARCHIVE, ACTIVE}


def test_only_star_rows_take_the_lineage_key():
    repos = tm.lineageRepositories({"repositoryLineage": LINEAGE})
    archiveStars = stars(f"https://github.com/{ARCHIVE}/stargazers", 1)
    activeStars = stars(f"https://github.com/{ACTIVE}/stargazers", 1)
    assert tm.sourceKey(archiveStars, repos) == tm.sourceKey(activeStars, repos)
    # repo-own keeps its (type, URL) key: the ratification covers star rows only.
    assert tm.sourceKey(repoOwn(f"https://github.com/{ARCHIVE}"), repos)[1].startswith("https://")
    # Without a lineage the legacy key is unchanged.
    assert tm.sourceKey(archiveStars) == ("github-stars-own", tm._canonicalUrl(archiveStars["source"]))
    other = stars("https://github.com/someone/else/stargazers", 1)
    assert tm.sourceKey(other, repos)[1] != "repository-lineage"


# --------------------------------------------------------- one source, higher kept


@pytest.mark.parametrize("shadow", [False, True])
def test_archive_and_successor_star_rows_count_as_one_source(shadow):
    rows = tm._scoredEvidenceRows(capstone(), None, evaluationAtUTC=FIXED, shadowCorrections=shadow)
    starRows = [row for row, _score in rows if row["type"] == "github-stars-own"]
    assert len(starRows) == 1
    assert starRows[0]["stars"] == 64113  # the higher row is kept
    undeclared = tm._scoredEvidenceRows(capstone(False), None, evaluationAtUTC=FIXED, shadowCorrections=shadow)
    assert len([r for r, _s in undeclared if r["type"] == "github-stars-own"]) == 2


def test_capstone_total_is_the_higher_star_row_not_a_sum():
    total = tm.computeTrustMagnitude(capstone(), None, evaluationAtUTC=FIXED)
    archiveOnly = capstone()
    archiveOnly["evidence"] = [archiveOnly["evidence"][0], archiveOnly["evidence"][2]]
    assert total == pytest.approx(tm.computeTrustMagnitude(archiveOnly, None, evaluationAtUTC=FIXED))
    # The top-one star plateau already made the undeclared total equal: no other formula change.
    assert total == pytest.approx(tm.computeTrustMagnitude(capstone(False), None, evaluationAtUTC=FIXED))


# ------------------------------------------------------ the cap spans the lineage


def test_component_cap_applies_across_the_lineage_after_a_rename():
    declared = tm.computeTrustMagnitude(component(), None, evaluationAtUTC=FIXED)
    assert declared == pytest.approx(tm.SUITE_COMPONENT_REPOSITORY_CAP)
    assert tm.computeOverallTrustGradeFromSkill(component(), None) == "C"
    # Without the declaration the archive rows escape the renamed suite root.
    escaped = tm.computeTrustMagnitude(component(False), None, evaluationAtUTC=FIXED)
    assert escaped > 100.0


@pytest.mark.parametrize("rowType", ["github-stars-own", "repo-own"])
def test_component_named_like_a_lineage_repo_cannot_escape_the_cap(rowType):
    """Review finding: the own-repository exemption must not beat the lineage."""
    lineage = {"repo": "new/project", "predecessors": [{"repo": "old/project"}]}
    archive = (stars("https://github.com/old/project/stargazers", 90000) if rowType == "github-stars-own"
               else repoOwn("https://github.com/old/project"))
    successor = (stars("https://github.com/new/project/stargazers", 50000) if rowType == "github-stars-own"
                 else repoOwn("https://github.com/new/project"))
    skill = {"id": "new/project", "suiteRef": "new/suite", "repositoryLineage": lineage,
             "evidence": [archive, successor]}
    assert all(tm._isSuiteRootRepositoryEvidence(row, skill) for row in skill["evidence"])
    assert tm.computeTrustMagnitude(skill, None, evaluationAtUTC=FIXED) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)
    # Undeclared, the existing own-repository exemption still applies to the id's own repo.
    undeclared = {k: v for k, v in skill.items() if k != "repositoryLineage"}
    assert not tm._isSuiteRootRepositoryEvidence(successor, undeclared)


def test_lineage_cap_does_not_touch_rows_outside_the_lineage():
    skill = component()
    third = {**repoOwn("https://github.com/third/party"), "commits": 200, "contributors": 3}
    skill["evidence"].append(third)
    assert not tm._isSuiteRootRepositoryEvidence(third, skill)
    total = tm.computeTrustMagnitude(skill, None, evaluationAtUTC=FIXED)
    assert total > tm.SUITE_COMPONENT_REPOSITORY_CAP


def test_lineage_on_a_standalone_never_invokes_the_component_cap():
    standalone = capstone()
    assert not any(
        tm._isSuiteRootRepositoryEvidence(row, standalone) for row in standalone["evidence"]
    )


# ----------------------------------------------------------------- input hash


def test_input_hash_moves_only_with_a_declaration():
    plain = component(False)
    assert tm.computeTrustMagnitudeInputHash(plain) == tm.computeTrustMagnitudeInputHash(copy.deepcopy(plain))
    declared = component()
    assert tm.computeTrustMagnitudeInputHash(declared) != tm.computeTrustMagnitudeInputHash(plain)
    # Provenance text is not a TM input.
    retitled = component()
    retitled["repositoryLineage"]["approvalRef"] = "another ref"
    assert tm.computeTrustMagnitudeInputHash(retitled) == tm.computeTrustMagnitudeInputHash(declared)


def test_explain_names_the_lineage():
    text = tm.explainTrustMagnitude(component())
    assert "declared repository lineage" in text
    assert "declared repository lineage" not in tm.explainTrustMagnitude(component(False))


# ------------------------------------- undeclared records score exactly as before

# The integration tip the lineage change was built on (pre-lineage engine). The
# test loads trustMagnitude.py from this revision as a separate module and
# scores the live registry with both engines.
LINEAGE_BASE = "6361c62c4e37ecec259008d621a9adc3efb2cdf4"
ENGINE_PATH = "src/gaia_cli/trustMagnitude.py"


def git(*argv):
    import subprocess

    return subprocess.run(["git", *argv], cwd=ROOT, capture_output=True, text=True)


def baseEngine(tmp_path):
    """trustMagnitude.py at LINEAGE_BASE, imported beside the live package."""
    import importlib.util

    shown = git("show", f"{LINEAGE_BASE}:{ENGINE_PATH}")
    if shown.returncode != 0:
        pytest.skip(f"base revision {LINEAGE_BASE[:9]} is not in this clone (shallow checkout)")
    later = git("log", "--no-merges", "--format=%s", f"{LINEAGE_BASE}..HEAD", "--", ENGINE_PATH)
    foreign = [subject for subject in later.stdout.splitlines() if "HOLD-037" not in subject]
    if later.returncode != 0 or foreign:
        pytest.skip("trustMagnitude.py changed after the lineage work; this proof covers HOLD-037 only")
    path = tmp_path / "trustMagnitudeBase.py"
    path.write_text(shown.stdout, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("trustMagnitudeBase", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scores(engine, skill, skillMap):
    out = {}
    for shadow in (False, True):
        out[f"tm-shadow={shadow}"] = engine.computeTrustMagnitude(
            skill, skillMap, evaluationAtUTC=FIXED, shadowCorrections=shadow)
        out[f"tenure-shadow={shadow}"] = engine.checkSourceTenureDaysGte180AorS(
            skill, evaluationAtUTC=FIXED, shadowCorrections=shadow)
    out["grade"] = engine.computeOverallTrustGradeFromSkill(skill, skillMap)
    out["byType"] = engine.computeTrustMagnitudeByType(skill, skillMap, evaluationAtUTC=FIXED)
    out["inputHash"] = engine.computeTrustMagnitudeInputHash(skill)
    out["explain"] = engine.explainTrustMagnitude(skill, skillMap)
    return out


@pytest.mark.parametrize("projected", [False, True], ids=["frontmatter", "suite-manifest"])
def test_every_undeclared_registry_record_scores_as_the_base_revision(tmp_path, projected):
    from gaia_cli.registryMaps import buildMergedSkillMap

    base = baseEngine(tmp_path)
    skillMap = buildMergedSkillMap(ROOT)
    if projected:
        sys.path.insert(0, str(ROOT / "scripts"))
        from publication_context import project_suite_metadata

        skillMap = project_suite_metadata(skillMap, ROOT)
    # A capstone whose suiteRef is its own id is out of scope: the base engine
    # capped it as its own component, and #2601 L5 fixed that on purpose
    # (see test_self_referential_capstone_is_not_capped_as_its_own_component).
    undeclared = {
        sid: s for sid, s in skillMap.items()
        if "/" in sid and not tm.lineageRepositories(s) and s.get("suiteRef") != sid
    }
    assert len(undeclared) > 100
    differences = [
        sid for sid, skill in sorted(undeclared.items())
        if scores(tm, skill, skillMap) != scores(base, skill, skillMap)
    ]
    assert differences == []


def test_the_base_engine_really_differs_on_a_declared_record(tmp_path):
    """Guards the comparison itself: the base revision has no lineage rule."""
    base = baseEngine(tmp_path)
    assert not hasattr(base, "lineageRepositories")
    assert base.computeTrustMagnitude(component(), None, evaluationAtUTC=FIXED) > 100.0
    assert tm.computeTrustMagnitude(component(), None, evaluationAtUTC=FIXED) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)


# ------------------------------------------------- review round 2 (#2601, L3)


@pytest.mark.parametrize("shadow", [False, True])
@pytest.mark.parametrize("archiveFirst", [True, False])
def test_saturated_lineage_rows_keep_the_higher_star_row(shadow, archiveFirst):
    """Both rows saturate the star score; the higher star count still wins in both modes."""
    archive = stars(f"https://github.com/{ARCHIVE}/stargazers", 1_000_000_000)
    successor = stars(f"https://github.com/{ACTIVE}/stargazers", 1_000_000)
    skill = capstone()
    skill["evidence"] = [archive, successor] if archiveFirst else [successor, archive]
    rows = tm._scoredEvidenceRows(skill, None, evaluationAtUTC=FIXED, shadowCorrections=shadow)
    kept = [row for row, _score in rows if row["type"] == "github-stars-own"]
    assert len(kept) == 1
    assert kept[0]["stars"] == 1_000_000_000
    assert ARCHIVE in kept[0]["source"]


# ------------------------------------------- review round 3 (#2601, L4 and L5)

CAPSTONE_ID = "open-gsd/get-shit-done"


def oneSidedComponent():
    """A lineage-bearing component with no suiteRef: membership comes from elsewhere."""
    skill = component()
    del skill["suiteRef"]
    return skill


def mergedMap(*records, manifests=None):
    from gaia_cli.registryMaps import MergedSkillMap

    skillMap = MergedSkillMap({r["id"]: r for r in records})
    skillMap.suiteManifests = manifests or {}
    return skillMap


def test_member_named_only_by_suite_components_is_capped():
    member = oneSidedComponent()
    head = {**capstone(), "suiteComponents": [member["id"]]}
    skillMap = mergedMap(head, member)
    assert tm.computeTrustMagnitude(member, skillMap, evaluationAtUTC=FIXED) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)
    # The capstone itself is not capped by listing its members.
    assert tm.computeTrustMagnitude(head, skillMap, evaluationAtUTC=FIXED) > 100.0


def test_member_named_only_by_the_suite_manifest_is_capped():
    member = oneSidedComponent()
    skillMap = mergedMap(capstone(), member, manifests={CAPSTONE_ID: {member["id"]}})
    assert tm.computeTrustMagnitude(member, skillMap, evaluationAtUTC=FIXED) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)
    assert tm.computeOverallTrustGradeFromSkill(member, skillMap) == "C"


def test_merged_map_from_disk_carries_manifest_membership(tmp_path):
    import json
    from gaia_cli.registryMaps import buildMergedSkillMap

    suites = tmp_path / "registry" / "suites"
    suites.mkdir(parents=True)
    (suites / "gsd.json").write_text(json.dumps(
        {"id": CAPSTONE_ID, "capstone": CAPSTONE_ID, "standalones": ["open-gsd/gsd-ship"]}), encoding="utf-8")
    skillMap = buildMergedSkillMap(tmp_path)
    assert skillMap.suiteManifests == {CAPSTONE_ID: {"open-gsd/gsd-ship"}}
    member = oneSidedComponent()
    skillMap[member["id"]] = member
    assert tm.computeTrustMagnitude(member, skillMap, evaluationAtUTC=FIXED) == pytest.approx(
        tm.SUITE_COMPONENT_REPOSITORY_CAP)


def test_one_sided_lineage_record_outside_any_suite_stays_uncapped():
    standalone = oneSidedComponent()
    skillMap = mergedMap(capstone(), standalone)
    assert tm.componentSuiteRef(standalone, skillMap) is None
    assert tm.computeTrustMagnitude(standalone, skillMap, evaluationAtUTC=FIXED) > 100.0


def test_self_referential_capstone_is_not_capped_as_its_own_component():
    head = {**capstone(), "suiteRef": CAPSTONE_ID, "suiteComponents": ["open-gsd/gsd-ship"]}
    assert tm.componentSuiteRef(head) is None
    expected = tm.computeTrustMagnitude(capstone(), None, evaluationAtUTC=FIXED)
    assert tm.computeTrustMagnitude(head, None, evaluationAtUTC=FIXED) == pytest.approx(expected)
    assert expected > 100.0
    assert not any(tm._isSuiteRootRepositoryEvidence(row, head) for row in head["evidence"])


def test_undeclared_one_sided_member_keeps_the_legacy_rule():
    """No lineage: membership resolution never runs, so the record scores as before."""
    member = oneSidedComponent()
    del member["repositoryLineage"]
    head = {**capstone(False), "suiteComponents": [member["id"]]}
    skillMap = mergedMap(head, member, manifests={CAPSTONE_ID: {member["id"]}})
    assert tm.componentSuiteRef(member, skillMap) is None
    assert tm.computeTrustMagnitude(member, skillMap, evaluationAtUTC=FIXED) == pytest.approx(
        tm.computeTrustMagnitude(member, None, evaluationAtUTC=FIXED))
