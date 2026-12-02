"""Every frozen-set consumer sees manifest custody, not only the index (R1 on S1-F2).

The named-index generator publishes the lock for a skill frozen only through a
suite manifest edge. The TM consistency gate, ``gaia dev freeze`` preflights and
``trust_appraise`` must read the same frozen set (``registryFrozenIds``), or the
gate demands a live stamp for a locked skill and ``freeze`` writes onto a skill
that is already frozen.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gaia_cli.commands.dev import freeze  # noqa: E402
from gaia_cli.commands.dev.helpers import DevPreflightError  # noqa: E402
from gaia_cli.frozen import frozenIds, registryFrozenIds  # noqa: E402
from gaia_cli.registryMaps import MergedSkillMap  # noqa: E402
from scripts import check_trust_magnitude_consistency as gate  # noqa: E402
from scripts import trust_appraise as appraiser  # noqa: E402

NESTED = {"id": "m/nested", "contributor": "m", "genericSkillRef": "g", "status": "named", "level": "3★",
          "evidence": [], "frozen": True, "trustMagnitude": 70.0, "overallTrustGrade": "B"}
LEAF = {"id": "m/leaf", "contributor": "m", "genericSkillRef": "h", "status": "named", "level": "3★",
        "evidence": [{"source": "https://github.com/m/leaf", "type": "repo-own", "commits": 50,
                      "contributors": 3, "grade": "B"}],
        "trustMagnitude": 10.0, "overallTrustGrade": "C"}


@pytest.fixture
def manifestRegistry(tmp_path):
    """m/leaf is frozen only because the m/nested manifest lists it."""
    suites = tmp_path / "registry" / "suites" / "m"
    suites.mkdir(parents=True)
    (suites / "nested.json").write_text(json.dumps({
        "id": "m/nested", "capstone": "m/nested", "contributor": "m", "components": ["m/leaf"],
    }), encoding="utf-8")
    return tmp_path


def test_manifest_member_is_frozen_only_with_edges(manifestRegistry):
    records = [dict(NESTED), dict(LEAF)]
    assert "m/leaf" not in frozenIds(records)
    assert "m/leaf" in registryFrozenIds(records, manifestRegistry)


def test_consistency_gate_reads_the_lock_the_index_publishes(manifestRegistry):
    records = [dict(NESTED), dict(LEAF)]
    published = {sid: {"id": sid, "trustMagnitude": rec["trustMagnitude"], "overallTrustGrade": rec["overallTrustGrade"]}
                 for sid, rec in (("m/nested", NESTED), ("m/leaf", LEAF))}
    merged = MergedSkillMap({"m/nested": records[0], "m/leaf": records[1]})
    violations, cacheChecked, _ = gate.findViolations(records, merged, published, registryPath=str(manifestRegistry))
    assert violations == []
    assert cacheChecked == 0  # m/leaf is checked against its lock, never recomputed


def test_consistency_gate_exempts_manifest_frozen_stamp(manifestRegistry):
    leaf = {key: value for key, value in LEAF.items() if key != "trustMagnitudeInputHash"}
    paths = {"m/nested": Path("nested.md"), "m/leaf": Path("leaf.md")}
    gate._validateStamps([dict(NESTED), leaf], paths, str(manifestRegistry))
    with pytest.raises(gate.InputError):
        gate._validateStamps([dict(NESTED), leaf], paths)  # without edges it is live and needs a hash


def test_freeze_refuses_a_manifest_frozen_member(manifestRegistry):
    records = [dict(NESTED), dict(LEAF)]
    with pytest.raises(DevPreflightError):
        freeze._pf_not_already_frozen("m/leaf", dict(LEAF), records, str(manifestRegistry))
    freeze._pf_not_already_frozen("m/leaf", dict(LEAF), records)  # plain census: not frozen


def test_freeze_closure_counts_manifest_members(manifestRegistry):
    other = {**LEAF, "id": "m/other", "genericSkillRef": "k"}
    records = [{**NESTED, "frozen": False}, dict(LEAF), other]
    target = records[0]
    inherited, _ = freeze._pf_suite_closure_has_locks("m/nested", records, target, str(manifestRegistry))
    assert inherited == ["m/leaf"]
    plain, _ = freeze._pf_suite_closure_has_locks("m/nested", records, target)
    assert plain == []


def test_trust_appraise_publishes_the_manifest_lock(manifestRegistry, monkeypatch):
    named = manifestRegistry / "registry" / "named" / "m"
    named.mkdir(parents=True)
    (named / "leaf.md").write_text("---\n" + json.dumps(LEAF) + "\n---\nbody\n", encoding="utf-8")
    monkeypatch.setattr(appraiser, "REPO_ROOT", manifestRegistry)
    monkeypatch.setattr(appraiser, "registryRevision", lambda *args: "test")
    result = appraiser.appraise_skill("m/leaf", {}, {"m/nested": dict(NESTED), "m/leaf": dict(LEAF)})
    assert result.get("frozen") is True
    assert (result["tm"], result["grade"]) == (10.0, "C")
