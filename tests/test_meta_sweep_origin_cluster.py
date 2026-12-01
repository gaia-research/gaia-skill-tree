"""Regression for ADJ-180 / F73: the meta-sweep origin-cluster check.

A bucket's featured implementation is a DERIVED, display-only ordering (Origin
first, then rank desc, id in ``generateNamedIndex.originFirstSortKey``), never a
stored field. The old check flagged every multi-implementation generic as
"none designated"; it must now flag only a first-listed implementation whose
Trust Magnitude is lower than another implementation's (META.md section 6.1).
"""

from __future__ import annotations

import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from generateNamedIndex import originFirstSortKey  # noqa: E402
from run_meta_sweep import originClusterFindings  # noqa: E402


LIVE_GRADE = {"1★": "ungraded", "2★": "C", "3★": "B"}


def skill(skillId, level, generic="g", origin=False, status="named"):
    # No stored ``overallTrustGrade``: the sweep reads only live grades.
    meta = {"id": skillId, "level": level, "genericSkillRef": generic, "status": status}
    if origin:
        meta["origin"] = True
    return skillId, {"meta": meta, "body": "", "path": f"registry/named/{skillId}.md"}


def registry(*skills):
    return dict(skills)


def sweep(named, tmById, gradeById=None):
    """Run the check with injected live TM and grades (default: the grade that backs each level)."""
    if gradeById is None:
        gradeById = {sid: LIVE_GRADE.get(item["meta"]["level"], "A") for sid, item in named.items()}
    return originClusterFindings(named, tmById, gradeById)


def test_cluster_without_stored_ordering_is_not_flagged():
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"), skill("c/z", "2★"))
    # Origin holder a/x also has the highest TM: nothing to review, and no
    # "none designated" finding exists any more.
    assert sweep(named, {"a/x": 90.0, "b/y": 50.0, "c/z": 10.0}) == []


def test_single_implementation_is_never_a_cluster():
    named = registry(skill("a/x", "3★"))
    assert sweep(named, {"a/x": 0.0}) == []


def test_flags_highest_merit_implementation_with_lower_tm_than_a_sibling():
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"))
    found = sweep(named, {"a/x": 50.0, "b/y": 94.9})
    assert len(found) == 1
    assert found[0]["target"] == "g"
    assert found[0]["priority"] == "P3"
    assert "a/x" in found[0]["reason"] and "b/y" in found[0]["reason"]
    assert "do not write an ordering field" in found[0]["suggestedAction"]


def test_equal_tm_is_not_flagged():
    named = registry(skill("a/x", "3★"), skill("b/y", "3★"))
    assert sweep(named, {"a/x": 50.0, "b/y": 50.0}) == []


def test_automatic_origin_ignores_stale_stored_flag():
    named = registry(skill("a/x", "3★"), skill("b/y", "3★", origin=True))
    # The stronger same-rank contender wins automatically, regardless of legacy flags.
    assert sweep(named, {"a/x": 80.0, "b/y": 40.0}) == []
    assert sweep(named, {"a/x": 40.0, "b/y": 80.0}) == []


def test_one_star_bucket_has_no_origin_and_order_ignores_the_stale_flag():
    named = registry(skill("a/x", "1★"), skill("b/y", "1★", origin=True))
    findings = sweep(named, {"a/x": 10.0, "b/y": 90.0})
    assert len(findings) == 1
    assert findings[0]["sources"] == [named[sid]["path"] for sid in ("a/x", "b/y")]


def test_frozen_comparison_uses_the_same_locked_tm_as_origin():
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"))
    # A frozen record's stored TM and grade ARE its lock; live values are ignored.
    named["a/x"]["meta"].update(frozen=True, trustMagnitude=90.0, overallTrustGrade="B")
    assert sweep(named, {"a/x": 1.0, "b/y": 80.0}, {"a/x": "ungraded", "b/y": "C"}) == []
    named["a/x"]["meta"]["trustMagnitude"] = 30.0
    findings = sweep(named, {"a/x": 100.0, "b/y": 80.0})
    assert len(findings) == 1
    assert "TM 30.00" in findings[0]["reason"]


def test_frozen_comparison_rejects_a_missing_lock():
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"))
    named["a/x"]["meta"]["frozen"] = True
    with pytest.raises(ValueError, match=r"Frozen skill\(s\).*a/x"):
        sweep(named, {"a/x": 1.0, "b/y": 80.0})


def test_frozen_mutation_findings_are_filtered_but_observations_remain():
    from run_meta_sweep import filterFrozenMutationFindings

    findings = {
        "unbacked-star": [{"target": "old/x"}, {"target": "live/y"}],
        "grade-mismatch": [{"target": "old/x"}],
        "placeholder-bodies": [{"target": "old/x"}],
        "liveness": [{"target": "old/x"}],
    }
    result = filterFrozenMutationFindings(findings, {"old/x"})
    assert result["unbacked-star"] == [{"target": "live/y"}]
    assert result["grade-mismatch"] == []
    assert result["placeholder-bodies"] == []
    assert result["liveness"] == [{"target": "old/x"}]


def test_non_named_status_is_excluded():
    named = registry(skill("a/x", "3★"), skill("b/y", "1★", status="pre-named"))
    assert sweep(named, {"a/x": 1.0, "b/y": 99.0}) == []


def test_sort_key_is_origin_first_then_rank_desc_then_id():
    entries = [
        {"id": "c", "level": "2★"},
        {"id": "b", "level": "3★"},
        {"id": "a", "level": "3★", "origin": True},
        {"id": "d", "level": "3★"},
    ]
    assert [e["id"] for e in sorted(entries, key=originFirstSortKey)] == ["a", "b", "d", "c"]
    # Tied Origin holders: rank descending, then id.
    tied = [{"id": "z", "level": "2★", "origin": True}, {"id": "y", "level": "2★", "origin": True}]
    assert [e["id"] for e in sorted(tied, key=originFirstSortKey)] == ["y", "z"]


def test_a_higher_ranked_support_skill_never_sorts_before_the_origin_holder():
    # META §6.1: a 3★ support skill (never Origin) must not lead a bucket whose
    # Origin holder is 2★; neither may a non-Origin rank above its grade ceiling.
    entries = [
        {"id": "a/support", "level": "3★", "supportSkill": True},
        {"id": "b/capped", "level": "4★"},
        {"id": "c/origin", "level": "2★", "origin": True},
    ]
    assert [e["id"] for e in sorted(entries, key=originFirstSortKey)] == ["c/origin", "b/capped", "a/support"]


def test_committed_named_index_is_already_origin_first():
    # Regenerate-free check: the committed index is unchanged by the Origin-first
    # key, and every bucket with an Origin holder lists one first.
    import json
    path = os.path.join(REPO_ROOT, "docs", "graph", "named", "index.json")
    with open(path, encoding="utf-8") as fh:
        buckets = json.load(fh)["buckets"]
    for ref, entries in buckets.items():
        ids = [e["id"] for e in entries]
        assert ids == [e["id"] for e in sorted(entries, key=originFirstSortKey)], ref
        if any(e.get("origin") for e in entries):
            assert entries[0].get("origin") is True, ref


def test_a_support_skill_out_scoring_the_origin_is_not_flagged():
    named = registry(skill("a/x", "2★"), skill("b/y", "2★"))
    named["a/x"]["meta"]["supportSkill"] = True
    # b/y holds Origin and sorts first; a/x can never hold Origin, so its higher TM
    # is the deliberate exclusion, not an ordering to review.
    assert sweep(named, {"a/x": 80.0, "b/y": 40.0}) == []


def test_a_non_support_rival_is_still_flagged_and_the_support_skill_is_never_first():
    named = registry(skill("a/x", "2★"), skill("b/y", "2★"), skill("c/z", "1★"))
    named["a/x"]["meta"]["supportSkill"] = True
    findings = sweep(named, {"a/x": 80.0, "b/y": 40.0, "c/z": 60.0})
    assert len(findings) == 1
    assert findings[0]["reason"].startswith("First-listed implementation 'b/y'")
    assert "'c/z'" in findings[0]["reason"] and "a/x" not in findings[0]["reason"]


def test_a_cluster_of_only_support_skills_is_not_flagged():
    named = registry(skill("a/x", "2★"), skill("b/y", "2★"))
    for sid in named:
        named[sid]["meta"]["supportSkill"] = True
    assert sweep(named, {"a/x": 80.0, "b/y": 40.0}) == []


def test_live_grade_decides_the_published_level_not_a_stale_stored_grade():
    named = registry(skill("a/x", "3★"), skill("b/y", "3★"))
    # A stale cache says C (would publish a/x at 2★ and hand Origin to b/y); live is B.
    named["a/x"]["meta"]["overallTrustGrade"] = "C"
    assert sweep(named, {"a/x": 60.0, "b/y": 50.0}, {"a/x": "B", "b/y": "B"}) == []
    # A stale cache says A, but the live grade is ungraded: a/x publishes at 1★, loses
    # Origin to b/y, and its higher TM is flagged against Origin holder b/y.
    named["a/x"]["meta"]["overallTrustGrade"] = "A"
    found = sweep(named, {"a/x": 60.0, "b/y": 50.0}, {"a/x": "ungraded", "b/y": "B"})
    assert len(found) == 1
    assert found[0]["reason"].startswith("First-listed implementation 'b/y'")


def test_a_missing_stored_grade_does_not_cap_the_level():
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"))
    assert "overallTrustGrade" not in named["a/x"]["meta"]
    # Live grade B keeps a/x at 3★ as Origin, sorted first; nothing to flag.
    assert sweep(named, {"a/x": 60.0, "b/y": 50.0}, {"a/x": "B", "b/y": "C"}) == []
    # A missing live grade is ungraded (1★), exactly as origin.contenderMerit treats it.
    found = sweep(named, {"a/x": 60.0, "b/y": 50.0}, {"b/y": "C"})
    assert len(found) == 1
    assert found[0]["reason"].startswith("First-listed implementation 'b/y'")


def test_omitted_maps_are_recomputed_live_and_ignore_the_stored_cache(monkeypatch):
    import gaia_cli.registryMaps as maps
    import gaia_cli.trustMagnitude as tmm

    live = {"a/x": (60.0, "B"), "b/y": (50.0, "B")}
    monkeypatch.setattr(maps, "buildMergedSkillMap", lambda root: {})
    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: live[s["id"]][0])
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda s, *a, **k: live[s["id"]][1])
    named = registry(skill("a/x", "3★"), skill("b/y", "3★"))
    named["a/x"]["meta"]["overallTrustGrade"] = "C"  # stale cache
    assert originClusterFindings(named) == []


def test_a_higher_rank_support_skill_is_never_first_in_a_finding():
    # Rank sorts before Origin, so a 3★ support skill would sort first; it must not
    # be chosen as the first entry and then flagged against the 2★ Origin holder.
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"))
    named["a/x"]["meta"]["supportSkill"] = True
    assert sweep(named, {"a/x": 40.0, "b/y": 80.0}) == []

    # With a real non-support rival, the finding is between non-support members only.
    named = registry(skill("a/x", "3★"), skill("b/y", "2★"), skill("c/z", "1★"))
    named["a/x"]["meta"]["supportSkill"] = True
    findings = sweep(named, {"a/x": 40.0, "b/y": 80.0, "c/z": 90.0})
    assert len(findings) == 1
    assert findings[0]["reason"].startswith("First-listed implementation 'b/y'")
    assert "'c/z'" in findings[0]["reason"] and "a/x" not in findings[0]["reason"]
