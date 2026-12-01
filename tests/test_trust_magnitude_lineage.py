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


def legacyDedupeSameSource(rows, lineageRepos=frozenset()):
    """The pre-lineage implementation, verbatim apart from the ignored parameter."""
    if not rows:
        return []
    seen = {}
    out = []
    for row in rows:
        url = (
            tm._canonicalUrl(row.get("source"))
            or tm._canonicalUrl(row.get("url"))
            or tm._canonicalUrl(row.get("sourceUrl"))
        )
        if url is None:
            out.append(row)
            continue
        key = (tm._typeOf(row) or "", url)
        if key in seen:
            existingIdx = seen[key]
            existing = out[existingIdx]
            if tm._rowComparableMagnitude(row) > tm._rowComparableMagnitude(existing):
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


def test_every_undeclared_registry_record_scores_as_before(monkeypatch):
    from gaia_cli.registryMaps import buildMergedSkillMap

    skillMap = buildMergedSkillMap(ROOT)
    named = {sid: s for sid, s in skillMap.items() if "/" in sid}
    assert len(named) > 100
    undeclared = {sid: s for sid, s in named.items() if not tm.lineageRepositories(s)}

    def snapshot():
        return {
            sid: (
                tm.computeTrustMagnitude(s, skillMap, evaluationAtUTC=FIXED),
                tm.computeOverallTrustGradeFromSkill(s, skillMap),
                tm.computeTrustMagnitudeInputHash(s),
                tm.explainTrustMagnitude(s, skillMap),
            )
            for sid, s in undeclared.items()
        }

    current = snapshot()
    monkeypatch.setattr(tm, "_dedupeSameSource", legacyDedupeSameSource)
    monkeypatch.setattr(tm, "lineageRepositories", lambda skill: frozenset())
    assert snapshot() == current
