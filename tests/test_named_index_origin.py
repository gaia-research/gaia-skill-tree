"""Named index Origin projection (scripts/generateNamedIndex.py), #2527 HOLD-086/047.

Moved beside the script it tests from ``tests/test_origin_rule.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))


def test_named_index_derives_origins_with_star_floor_and_frozen_lock():
    from scripts.generateNamedIndex import apply_derived_origins

    buckets = {
        "solo": [{"id": "a/solo", "level": "1★", "overallTrustGrade": "ungraded", "trustMagnitude": 0.0, "origin": True}],
        "frozen": [
            {"id": "a/clamped", "level": "2★", "overallTrustGrade": "ungraded", "trustMagnitude": 10.0},
            {"id": "b/locked", "level": "2★", "overallTrustGrade": "ungraded", "trustMagnitude": 5.0},
        ],
        "pair": [
            {"id": "a/p", "level": "3★", "overallTrustGrade": "B", "trustMagnitude": 50.0, "origin": True},
            {"id": "b/p", "level": "3★", "overallTrustGrade": "B", "trustMagnitude": 50.0, "origin": False},
            {"id": "c/p", "level": "4★", "overallTrustGrade": "C", "trustMagnitude": 30.0, "origin": True},
        ],
    }
    awaiting = [{"id": "z/await", "origin": True}]
    holders = apply_derived_origins(buckets, awaiting, frozen={"b/locked"})
    assert not holders["solo"]
    assert buckets["solo"][0]["origin"] is False
    assert holders["frozen"] == {"b/locked"}
    assert holders["pair"] == {"a/p", "b/p"}  # c/p is capped to 2★ by grade C
    assert {e["id"]: e["origin"] for e in buckets["pair"]} == {"a/p": True, "b/p": True, "c/p": False}
    assert awaiting[0]["origin"] is False


def test_awakened_records_have_no_origin_even_if_their_id_wins_in_the_named_bucket():
    from scripts.generateNamedIndex import apply_derived_origins

    buckets = {"b": [{"id": "n/x", "level": "2★", "overallTrustGrade": "C", "trustMagnitude": 30.0}]}
    awaiting = [
        {"id": "x/hermes", "genericSkillRef": "x-twitter", "level": "1★", "origin": True},
        {"id": "n/x", "genericSkillRef": "b", "level": "2★", "origin": True},
    ]
    assert apply_derived_origins(buckets, awaiting) == {"b": {"n/x"}}
    assert all(e["origin"] is False for e in awaiting)


def test_named_index_support_skills_never_hold_origin_and_keep_their_level():
    from scripts.generateNamedIndex import INDEX_SKILL_FIELDS, apply_derived_origins

    assert "supportSkill" in INDEX_SKILL_FIELDS
    buckets = {"framework-upgrade": [
        {"id": "a/x", "level": "2★", "overallTrustGrade": "C", "trustMagnitude": 49.9, "supportSkill": True},
        {"id": "b/y", "level": "2★", "overallTrustGrade": "C", "trustMagnitude": 49.9, "supportSkill": True},
        {"id": "c/z", "level": "1★", "overallTrustGrade": "A", "trustMagnitude": 159.24},
    ]}
    assert apply_derived_origins(buckets, []) == {"framework-upgrade": frozenset()}
    assert {e["id"]: (e["origin"], e["level"]) for e in buckets["framework-upgrade"]} == {
        "a/x": (False, "2★"), "b/y": (False, "2★"), "c/z": (False, "1★"),
    }
