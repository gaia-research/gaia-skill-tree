"""The drift sensor never demands a promotion the Unique-branch Origin gate refuses (#2730).

Repro from one-shot intake #2725: a new named skill whose computed grade is A, in a
bucket whose Origin is held by a higher-merit implementation, was reported as
``NEW DRIFT ... Run: gaia dev calibrate <skill> 4★`` while ``gaia dev calibrate``
refuses 4★ Unique for a skill that is not its bucket's Origin. The sensor now caps
such a promotion target at the highest level the gate allows.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from gaia_cli.steward.sensors import TrustCalibrationDriftSensor

GENERIC = {"id": "g", "name": "G", "type": "basic", "description": "Generic parent for origin-cap tests."}


def _blob(owner: str) -> dict:
    return {"github": f"https://github.com/{owner}/skills/blob/main/SKILL.md"}


def _stars(owner: str, stars: int) -> dict:
    return {"type": "github-stars-own", "source": f"https://github.com/{owner}/skills", "stars": stars,
            "sourceStartedAt": "2026-01-01"}


def _repoOwn(owner: str, commits: int, contributors: int) -> dict:
    return {"type": "repo-own", "source": f"https://github.com/{owner}/skills", "commits": commits,
            "contributors": contributors, "sourceStartedAt": "2026-01-01"}


def _repo(tmp_path: Path, records: dict[str, dict]) -> Path:
    import json

    from tests.steward.sensor_fixtures import make_repo

    files = {"registry/nodes/basic/g.json": json.dumps(GENERIC)}
    for skillId, fields in records.items():
        owner = skillId.split("/")[0]
        skill = {"id": skillId, "name": skillId.split("/")[-1], "contributor": owner, "status": "named",
                 "title": skillId, "genericSkillRef": "g", "links": _blob(owner), **fields}
        files[f"registry/named/{skillId}.md"] = "---\n" + yaml.safe_dump(skill, sort_keys=False, allow_unicode=True) + "---\n"
    return make_repo(tmp_path / "repo", files)


def _drift(repo: Path) -> dict[str, dict]:
    return {
        o.subject.id: o.observed_state
        for o in TrustCalibrationDriftSensor().scan(repo, "2026-12-21T00:00:00Z")
        if o.kind == "trust_calibration_drift"
    }


# --- end to end, real Trust Magnitude and real derived Origin ----------------------

HOLDER = {"level": "4★", "evidence": [_stars("holder", 1_000_000), _repoOwn("holder", 2000, 10)]}
NEWCOMER_EVIDENCE = [_stars("newcomer", 20_000), _repoOwn("newcomer", 60, 8)]


def test_fixture_grades_are_what_the_tests_assume(tmp_path):
    from gaia_cli.registryMaps import buildMergedSkillMap
    from gaia_cli.trustMagnitude import computeOverallTrustGradeFromSkill, computeTrustMagnitude

    repo = _repo(tmp_path, {"holder/top": HOLDER, "newcomer/clip": {"level": "3★", "evidence": NEWCOMER_EVIDENCE}})
    context = buildMergedSkillMap(repo)
    holder = yaml.safe_load((repo / "registry/named/holder/top.md").read_text().split("---")[1])
    newcomer = yaml.safe_load((repo / "registry/named/newcomer/clip.md").read_text().split("---")[1])
    assert computeOverallTrustGradeFromSkill(holder, context) == "A"
    assert computeOverallTrustGradeFromSkill(newcomer, context) == "A"
    assert computeTrustMagnitude(holder, context) > computeTrustMagnitude(newcomer, context)


def test_new_grade_a_skill_outranked_for_origin_is_not_drift_at_3_stars(tmp_path):
    """The #2730 repro: stored 3★, grade A, Origin held by a higher-merit 4★."""

    repo = _repo(tmp_path, {"holder/top": HOLDER, "newcomer/clip": {"level": "3★", "evidence": NEWCOMER_EVIDENCE}})
    drift = _drift(repo)
    assert "newcomer/clip" not in drift
    assert "holder/top" not in drift
    assert TrustCalibrationDriftSensor.observeOne(repo, "newcomer/clip") == ("3★", None)


def test_below_3_stars_targets_3_not_the_refused_4(tmp_path):
    repo = _repo(tmp_path, {"holder/top": HOLDER, "newcomer/clip": {"level": "2★", "evidence": NEWCOMER_EVIDENCE}})
    state = _drift(repo)["newcomer/clip"]
    assert state["targetLevel"] == "3★"
    assert state["uniqueOriginCapped"] is True
    assert state["calibrationCommand"] == "gaia dev calibrate newcomer/clip 3★"
    assert state["direction"] == "promotion-candidate"
    assert state["commandWouldBeRefused"] is False
    level, observed = TrustCalibrationDriftSensor.observeOne(repo, "newcomer/clip")
    assert (level, observed["targetLevel"], observed["uniqueOriginCapped"]) == ("2★", "3★", True)


def test_sole_implementation_still_targets_4_stars(tmp_path):
    """No competitor: the skill would be its bucket's Origin, so 4★ stays the target."""

    repo = _repo(tmp_path, {"newcomer/clip": {"level": "3★", "evidence": NEWCOMER_EVIDENCE}})
    state = _drift(repo)["newcomer/clip"]
    assert state["targetLevel"] == "4★"
    assert "uniqueOriginCapped" not in state
    assert state["commandWouldBeRefused"] is False


# --- edge cases, with the Origin predicate stubbed --------------------------------


@pytest.fixture
def gradeA(monkeypatch):
    import gaia_cli.steward.sensors as sensorsModule

    monkeypatch.setattr(sensorsModule, "computeTrustMagnitude", lambda *a, **kw: 150.0)
    monkeypatch.setattr(sensorsModule, "computeOverallTrustGradeFromSkill", lambda *a, **kw: "A")


@pytest.fixture
def originHolders(monkeypatch):
    """Stub the Origin predicate: only ids in the returned set hold Origin."""

    import gaia_cli.origin as originModule
    import gaia_cli.promotion as promotionModule

    holders: set[str] = set()
    calls: list[tuple[str, str]] = []

    def fakeGate(named, level, *args, **kwargs):
        calls.append((named.get("id"), level))
        present = named.get("id") in holders
        return {"originPresent": present, "tmThresholdMet": True, "passed": present, "branch": "unique"}

    monkeypatch.setattr(promotionModule, "checkUniqueBranchGate", fakeGate)
    monkeypatch.setattr(originModule, "contenderPool", lambda *a, **kw: {})
    return holders, calls


def test_existing_4_star_that_lost_origin_gets_no_new_demotion(tmp_path, gradeA, originHolders):
    repo = _repo(tmp_path, {"a/kept": {"level": "4★", "evidence": [_stars("a", 50)]}})
    assert "a/kept" not in _drift(repo)


def test_grade_s_above_a_non_origin_4_star_is_capped_at_the_stored_level(tmp_path, monkeypatch, originHolders):
    import gaia_cli.steward.sensors as sensorsModule

    monkeypatch.setattr(sensorsModule, "computeTrustMagnitude", lambda *a, **kw: 300.0)
    monkeypatch.setattr(sensorsModule, "computeOverallTrustGradeFromSkill", lambda *a, **kw: "S")
    repo = _repo(tmp_path, {"a/kept": {"level": "4★", "evidence": [_stars("a", 50)]}})
    assert "a/kept" not in _drift(repo)


def test_origin_holder_is_not_capped(tmp_path, gradeA, originHolders):
    holders, _ = originHolders
    holders.add("a/holder")
    repo = _repo(tmp_path, {"a/holder": {"level": "3★", "evidence": [_stars("a", 50)]}})
    state = _drift(repo)["a/holder"]
    assert state["targetLevel"] == "4★"
    assert "uniqueOriginCapped" not in state


def test_suite_branch_has_no_bucket_origin_requirement(tmp_path, gradeA, originHolders):
    _, calls = originHolders
    repo = _repo(tmp_path, {"a/suite": {"level": "3★", "suiteComponents": ["g"], "evidence": [_stars("a", 50)]}})
    state = _drift(repo)["a/suite"]
    assert state["targetLevel"] == "4★"
    assert "uniqueOriginCapped" not in state
    from gaia_cli.steward.sensors import _CalibrationGateProbe

    assert _CalibrationGateProbe(repo, {}, None).uniqueOriginRefuses({"suiteComponents": ["g"]}, "4★") is False
    assert not [call for call in calls if call[0] == "a/suite"]


def test_frozen_record_is_never_capped(tmp_path, gradeA, originHolders):
    repo = _repo(tmp_path, {"a/frozen": {"level": "3★", "frozen": True, "evidence": [_stars("a", 50)]}})
    state = _drift(repo)["a/frozen"]
    assert state["targetLevel"] == "4★"
    assert "uniqueOriginCapped" not in state


def test_a_raising_origin_predicate_caps_nothing(tmp_path, gradeA, monkeypatch):
    import gaia_cli.origin as originModule
    import gaia_cli.promotion as promotionModule

    def boom(*args, **kwargs):
        raise RuntimeError("origin pool unavailable")

    monkeypatch.setattr(promotionModule, "checkUniqueBranchGate", boom)
    monkeypatch.setattr(originModule, "contenderPool", lambda *a, **kw: {})
    repo = _repo(tmp_path, {"a/err": {"level": "3★", "evidence": [_stars("a", 50)]}})
    state = _drift(repo)["a/err"]
    assert state["targetLevel"] == "4★"
    assert "uniqueOriginCapped" not in state
    assert state["commandWouldBeRefused"] is None


def test_grade_s_refused_at_5_but_origin_at_4_targets_4(tmp_path, monkeypatch):
    """Reviewer nit (#2736): Origin is level-dependent, so a 5★ refusal falls back to 4★ first."""

    import gaia_cli.origin as originModule
    import gaia_cli.promotion as promotionModule
    import gaia_cli.steward.sensors as sensorsModule

    monkeypatch.setattr(sensorsModule, "computeTrustMagnitude", lambda *a, **kw: 300.0)
    monkeypatch.setattr(sensorsModule, "computeOverallTrustGradeFromSkill", lambda *a, **kw: "S")
    monkeypatch.setattr(originModule, "contenderPool", lambda *a, **kw: {})
    monkeypatch.setattr(promotionModule, "checkUniqueBranchGate",
                        lambda named, level, *a, **kw: {"originPresent": level == "4★", "passed": level == "4★"})
    repo = _repo(tmp_path, {"a/rising": {"level": "2★", "evidence": [_stars("a", 50)]}})
    state = _drift(repo)["a/rising"]
    assert state["targetLevel"] == "4★"
    assert state["uniqueOriginCapped"] is True
